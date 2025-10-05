from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db import models
from apps.course.models import (
    LessonsModel, PartsModel, TrainingsModel, QuestionsModel, CoursesModel,
    VocabularyEvaluator, GrammarEvaluator, WritingEvaluator, ListeningEvaluator,
    ConversationEvaluator, QuestionEvaluator, VocabularyExerciseEvaluator, WordPronunciationEvaluator
)
from apps.assessment.models import ProgressTracker
from apps.course.pdf_generator import generate_lesson_pdf
from apps.assessment.models import UserAttempt, AssessmentModel, ProgressTracker
from config.aiapi import evaluate_pronunciation
from config.aiapi import configure_openai
import json
import traceback
from datetime import datetime

class LessonPDFDownloadView(LoginRequiredMixin, View):
    """Generate and download PDF lesson notes for a lesson"""

    def get(self, request, lesson_id):
        lesson = get_object_or_404(LessonsModel, id=lesson_id)

        # Check if user is enrolled in the course (courses are now admin-created)
        from apps.course.models import CourseEnrollment
        if not CourseEnrollment.objects.filter(
            student=request.user,
            course=lesson.course,
            status='active'
        ).exists():
            return HttpResponse("Unauthorized - Please enroll in the course first", status=403)

        # Generate PDF
        try:
            pdf_data = generate_lesson_pdf(lesson)

            # Create response
            response = HttpResponse(pdf_data, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="lesson_{lesson.title}.pdf"'

            return response

        except Exception as e:
            # Return error response
            return HttpResponse(f"Error generating PDF: {str(e)}", status=500)


class PronunciationEvaluationView(LoginRequiredMixin, View):
    """Live pronunciation/accent evaluation for Word Pronunciation parts"""

    def get(self, request, part_id):
        """Start pronunciation evaluation session"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Word Pronunciation')
        trainings = part.trainings.all().order_by('order')

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'content': part.content,
            'instructions': self._get_persian_instructions(),
            'trainings': [
                {
                    'id': training.id,
                    'title': training.title,
                    'content': training.content,
                    'order': training.order,
                    'audio_url': training.voice.url if training.voice else None
                }
                for training in trainings
            ]
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate recorded pronunciation without interrupting during recording"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Word Pronunciation')

            if 'audio' not in request.FILES:
                return JsonResponse({'error': 'فایل صوتی ارسالی شود'}, status=400)

            audio_file = request.FILES['audio']
            target_text = request.POST.get('target_text', '').strip()

            if not target_text:
                return JsonResponse({'error': 'متن هدف مشخص نشده'}, status=400)

            # Evaluate pronunciation AFTER recording (no interruption)
            evaluation_result = self._evaluate_pronunciation(audio_file, target_text)

            # Log the evaluation
            AssessmentModel.objects.create(
                user=request.user,
                part=part,
                score=evaluation_result.get('score', 0),
                feedback=json.dumps({
                    'target_text': target_text,
                    'evaluation': evaluation_result,
                    'evaluation_type': 'pronunciation_live'
                })
            )

            return JsonResponse({
                'evaluation': evaluation_result,
                'target_text': target_text
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _get_persian_instructions(self):
        """Get Persian instructions for pronunciation evaluation"""
        return {
            'title': 'ارزیابی تلفظ زنده',
            'instructions': [
                'مراقب سرعت صحبت خود باشید',
                'به وضوح کلمات را ادا کنید',
                'با اعتماد به نفس صحبت کنید',
                'اگر کلمه سختی داشتید، آن را چندین بار تمرین کنید'
            ]
        }

    def _evaluate_pronunciation(self, audio_file, target_text):
        """Evaluate pronunciation quality and provide accent feedback"""
        try:
            # Use the existing AI pronunciation evaluator
            ai_result = evaluate_pronunciation(audio_file, target_text)

            # Add Persian accent evaluation
            enhanced_evaluation = {
                'original_result': ai_result,
                'persian_feedback': self._generate_persian_pronunciation_feedback(ai_result, target_text),
                'accent_analysis': self._analyze_accent_patterns(ai_result),
                'score': ai_result.get('score', 50),
                'recommendations': self._get_pronunciation_recommendations(ai_result)
            }

            return enhanced_evaluation

        except Exception as e:
            # Fallback evaluation
            return {
                'score': 50,
                'message': 'تلفظ شما خوب بود، اما می‌توانید بهتر عمل کنید.',
                'accent_analysis': {'detected_errors': []},
                'recommendations': ['کلمه را چندین بار تکرار کنید']
            }

    def _generate_persian_pronunciation_feedback(self, ai_result, target_text):
        """Generate detailed Persian feedback for pronunciation"""
        feedback_messages = []

        score = ai_result.get('score', 50)

        if score >= 85:
            feedback_messages.append('تلفظ بسیار خوبی داشتید!')
        elif score >= 70:
            feedback_messages.append('تلفظ خوبی داشتید، اما فضای بهبود وجود دارد.')
        elif score >= 50:
            feedback_messages.append('این کلمه نیاز به تمرین بیشتری دارد.')
        else:
            feedback_messages.append('این کلمه را دوباره تمرین کنید.')

        # Add specific feedback based on common Persian accent issues
        target_lower = target_text.lower()
        if 'th' in target_lower and 'θ' not in str(ai_result):
            feedback_messages.append('صدای th در کلمات (مثل the, this) را تمرین کنید.')
        elif 'r' in target_lower:
            feedback_messages.append('صدای r را به انگلیسی آمریکایی نزدیک کنید.')
        elif 'w' in target_lower:
            feedback_messages.append('صدای w را صحیح ادا کنید (نه مثل و فارسی).')

        return feedback_messages

    def _analyze_accent_patterns(self, ai_result):
        """Analyze common accent patterns in Iranian English speakers"""
        return {
            'common_patterns': [
                'جایگزینی p با ب در ابتدای کلمات',
                'جایگزینی v با و',
                'مشکل تلفظ صدای th',
                'تلفظ r در انتهای کلمات'
            ],
            'detected_errors': ai_result.get('errors', [])
        }

    def _get_pronunciation_recommendations(self, ai_result):
        """Get personalized pronunciation improvement recommendations"""
        recommendations = [
            'هر کلمه را حداقل سه بار تمرین کنید',
            'از آینه برای کنترل دهان استفاده کنید',
            'کلمات را به بخش‌های کوچک‌تر تقسیم کنید',
            'به ضبط صدای خود گوش دهید و مقایسه کنید'
        ]

        score = ai_result.get('score', 50)
        if score < 70:
            recommendations.append('از ویدیوهای آموزشی تلفظ استفاده کنید')

        return recommendations


# ==================== PHASE 1: CORE LEARNING VIEWS ====================

class VocabularyPracticeView(LoginRequiredMixin, View):
    """Vocabulary practice with pronunciation evaluation"""

    def get(self, request, part_id):
        """Render vocabulary practice template"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary')

        # Check if user has access to this part
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=request.user,
                course=part.lesson.course,
                status='active'
            )
        except CourseEnrollment.DoesNotExist:
            return HttpResponse("Unauthorized - Please enroll in the course first", status=403)

        # Get vocabulary trainings for this part (each training = one vocabulary item)
        trainings = part.trainings.all().order_by('order')

        # Convert trainings to vocabulary format expected by template
        # Support multiple vocabulary items per training (multiple uploads)
        vocabulary_data = []
        for training in trainings:
            # Parse JSON content if it's a string, otherwise use as dict
            if isinstance(training.content, str):
                try:
                    training_content = json.loads(training.content) if training.content else {}
                except json.JSONDecodeError:
                    training_content = {}
            elif isinstance(training.content, dict):
                training_content = training.content
            else:
                # Handle any other unexpected types
                training_content = {}

            # Support multiple images per training
            image_urls = []
            if training.image:
                image_urls.append(training.image.url)

            # Support multiple audio files per training
            audio_urls = []
            if training.voice:
                audio_urls.append(training.voice.url)

            # Extract vocabulary words from content - handle both arrays and single objects
            words = training_content.get('words', training_content.get('items', []))
            if isinstance(words, dict):
                words = [words]  # Convert single object to array for consistency

            # Handle vocabulary data as either direct content or array of words
            if not words:
                # Try to extract from content if no 'words' key
                words = [training_content]

            for i, word_data in enumerate(words):
                vocab_item = {
                    'word': word_data.get('word', word_data.get('text', training.title[training.title.index(':')+1:] if ':' in training.title else f'Word {i+1}')),
                    'meaning': word_data.get('meaning', word_data.get('translation', training_content.get('meaning', 'معنی'))),
                    'example': word_data.get('example', training_content.get('example', '')),
                    'pronunciation': word_data.get('pronunciation', training_content.get('pronunciation', '')),
                    'image_urls': image_urls,  # Support multiple images
                    'audio_urls': audio_urls,  # Support multiple audio files
                    'image_url': image_urls[0] if image_urls else None,  # Backward compatibility
                    'audio_url': audio_urls[0] if audio_urls else None,  # Backward compatibility
                    'source_training': training.id,
                    'uploaded_files': {
                        'images': image_urls,
                        'audios': audio_urls,
                        'pdfs': word_data.get('pdf_urls', training_content.get('pdf_urls', []))  # Support PDFs
                    }
                }
                vocabulary_data.append(vocab_item)

        # Render the vocabulary template
        return render(request, 'lesson/vocabulary.html', {
            'part': part,
            'lesson': part.lesson if hasattr(part, 'lesson') else None,
            'part_id': part.id,
            'vocabulary_words': vocabulary_data
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate pronunciation attempt"""
        try:
            print(f"DEBUG: Part ID: {part_id}")
            part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary')
            print(f"DEBUG: Found part: {part.title}")

            if 'audio' not in request.FILES:
                print("DEBUG: No audio file in request")
                return JsonResponse({'error': 'فایل صوتی لازم است'}, status=400)

            target_word = request.POST.get('target_word', '').strip()
            print(f"DEBUG: Target word: {target_word}")
            if not target_word:
                return JsonResponse({'error': 'کلمه هدف مشخص نشده'}, status=400)

            print("DEBUG: Creating evaluator")
            # Use VocabularyEvaluator
            evaluator = VocabularyEvaluator(part, request.user)
            print("DEBUG: Calling evaluate")
            result = evaluator.evaluate(request.FILES['audio'], target_word)
            print(f"DEBUG: Evaluation result: {result}")

            # Progress is now automatically updated by the VocabularyWordProgress.record_attempt method
            # and the VocabularyEvaluator._calculate_part_score method
            # The ProgressTracker for the part is updated automatically

            return JsonResponse(result)

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"DEBUG: Exception in vocabulary evaluate: {str(e)}")
            print(f"DEBUG: Traceback: {error_details}")
            return JsonResponse({'error': str(e), 'traceback': error_details}, status=500)


class GrammarPracticeView(LoginRequiredMixin, View):
    """Grammar practice with explanation, Q&A, and exercises - uses aval ai API"""

    def get(self, request, part_id):
        """Render grammar practice template"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

        # Check if user has access to this part
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=request.user,
                course=part.lesson.course,
                status='active'
            )
        except CourseEnrollment.DoesNotExist:
            return HttpResponse("Unauthorized - Please enroll in the course first", status=403)

        # Check if grammar lessons already exist in TARGET SCHEMA format
        if part.content and isinstance(part.content, dict) and 'trainings' in part.content:
            # Use pre-transformed data in TARGET SCHEMA
            trainings_data = part.content['trainings']
            print(f"Using transformed grammar trainings: {len(trainings_data)} lessons")

            # Convert trainings format to template-expected format
            grammar_data = []
            for training in trainings_data:
                lesson_data = {
                    'id': training['id'],
                    'concept': training['concept'],
                    'explanation': training['explanation'],
                    'examples': training.get('examples', []),
                    'common_mistakes': training.get('common_mistakes', []),
                    'completed': training.get('metadata', {}).get('completed', False)
                }
                grammar_data.append(lesson_data)

        elif part.content and isinstance(part.content, dict) and 'rules' in part.content:
            # Transform legacy 'rules' format for immediate display
            rules_data = part.content['rules']
            print(f"Transforming legacy rules: {len(rules_data)} rules")

            grammar_data = []
            for rule in rules_data:
                lesson_data = {
                    'id': rule['id'],
                    'concept': rule['concept'],
                    'explanation': rule['explanation'],
                    'examples': rule.get('examples', []),
                    'common_mistakes': rule.get('common_mistakes', []),
                    'completed': rule.get('completed', False)
                }
                grammar_data.append(lesson_data)

        else:
            # Fall back to processing trainings like vocabulary
            # Process trainings from database - Persian content in .Content field
            trainings = part.trainings.all().order_by('order')
            grammar_data = []

            if trainings.exists():
                print(f"Processing {trainings.count()} trainings for grammar content")

                for training in trainings:
                    # Check if training has content with Persian grammar explanations
                    if hasattr(training, 'content') and training.content:
                        try:
                            # Handle different content formats - Persian escaped strings
                            content_str = training.content if isinstance(training.content, str) else str(training.content)

                            # Try to decode Persian escaped characters
                            try:
                                # Handle encoded UTF-8 Persian text
                                if content_str.startswith('"\\u') or any('\\u06' in content_str for c in 'persian_chars'):
                                    import codecs
                                    content_data = codecs.decode(content_str.strip('"'), 'unicode_escape')
                                    # Try to parse as JSON
                                    content_data = json.loads(content_data) if content_data.startswith('{') else content_data
                                else:
                                    # Try normal JSON parsing
                                    content_data = json.loads(content_str)

                            except (json.JSONDecodeError, ValueError):
                                # If JSON fails, try to extract Persian text patterns
                                content_data = {}

                                if any('\u0600' <= char <= '\u06FF' for char in content_str if isinstance(char, str)):
                                    # Persian text found - extract key information
                                    if 'concept' not in content_data:
                                        content_data['concept'] = training.title or 'درس گرامر'

                                    # Look for Persian text blocks (this is heuristic)
                                    persian_lines = [line.strip() for line in content_str.split('\n') if any('\u0600' <= char <= '\u06FF' for char in line if isinstance(char, str))]
                                    if persian_lines:
                                        content_data['explanation'] = ' '.join(persian_lines[:2])  # First few Persian lines as explanation
                                    else:
                                        content_data['explanation'] = content_str
                                else:
                                    content_data = content_str

                            # Ensure content_data is a dict
                            if isinstance(content_data, str):
                                content_data = {'explanation': content_data}

                            # Extract Persian grammar data
                            lesson_data = {
                                'id': f"lesson_{training.id}",
                                'concept': content_data.get('concept', training.title) if isinstance(content_data, dict) else str(content_data),
                                'explanation': content_data.get('explanation', '') if isinstance(content_data, dict) else '',
                                'examples': content_data.get('examples', []) if isinstance(content_data, dict) else [],
                                'common_mistakes': content_data.get('common_mistakes', []) if isinstance(content_data, dict) else [],
                                'completed': False,
                                'training_id': training.id
                            }

                            # Ensure Persian text is properly handled
                            for field in ['concept', 'explanation']:
                                value = lesson_data[field]
                                if isinstance(value, str):
                                    try:
                                        # Decode any remaining escaped sequences
                                        lesson_data[field] = value.encode('utf-8').decode('utf-8')
                                    except:
                                        lesson_data[field] = value

                            # Process examples and mistakes arrays
                            for field in ['examples', 'common_mistakes']:
                                arr = lesson_data[field]
                                if arr and isinstance(arr, list):
                                    processed_arr = []
                                    for item in arr:
                                        if isinstance(item, str):
                                            try:
                                                processed_arr.append(item.encode('utf-8').decode('utf-8'))
                                            except:
                                                processed_arr.append(item)
                                        else:
                                            processed_arr.append(str(item))
                                    lesson_data[field] = processed_arr

                            grammar_data.append(lesson_data)
                            print(f"✅ Loaded training {training.id}: Persian content found")

                        except Exception as e:
                            print(f"❌ Error processing training {training.id}: {e}")
                            continue

                if not grammar_data:
                    # Fallback if no trainings found
                    print("⚠️  No grammar trainings found, using empty data")
                    grammar_data = []

            else:
                print("⚠️  No trainings associated with this grammar part")
                grammar_data = []

        # Render the grammar template
        return render(request, 'lesson/grammar.html', {
            'part': part,
            'lesson': part.lesson if hasattr(part, 'lesson') else None,
            'part_id': part.id,
            'grammar_lessons': grammar_data
        })

    def _analyze_grammar_materials_with_ai(self, part):
        """Load grammar lessons from pre-processed teacher data - same as vocabulary approach"""
        try:
            # Get all teacher-uploaded training materials
            trainings = part.trainings.all().order_by('order')

            if not trainings.exists():
                return []

            # Process each training as a grammar lesson (similar to vocabulary processing)
            grammar_lessons = []
            for training in trainings:
                if isinstance(training.content, str):
                    try:
                        training_content = json.loads(training.content) if training.content else {}
                    except json.JSONDecodeError:
                        training_content = {}
                elif isinstance(training.content, dict):
                    training_content = training.content
                else:
                    training_content = {}

                # Extract grammar lesson data
                lesson_data = {
                    'id': f"lesson_{training.id}",
                    'concept': training_content.get('concept', training_content.get('title', training.title)),
                    'explanation': training_content.get('explanation', training_content.get('content', training_content.get('text', ''))),
                    'examples': training_content.get('examples', []),
                    'common_mistakes': training_content.get('common_mistakes', training_content.get('mistakes', [])),
                    'questions': training_content.get('questions', []),
                    'completed': False,
                    'source_training': training.id
                }

                grammar_lessons.append(lesson_data)

            return grammar_lessons

        except Exception as e:
            print(f"Error loading grammar lessons: {e}")
            return []

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Handle different types of grammar interactions"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

            action = request.POST.get('action')
            if action == 'ask_question':
                return self._handle_qa_request(request, part)
            elif action == 'evaluate_answer':
                return self._handle_question_answer(request, part)
            else:
                return JsonResponse({'error': 'Invalid action'}, status=400)

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"DEBUG: Exception in grammar practice: {str(e)}")
            print(f"DEBUG: Traceback: {error_details}")
            return JsonResponse({'error': str(e), 'traceback': error_details}, status=500)

    def _handle_qa_request(self, request, part_id):
        """Handle Q&A requests - restrict to teacher-uploaded materials only"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')
        except:
            return JsonResponse({'error': 'Invalid part ID'}, status=400)

        # Handle both JSON data and form data
        question = ''
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
                question = data.get('question', '').strip()
            except (json.JSONDecodeError, AttributeError):
                return JsonResponse({'error': 'Invalid JSON data'}, status=400)
        else:
            question = request.POST.get('question', '').strip()

        if not question:
            return JsonResponse({'error': 'سوال نمی‌تواند خالی باشد'}, status=400)

        try:
            # Get grammar content from part (teacher-uploaded only)
            grammar_content = part.content or {}

            grammar_rules = grammar_content.get('rules', []) if isinstance(grammar_content, dict) else []
            if isinstance(part.content, (list, tuple)):
                grammar_rules = part.content

            if not grammar_rules:
                return JsonResponse({
                    'answer': 'No grammar lessons have been uploaded by the teacher for this part.',
                    'status': 'no_data'
                })

            # Combine all grammar lesson content to generate answer
            combined_content = ""
            for rule in grammar_rules:
                if isinstance(rule, dict):
                    concept = rule.get('concept', rule.get('title', ''))
                    explanation = rule.get('explanation', rule.get('content', ''))
                    examples = rule.get('examples', [])

                    combined_content += f"\nقانون: {concept}\nتوضیح: {explanation}\n"
                    if examples:
                        combined_content += f"مثال‌ها: {', '.join(examples)}\n"

            if not combined_content.strip():
                return JsonResponse({
                    'answer': 'No detailed content available for this question.',
                    'status': 'no_data'
                })

            # Use AI to generate a contextual answer
            prompt = f"""
            بر اساس محتوای گرامر زیر، به سوال دانش آموز پاسخ دهید:
            سوال: {question}

            محتوای گرامر:
            {combined_content}

            پاسخ را به زبان فارسی بده و از محتوای ارائه شده استفاده کن.
            اگر موضوع سوال در محتوا نیست، بگو که اطلاعاتی در دسترس نیست.
            """

            # Use the same configuration as conversation feature
            client = configure_openai()

            try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "شما یک معلم گرامر هستید و فقط از محتوای ارائه شده پاسخ می‌دهید."},
                        {"role": "user", "content": prompt}
                    ]
                )

                answer = response.choices[0].message.content.strip()
                print(f"DEBUG: AI response received successfully")

            except Exception as api_error:
                print(f"DEBUG: OpenAI API Error: {str(api_error)}")
                return JsonResponse({
                    'error': f'خطا در ارتباط با هوش مصنوعی: {str(api_error)}',
                    'answer': 'متأسفانه در حال حاضر قادر به پاسخگویی نیستم. لطفاً بعداً دوباره امتحان کنید.'
                }, status=500)

            return JsonResponse({
                'answer': answer,
                'status': 'success',
                'source': 'teacher_material'
            })

        except Exception as e:
            return JsonResponse({
                'error': f'Error processing question: {str(e)}',
                'answer': 'خطا در پردازش سوال'
            }, status=500)

    def _handle_question_answer(self, request, part):
        """Handle grammar question answers"""
        try:
            question_index = int(request.POST.get('question_index', 0))
            user_answer = request.POST.get('user_answer', '').strip()

            # Get grammar content from part
            grammar_content = part.content or {}
            grammar_rules = grammar_content.get('rules', []) if isinstance(grammar_content, dict) else []
            if isinstance(part.content, (list, tuple)):
                grammar_rules = part.content

            # Find the question (simplified - flatten all questions)
            all_questions = []
            for rule_idx, rule in enumerate(grammar_rules):
                if isinstance(rule, dict):
                    questions = rule.get('questions', [])
                    for q_idx, question in enumerate(questions):
                        all_questions.append({
                            'rule_index': rule_idx,
                            'rule': rule,
                            'question_index': q_idx,
                            'question': question
                        })

            if question_index >= len(all_questions):
                return JsonResponse({'error': 'Question not found'}, status=400)

            question_item = all_questions[question_index]
            question_data = question_item['question']

            # Evaluate the answer
            is_correct = self._evaluate_grammar_answer(user_answer, question_data)
            correct_answer = question_data.get('answer', '')

            result = {
                'is_correct': is_correct,
                'feedback': self._generate_feedback(is_correct, user_answer, correct_answer),
                'correct_answer': correct_answer
            }

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _evaluate_grammar_answer(self, user_answer, question_data):
        """Simple evaluation for grammar answers"""
        if not user_answer or not isinstance(user_answer, str):
            return False

        correct_answer = question_data.get('answer', '')
        if not correct_answer:
            return False

        # Simple string matching - case insensitive
        user_clean = user_answer.lower().strip()
        correct_clean = correct_answer.lower().strip()

        # Direct match
        if user_clean == correct_clean:
            return True

        # Partial match if significant overlap
        user_words = set(user_clean.split())
        correct_words = set(correct_clean.split())

        if user_words and correct_words:
            overlap = len(user_words.intersection(correct_words))
            if overlap / len(correct_words) > 0.7:  # 70% word overlap
                return True

        return False

    def _generate_feedback(self, is_correct, user_answer, correct_answer):
        """Generate feedback for grammar answers"""
        if is_correct:
            return "✅ پاسخ شما صحیح است! بسیار عالی."

        if not user_answer.strip():
            return "❌ لطفاً پاسخ خود را وارد کنید."

        return f"❌ پاسخ صحیح: {correct_answer}"

    # ==================== TTS Functionality ====================

    @method_decorator(csrf_exempt)
    def handle_tts(self, request, part_id):
        """Handle TTS requests - cache grammar explanations"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')
            data = json.loads(request.body) if request.body else {}

            # Get the text to generate TTS for
            text_type = data.get('text_type', 'explanation')  # explanation, question, answer
            lesson_index = data.get('lesson_index', 0)
            voice_type = data.get('voice_type', 'alloy')  # OpenAI voice names
            speed = float(data.get('speed', 1.0))

            # Get the specific text based on type
            text = self._get_tts_text(part, text_type, lesson_index)
            if not text:
                return JsonResponse({'error': 'متن TTS یافت نشد'}, status=400)

            # Generate or get cached TTS audio
            tts_audio = self._generate_or_get_cached_tts(text, voice_type, speed, part_id, text_type, lesson_index)

            return tts_audio

        except Exception as e:
            print(f"TTS Error: {e}")
            return JsonResponse({'error': str(e)}, status=500)

    def _get_tts_text(self, part, text_type, lesson_index):
        """Extract text for TTS based on type and index"""
        try:
            # Get grammar lessons (same logic as in GET method)
            if part.content and isinstance(part.content, dict) and 'trainings' in part.content:
                grammar_lessons = part.content['trainings']
            elif part.content and isinstance(part.content, dict) and 'rules' in part.content:
                rules_data = part.content['rules']
                grammar_lessons = []
                for rule in rules_data:
                    if isinstance(rule, dict):
                        grammar_lessons.append({
                            'id': rule['id'],
                            'concept': rule['concept'],
                            'explanation': rule['explanation'],
                            'examples': rule.get('examples', []),
                            'common_mistakes': rule.get('common_mistakes', []),
                            'completed': rule.get('completed', False)
                        })
            else:
                # Handle training-based content
                trainings = part.trainings.all().order_by('order')
                grammar_lessons = []

                for training in trainings:
                    if isinstance(training.content, str):
                        try:
                            training_content = json.loads(training.content) if training.content else {}
                        except json.JSONDecodeError:
                            training_content = {}
                    elif isinstance(training.content, dict):
                        training_content = training.content
                    else:
                        training_content = {}

                    grammar_lessons.append({
                        'concept': training_content.get('concept', training_content.get('title', training.title)),
                        'explanation': training_content.get('explanation', training_content.get('content', '')),
                        'examples': training_content.get('examples', []),
                        'common_mistakes': training_content.get('common_mistakes', []),
                    })

            if lesson_index >= len(grammar_lessons):
                return None

            lesson = grammar_lessons[lesson_index]

            if text_type == 'explanation':
                text = lesson.get('explanation', '')
                if not text and lesson.get('concept'):
                    text = lesson['concept']
            elif text_type == 'examples':
                examples = lesson.get('examples', [])
                text = ' '.join(examples) if examples else ''
            elif text_type == 'concept':
                text = lesson.get('concept', '')
            else:
                text = str(lesson.get(text_type, ''))

            return text.strip()

        except Exception as e:
            print(f"Error getting TTS text: {e}")
            return None

    def _generate_or_get_cached_tts(self, text, voice_type, speed, part_id, text_type, lesson_index):
        """Generate TTS audio or return cached version"""
        try:
            import hashlib
            import os
            from pathlib import Path

            # Create cache key
            cache_key = hashlib.md5(
                f"{part_id}_{text_type}_{lesson_index}_{voice_type}_{speed}_{text}".encode()
            ).hexdigest()

            # Check cache directory
            cache_dir = Path('media/tts_cache')
            cache_dir.mkdir(exist_ok=True, parents=True)

            cache_file = cache_dir / f"{cache_key}.mp3"

            # Check if cached file exists
            if cache_file.exists() and cache_file.stat().st_size > 0:
                # Return cached file URL
                cache_url = f"/media/tts_cache/{cache_key}.mp3"
                # Generate the actual audio if cache is old (optional, for now just serve cached)
                return HttpResponse(cache_file.read_bytes(), content_type='audio/mpeg',
                                  headers={'Cache-Control': 'public, max-age=31536000'})

            # Generate new TTS if not cached
            client = configure_openai()

            # Use OpenAI TTS
            response = client.audio.speech.create(
                model="tts-1",  # Correct OpenAI TTS model name
                voice=self._map_voice_to_openai(voice_type),
                input=text,
                speed=speed
            )

            # Save to cache
            audio_content = b''.join(response.iter_bytes())
            cache_file.write_bytes(audio_content)

            # Return as HTTP response
            resp = HttpResponse(audio_content, content_type="audio/mpeg")
            resp['Content-Disposition'] = f'inline; filename="tts_{cache_key}.mp3"'
            return resp

        except Exception as e:
            print(f"TTS Cache Error: {e}")
            # Fallback: generate TTS without caching
            try:
                client = configure_openai()
                response = client.audio.speech.create(
                    model="tts-1",
                    voice=self._map_voice_to_openai(voice_type),
                    input=text,
                    speed=speed
                )

                audio_content = b''.join(response.iter_bytes())
                resp = HttpResponse(audio_content, content_type="audio/mpeg")
                resp['Content-Disposition'] = 'inline; filename="tts_fallback.mp3"'
                return resp

            except Exception as fallback_error:
                print(f"TTS Fallback Error: {fallback_error}")
                return JsonResponse({'error': 'TTS generation failed'}, status=500)

    def _map_voice_to_openai(self, voice_type):
        """Map our voice names to OpenAI voice names"""
        voice_mapping = {
            'alloy': 'alloy',  # British woman
            'onyx': 'onyx',    # British man
            'brook': 'nova',   # American woman (OpenAI uses nova instead of brook)
            'dan': 'echo',     # American man (OpenAI uses echo instead of dan)
            'female': 'alloy',
            'male': 'onyx'
        }
        return voice_mapping.get(voice_type, 'alloy')

    # ==================== Speech-to-Text Functionality ====================

    @method_decorator(csrf_exempt)
    def handle_speech_to_text(self, request, part_id):
        """Handle speech-to-text for voice questions and answers"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

            if 'audio' not in request.FILES:
                return JsonResponse({'error': 'فایل صوتی لازم است'}, status=400)

            audio_file = request.FILES['audio']
            context_type = request.POST.get('context_type', 'general')  # question, answer, general

            # Convert speech to text
            text_result = self._speech_to_text(audio_file)

            if text_result.get('success'):
                # Clean and process the text
                transcribed_text = text_result.get('text', '').strip()

                # Apply grammar context processing if needed
                if context_type == 'question':
                    transcribed_text = self._process_question_text(transcribed_text)
                elif context_type == 'answer':
                    transcribed_text = self._process_answer_text(transcribed_text)

                return JsonResponse({
                    'success': True,
                    'text': transcribed_text,
                    'confidence': text_result.get('confidence', 0.8),
                    'context_type': context_type
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': text_result.get('error', 'تبدیل صدا به متن ناموفق')
                })

        except Exception as e:
            print(f"Speech-to-Text Error: {e}")
            return JsonResponse({'error': str(e)}, status=500)

    def _speech_to_text(self, audio_file):
        """Convert audio file to text using OpenAI Whisper or similar"""
        try:
            import tempfile
            import os

            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                for chunk in audio_file.chunks():
                    temp_file.write(chunk)
                temp_path = temp_file.name

            try:
                # Use OpenAI Whisper for speech-to-text
                client = configure_openai()

                with open(temp_path, 'rb') as audio_file_obj:
                    transcription = client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file_obj,
                        language="fa",  # Persian language code
                        response_format="verbose_json"  # Get confidence scores
                    )

                # Extract text and confidence
                text = transcription.text.strip()
                confidence = getattr(transcription, 'confidence', 0.8)

                return {
                    'success': True,
                    'text': text,
                    'confidence': confidence
                }

            finally:
                # Always clean up temp file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)

        except Exception as e:
            print(f"Whisper STT Error: {e}")
            return {
                'success': False,
                'error': f'خطا در تبدیل صدا به متن: {str(e)}'
            }

    def _process_question_text(self, text):
        """Process and clean question text from speech recognition"""
        # Add question marks if missing, clean up common recognition errors
        text = text.strip()

        # Persian question words
        question_words = ['چه', 'چرا', 'چگونه', 'کی', 'کجا', 'کیست', 'چیست', 'کدام']

        # Add question mark if starts with question words or ends without one
        if any(text.startswith(word) for word in question_words) or not text.endswith('؟'):
            if not text.endswith('؟'):
                text += '؟'

        return text

    def _process_answer_text(self, text):
        """Process and clean answer text from speech recognition"""
        # Clean up and normalize answer text
        text = text.strip()

        # Common Persian grammar corrections for speech recognition
        corrections = {
            'است': ['اس', 'اسست', 'اسستی'],
            'بود': ['بو', 'بودی', 'بدو'],
            'خواهد': ['خواهد', 'خواهیدی'],
        }

        for correct, wrong_list in corrections.items():
            for wrong in wrong_list:
                if text == wrong:
                    text = correct
                    break

        return text

    # ==================== Semantic Evaluation Functionality ====================

    @method_decorator(csrf_exempt)
    def handle_semantic_evaluation(self, request, part_id):
        """Handle AI-powered semantic evaluation of grammar answers"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')
            data = json.loads(request.body) if request.body else {}

            user_answer = data.get('user_answer', '').strip()
            expected_answer = data.get('expected_answer', '')
            lesson_context = data.get('lesson_context', '')
            question_context = data.get('question_context', '')

            if not user_answer:
                return JsonResponse({'error': 'پاسخ کاربر لازم است'}, status=400)

            # Perform semantic evaluation
            evaluation_result = self._evaluate_answer_semantically(
                user_answer, expected_answer, lesson_context, question_context
            )

            # Generate teacher-like feedback in Persian
            feedback_result = self._generate_teacher_feedback(
                evaluation_result, user_answer, expected_answer
            )

            return JsonResponse({
                'evaluation': evaluation_result,
                'feedback': feedback_result,
                'is_correct': evaluation_result.get('is_correct', False),
                'score': evaluation_result.get('score', 0)
            })

        except Exception as e:
            print(f"Semantic Evaluation Error: {e}")
            return JsonResponse({'error': str(e)}, status=500)

    def _evaluate_answer_semantically(self, user_answer, expected_answer, lesson_context, question_context):
        """Use AI to evaluate answer semantically, not just text matching"""
        try:
            client = configure_openai()

            prompt = f"""
            تو یک معلم گرامر انگلیسی برای زبان آموزان ایرانی هستی.

            درس گرامر: {lesson_context}
            سوال: {question_context}
            پاسخ صحیح: {expected_answer}
            پاسخ دانش آموز: {user_answer}

            پاسخ دانش آموز را از نظر معنایی ارزیابی کن و امتیاز بده (0-100).

            پاسخ بده در این فرمت JSON:
            {{
                "is_correct": true/false,
                "score": امتیاز عددی,
                "similarity_score": درصد تشابه معنایی (0-100),
                "understanding_level": "excellent/good/fair/poor",
                "analysis": "بررسی کوتاه پاسخ (به فارسی)"
            }}

            اگر پاسخ دانش آموز معادل معنایی پاسخ صحیح است یا بسیار نزدیک، امتیاز بالا بده.
            توجه کن: پاسخ باید از نظر گرامر و معنی درست باشد.
            """

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "تو معلم گرامر هستی. پاسخ‌های JSON دقیق بده که parse بشه."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )

            result_text = response.choices[0].message.content.strip()

            # Parse JSON response
            try:
                import json
                evaluation = json.loads(result_text)
                return evaluation
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                print(f"JSON parse error in semantic evaluation: {result_text}")
                return self._parse_text_evaluation_result(result_text, user_answer, expected_answer)

        except Exception as e:
            print(f"Semantic evaluation API error: {e}")
            # Fallback to basic evaluation
            return self._evaluate_grammar_answer(user_answer, {'answer': expected_answer})

    def _parse_text_evaluation_result(self, text, user_answer, expected_answer):
        """Parse text response if JSON parsing fails"""
        try:
            score_keywords = {
                'excellent': 95, 'good': 80, 'fair': 65, 'poor': 35,
                'عالی': 95, 'خوب': 80, 'قابل قبول': 65, 'ضعیف': 35
            }

            lower_text = text.lower()
            score = 50  # default

            for keyword, pts in score_keywords.items():
                if keyword in lower_text:
                    score = pts
                    break

            is_correct = score >= 60
            understanding = 'excellent' if score >= 90 else 'good' if score >= 75 else 'fair' if score >= 60 else 'poor'

            return {
                "is_correct": is_correct,
                "score": score,
                "similarity_score": score,
                "understanding_level": understanding,
                "analysis": text[:200] if len(text) > 200 else text
            }

        except Exception:
            # Final fallback
            return {
                "is_correct": False,
                "score": 0,
                "similarity_score": 0,
                "understanding_level": "poor",
                "analysis": "خطا در ارزیابی پاسخ"
            }

    def _generate_teacher_feedback(self, evaluation_result, user_answer, expected_answer):
        """Generate teacher-like feedback and explanation in Persian"""
        try:
            client = configure_openai()

            understanding_level = evaluation_result.get('understanding_level', 'fair')
            analysis = evaluation_result.get('analysis', '')

            context_prompt = f"""
            نقش تو: معلم گرامر ایرانی که به زبان آموز کمک می‌کنی.

            پاسخ دانش آموز: "{user_answer}"
            پاسخ صحیح: "{expected_answer}"
            سطح درک: {understanding_level}
            تحلیل: {analysis}

            بازخورد آموزشی بده که:
            1. تشویق کنند باشد (حتی اگر اشتباه کرده)
            2. توضیح بده چرا پاسخ اشتباه است یا درست
            3. نکات گرامری مهم را یادآوری کن
            4. اگر اشتباه کرده، پاسخ صحیح را نشان بده
            5. نکاتی برای پیشرفت بده
            6. به زبان فارسی ساده و حمایتی بنویس

            اگر پاسخ درست است، تشویق کن و نکات تکمیلی بده.
            """

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "تو معلم گرامری هستی که به زبان آموزان ایرانی کمک می‌کنی. بازخورد حمایتی و آموزشی بده."},
                    {"role": "user", "content": context_prompt}
                ],
                temperature=0.7,
                max_tokens=400
            )

            feedback = response.choices[0].message.content.strip()
            return feedback

        except Exception as e:
            print(f"Teacher feedback generation error: {e}")
            # Fallback feedback
            if evaluation_result.get('is_correct'):
                return "آفرین! پاسخ شما درست است. سعی کنید نکات گرامری مشابه را در جملات دیگر هم به کار ببرید."
            else:
                return f"باز هم تلاش کن! پاسخ صحیح «{expected_answer}» است. نکات گرامری را دوباره مرور کنید."

    # Separate method for handling progress (GET and POST)
    def dispatch(self, request, *args, **kwargs):
        """Override dispatch to handle multiple endpoints separately"""
        if request.path.endswith('/progress/'):
            if request.method == 'GET':
                return self.get_progress(request, *args, **kwargs)
            elif request.method == 'POST':
                return self.save_progress(request, *args, **kwargs)
        elif request.path.endswith('/tts/'):
            if request.method == 'POST':
                return self.handle_tts(request, *args, **kwargs)
            else:
                return JsonResponse({'error': 'Method not allowed'}, status=405)
        elif request.path.endswith('/speech-to-text/'):
            if request.method == 'POST':
                return self.handle_speech_to_text(request, *args, **kwargs)
            else:
                return JsonResponse({'error': 'Method not allowed'}, status=405)
        elif request.path.endswith('/evaluate-semantic/'):
            if request.method == 'POST':
                return self.handle_semantic_evaluation(request, *args, **kwargs)
            else:
                return JsonResponse({'error': 'Method not allowed'}, status=405)
        elif request.path.endswith('/ask/'):
            if request.method == 'POST':
                return self._handle_qa_request(request, kwargs['part_id'])
            else:
                return JsonResponse({'error': 'Method not allowed'}, status=405)
        return super().dispatch(request, *args, **kwargs)

    def get_progress(self, request, part_id):
        """Get grammar progress"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

            # Get progress for this part
            progress = ProgressTracker.objects.filter(
                user=request.user,
                part=part
            ).first()

            # Get grammar-specific data
            if part.content and isinstance(part.content, dict):
                trainings = part.content.get('trainings', [])
                current_lesson_index = 0

                if progress:
                    # Try to get current lesson index from progress data
                    progress_data = getattr(progress, 'data', {}) or {}
                    current_lesson_index = progress_data.get('current_lesson_index', 0)

                return JsonResponse({
                    'current_lesson_index': current_lesson_index,
                    'progress_percentage': progress.progress_percentage if progress else 0,
                    'completed': progress.completed if progress else False,
                    'lessons_count': len(trainings)
                })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def save_progress(self, request, part_id):
        """Save grammar progress with lesson and course context"""
        try:
            import json
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

            data = json.loads(request.body) if request.body else request.POST
            current_lesson_index = int(data.get('current_lesson_index', 0))
            lesson_id = data.get('lesson_id')
            course_id = data.get('course_id')
            progress_data = data.get('progress_data', {})

            # Create or update progress tracker
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={
                    'lesson': part.lesson if hasattr(part, 'lesson') else None,
                    'course': part.lesson.course if hasattr(part, 'lesson') and part.lesson else None,
                    'score': 0
                }
            )

            # Update lesson and course if provided
            if lesson_id:
                from apps.course.models import LessonsModel
                try:
                    lesson = LessonsModel.objects.get(id=lesson_id)
                    progress.lesson = lesson
                    progress.course = lesson.course
                except LessonsModel.DoesNotExist:
                    pass

            # Update progress data
            updated_progress_data = getattr(progress, 'data', {}) or {}
            updated_progress_data.update(progress_data)
            updated_progress_data['current_lesson_index'] = current_lesson_index

            # Save progress information (use the model's update_progress method if available)
            progress.update_progress(
                score=updated_progress_data.get('current_score', 0),
                completed=updated_progress_data.get('completed', False),
                data=updated_progress_data
            )

            return JsonResponse({
                'success': True,
                'created': created,
                'progress_id': progress.id
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class VocabularyProgressView(LoginRequiredMixin, View):
    """API for managing vocabulary word progress"""

    def get(self, request, part_id):
        """Get word progress for a vocabulary part"""
        from apps.assessment.models import VocabularyWordProgress, ProgressTracker

        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary')

            # Get all word progress for this user/part
            word_progress = VocabularyWordProgress.objects.filter(
                user=request.user,
                part=part
            )

            # Get part-level progress
            part_progress = ProgressTracker.objects.filter(
                user=request.user,
                part=part
            ).first()

            # Format response to match frontend expectations
            progress_data = {}
            for wp in word_progress:
                progress_data[wp.word] = {
                    'progress': min(100, (wp.correct_pronunciation_count / 3) * 100 if wp.correct_pronunciation_count > 0 else 0),
                    'attempts_count': wp.attempts_count,
                    'correct_pronunciation_count': wp.correct_pronunciation_count,
                    'is_mastered': wp.is_mastered,
                    'avg_pronunciation_score': wp.avg_pronunciation_score,
                    'meaning': wp.meaning
                }

            response_data = {
                'word_progress': progress_data,
                'part_progress': {
                    'score': part_progress.score if part_progress else 0,
                    'progress_percentage': part_progress.progress_percentage if part_progress else 0,
                    'completed': part_progress.completed if part_progress else False
                },
                'total_mastered': word_progress.filter(is_mastered=True).count(),
                'total_words': len(progress_data)
            }

            # Add current word index from progress tracker
            part_progress = ProgressTracker.objects.filter(
                user=request.user,
                part=part
            ).first()

            response_data['current_word_index'] = part_progress.current_vocabulary_word_index if part_progress else 0

            return JsonResponse(response_data)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Update or create word progress (with vocabulary lesson position tracking)"""
        from apps.assessment.models import VocabularyWordProgress, ProgressTracker

        try:
            import json
            part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary')

            data = json.loads(request.body)
            word = data.get('word', '').lower().strip()
            progress = data.get('progress', 0)
            attempts = data.get('attempts_count', 0)
            correct_count = data.get('correct_pronunciation_count', 0)
            is_mastered = data.get('is_mastered', False)

            # Handle current word index saving
            current_word_index = data.get('current_word_index', None)

            # Get or create word progress
            word_progress, created = VocabularyWordProgress.objects.get_or_create(
                user=request.user,
                part=part,
                word=word,
                defaults={
                    'meaning': data.get('meaning', word),
                    'attempts_count': attempts,
                    'correct_pronunciation_count': correct_count,
                    'is_mastered': is_mastered
                }
            )

            # Update existing record
            if not created:
                word_progress.attempts_count = max(word_progress.attempts_count, attempts)
                word_progress.correct_pronunciation_count = max(word_progress.correct_pronunciation_count, correct_count)
                word_progress.is_mastered = word_progress.is_mastered or is_mastered
                word_progress.save()

            # Update current word index if provided (for lesson position tracking)
            if current_word_index is not None:
                part_progress, created = ProgressTracker.objects.get_or_create(
                    user=request.user,
                    part=part,
                    defaults={'current_vocabulary_word_index': current_word_index}
                )
                if not created:
                    part_progress.current_vocabulary_word_index = current_word_index
                    part_progress.save()

            return JsonResponse({
                'success': True,
                'created': created,
                'word_progress': {
                    'progress': progress,
                    'attempts_count': word_progress.attempts_count,
                    'correct_pronunciation_count': word_progress.correct_pronunciation_count,
                    'is_mastered': word_progress.is_mastered
                },
                'current_word_index': current_word_index if current_word_index is not None else part_progress.current_vocabulary_word_index if 'part_progress' in locals() else 0
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)





class WritingPracticeView(LoginRequiredMixin, View):
    """Writing practice with AI evaluation"""

    def get(self, request, part_id):
        """Display writing practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Writing')

        # Get trainings (writing prompts)
        trainings = part.trainings.all().order_by('order')

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'trainings': [
                {
                    'id': training.id,
                    'title': training.title,
                    'content': training.get_type_specific_content(),
                    'order': training.order
                }
                for training in trainings
            ],
            'instructions': {
                'title': 'تمرین نوشتن',
                'steps': [
                    'موضوع را به دقت بخوانید',
                    'متن خود را بنویسید',
                    'از راهنمایی‌های ارائه شده استفاده کنید',
                    'پس از نوشتن، برای ارزیابی کلیک کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate writing submission"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Writing')

            data = json.loads(request.body)
            submitted_text = data.get('text', '').strip()

            if not submitted_text:
                return JsonResponse({'error': 'متن نوشته شده لازم است'}, status=400)

            # Use WritingEvaluator
            evaluator = WritingEvaluator(part, request.user)
            result = evaluator.evaluate(submitted_text)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('evaluation', {}).get('overall_score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class ReadingPracticeView(LoginRequiredMixin, View):
    """Reading practice with text comprehension and pronunciation evaluation"""

    def get(self, request, part_id):
        """Display reading practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Reading')

        # Get trainings (reading passages)
        trainings = part.trainings.all().order_by('order')

        # Get questions for reading comprehension
        questions = QuestionsModel.objects.filter(part=part).order_by('created_at')

        # Prepare reading passage data
        reading_data = []
        for training in trainings:
            passage_data = training.get_type_specific_content()
            if passage_data:
                # Handle both string content and dictionary content
                if isinstance(passage_data, str):
                    content_text = passage_data
                elif isinstance(passage_data, dict):
                    content_text = passage_data.get('text', '')
                else:
                    content_text = str(passage_data)

                reading_data.append({
                    'id': training.id,
                    'title': training.title,
                    'content': content_text,
                    'image_url': training.image.url if training.image else None,
                    'audio_url': training.voice.url if training.voice else None,
                    'order': training.order
                })

        return render(request, 'lesson/reading.html', {
            'part_id': part.id,
            'part': part,
            'readings': reading_data,
            'questions': [
                {
                    'id': question.id,
                    'question_text': question.question_text,
                    'question_type': question.question_type,
                    'options': question.get_options_list(),
                    'answer': question.answer,  # Correct answer for client-side feedback
                    'image_url': question.image.url if question.image else None,
                    'audio_url': question.voice.url if question.voice else None,
                    'explanation': question.explanation
                }
                for question in questions
            ],
            'instructions': {
                'title': 'تمرین خواندن',
                'steps': [
                    'متن را یک بار کامل گوش دهید',
                    'خطوط مشخص شده را با تلفظ درست بخوانید',
                    'اشتباهات خود را تصحیح کنید',
                    'سوالات درک مطلب را پاسخ دهید',
                    'سرعت پخش صدا را تنظیم کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Handle reading practice submissions"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Reading')
            data = json.loads(request.body)
            submission_type = data.get('type', '')

            if submission_type == 'reading_evaluation':
                # Handle reading aloud evaluation
                return self._evaluate_reading_practice(request, part, data)
            elif submission_type == 'comprehension_answers':
                # Handle comprehension questions
                return self._evaluate_comprehension_answers(request, part, data)
            elif submission_type == 'tts_request':
                # Handle text-to-speech requests
                return self._handle_tts_request(request, part, data)
            else:
                return JsonResponse({'error': 'نوع درخواست نامعتبر'}, status=400)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _evaluate_reading_practice(self, request, part, data):
        """Evaluate user's reading aloud performance"""
        # For now, return a basic success response
        # In production, this would use AI to evaluate pronunciation
        return JsonResponse({
            'evaluation': {
                'score': 85,
                'feedback': 'خواندن خوبی داشتید! توجه بیشتری به تلفظ حروف صدادار داشته باشید.',
              'suggestions': ['سرعت خواندن را کمی کاهش دهید', 'تأکید کلمات مهم را رعایت کنید']
            },
            'success': True
        })

    def _evaluate_comprehension_answers(self, request, part, data):
        """Evaluate reading comprehension answers"""
        try:
            answers = data.get('answers', {})

            if not answers:
                return JsonResponse({'error': 'پاسخ‌ها لازم است'}, status=400)

            # Use QuestionEvaluator with reading comprehension questions
            evaluator = QuestionEvaluator(part, request.user)
            result = evaluator.evaluate(answers)

            # Update progress - use proper hierarchical tracking
            progress, created = ProgressTracker.get_or_create_part_progress(
                user=request.user,
                part=part
            )
            progress.update_progress(result.get('score', 0), completed=True)

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _handle_tts_request(self, request, part, data):
        """Handle text-to-speech requests for reading practice"""
        try:
            import requests
            from config.aiapi import text_to_speech

            text = data.get('text', '').strip()
            voice_type = data.get('voice_type', 'female')
            speed = float(data.get('speed', 1.0))

            if not text:
                return JsonResponse({'error': 'متن TTS لازم است'}, status=400)

            # Generate TTS audio
            tts_result = text_to_speech(text, voice_type=voice_type)

            if tts_result.get('success'):
                return JsonResponse({
                    'success': True,
                    'audio_data': tts_result.get('audio_data'),
                    'speed': speed
                })
            else:
                return JsonResponse({'error': 'خطا در تولید TTS'}, status=500)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class ListeningPracticeView(LoginRequiredMixin, View):
    """Listening practice with audio playback"""

    def get(self, request, part_id):
        """Display listening practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Listening')

        # Get questions for this part
        questions = QuestionsModel.objects.filter(part=part)

        # Get audio variants if available
        audio_variants = part.content.get('audio_variants', {})

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'audio_variants': audio_variants,
            'questions': [
                {
                    'id': question.id,
                    'question_text': question.question_text,
                    'question_type': question.question_type,
                    'options': question.get_options_list(),
                    'audio_url': question.voice.url if question.voice else None
                }
                for question in questions
            ],
            'instructions': {
                'title': 'تمرین شنیداری',
                'steps': [
                    'فایل صوتی را پخش کنید',
                    'با دقت به صدا گوش دهید',
                    'سوالات را پاسخ دهید',
                    'در صورت نیاز، صدا را دوباره پخش کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate listening comprehension"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Listening')

            data = json.loads(request.body)
            answers = data.get('answers', {})

            if not answers:
                return JsonResponse({'error': 'پاسخ‌ها لازم است'}, status=400)

            # Use ListeningEvaluator
            evaluator = ListeningEvaluator(part, request.user)
            result = evaluator.evaluate(answers)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


# ==================== PROGRESS AND DASHBOARD VIEWS ====================

class StudentProgressView(LoginRequiredMixin, View):
    """Student progress dashboard"""

    def get(self, request, course_id=None):
        """Get student progress for course or all courses"""
        if course_id:
            # Progress for specific course
            course = get_object_or_404(CoursesModel, id=course_id)
            lessons = LessonsModel.objects.filter(course=course).order_by('order')
        else:
            # Progress for all courses user is enrolled in
            from apps.course.models import CourseEnrollment
            enrolled_course_ids = CourseEnrollment.objects.filter(
                student=request.user,
                status='active'
            ).values_list('course_id', flat=True)

            lessons = LessonsModel.objects.filter(
                course_id__in=enrolled_course_ids
            ).order_by('course', 'order')

        progress_data = []
        for lesson in lessons:
            # Get parts for this lesson (reverse relationship)
            lesson_parts = PartsModel.objects.filter(lesson=lesson).order_by('order')
            lesson_progress = []

            for part in lesson_parts:
                progress = ProgressTracker.objects.filter(
                    user=request.user,
                    part=part
                ).first()

                lesson_progress.append({
                    'part_id': part.id,
                    'title': part.title,
                    'type': part.type_part,
                    'completed': progress.completed if progress else False,
                    'score': progress.score if progress else 0,
                    'last_activity': progress.last_activity.isoformat() if progress else None
                })

            progress_data.append({
                'lesson_id': lesson.id,
                'title': lesson.title,
                'parts': lesson_progress
            })

        return JsonResponse({
            'progress': progress_data,
            'overall_stats': self._calculate_overall_stats(request.user)
        })

    def _calculate_overall_stats(self, user):
        """Calculate overall progress statistics"""
        total_parts = ProgressTracker.objects.filter(user=user).count()
        completed_parts = ProgressTracker.objects.filter(user=user, completed=True).count()

        if total_parts == 0:
            return {'completion_rate': 0, 'average_score': 0}

        return {
            'completion_rate': (completed_parts / total_parts) * 100,
            'average_score': ProgressTracker.objects.filter(user=user).aggregate(
                models.Avg('score')
            )['score__avg'] or 0
        }


# ==================== PHASE 2: ADVANCED LEARNING VIEWS ====================

class ConversationPracticeView(LoginRequiredMixin, View):
    """Conversation practice with AI dialogue"""

    def get(self, request, part_id):
        """Display conversation practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Conversation')

        # Get trainings (conversation segments)
        trainings = part.trainings.all().order_by('order')

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'trainings': [
                {
                    'id': training.id,
                    'title': training.title,
                    'content': training.get_type_specific_content(),
                    'order': training.order,
                    'audio_url': training.voice.url if training.voice else None
                }
                for training in trainings
            ],
            'instructions': {
                'title': 'تمرین مکالمه',
                'steps': [
                    'مکالمه را یک بار کامل گوش دهید',
                    'متن مکالمه را روی صفحه ببینید',
                    'یک طرف مکالمه را انتخاب کنید',
                    'با هوش مصنوعی صحبت کنید',
                    'اشتباهات خود را ببینید و اصلاح کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Handle conversation practice and evaluation"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Conversation')

            data = json.loads(request.body)
            conversation_data = data.get('conversation_data', {})

            if not conversation_data:
                return JsonResponse({'error': 'داده‌های مکالمه لازم است'}, status=400)

            # Use ConversationEvaluator
            evaluator = ConversationEvaluator(part, request.user)
            result = evaluator.evaluate(conversation_data)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class QuestionAssessmentView(LoginRequiredMixin, View):
    """General question assessment with multiple types"""

    def get(self, request, part_id):
        """Display question assessment interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Question')

        # Get questions for this part
        questions = QuestionsModel.objects.filter(part=part)

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'questions': [
                {
                    'id': question.id,
                    'question_text': question.question_text,
                    'question_type': question.question_type,
                    'options': question.get_options_list(),
                    'image_url': question.image.url if question.image else None
                }
                for question in questions
            ],
            'instructions': {
                'title': 'ارزیابی سوالات',
                'steps': [
                    'سوالات را به دقت بخوانید',
                    'پاسخ مناسب را انتخاب کنید',
                    'در صورت اشتباه، توضیحات را ببینید',
                    'از توضیحات برای یادگیری استفاده کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate question answers"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Question')

            data = json.loads(request.body)
            answers = data.get('answers', {})

            if not answers:
                return JsonResponse({'error': 'پاسخ‌ها لازم است'}, status=400)

            # Use QuestionEvaluator
            evaluator = QuestionEvaluator(part, request.user)
            result = evaluator.evaluate(answers)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class VocabularyExerciseView(LoginRequiredMixin, View):
    """Vocabulary exercise with word-based questions"""

    def get(self, request, part_id):
        """Display vocabulary exercise interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary Exercise')

        # Get trainings (display words)
        trainings = part.trainings.all().order_by('order')

        # Get questions for this part
        questions = QuestionsModel.objects.filter(part=part)

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'display_words': [
                {
                    'id': training.id,
                    'title': training.title,
                    'content': training.get_type_specific_content(),
                    'order': training.order
                }
                for training in trainings
            ],
            'questions': [
                {
                    'id': question.id,
                    'question_text': question.question_text,
                    'question_type': question.question_type,
                    'options': question.get_options_list()
                }
                for question in questions
            ],
            'instructions': {
                'title': 'تمرین واژگان',
                'steps': [
                    'کلمات نمایش داده شده را ببینید',
                    'سوالات را بر اساس کلمات پاسخ دهید',
                    'در صورت اشتباه، معنی فارسی را ببینید',
                    'کلمات را بهتر یاد بگیرید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate vocabulary exercise answers"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary Exercise')

            data = json.loads(request.body)
            answers = data.get('answers', {})

            if not answers:
                return JsonResponse({'error': 'پاسخ‌ها لازم است'}, status=400)

            # Use VocabularyExerciseEvaluator
            evaluator = VocabularyExerciseEvaluator(part, request.user)
            result = evaluator.evaluate(answers)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class WordPronunciationView(LoginRequiredMixin, View):
    """Word pronunciation practice with teaching"""

    def get(self, request, part_id):
        """Display word pronunciation interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Word Pronunciation')

        # Get trainings (pronunciation teachings)
        trainings = part.trainings.all().order_by('order')

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'trainings': [
                {
                    'id': training.id,
                    'title': training.title,
                    'content': training.get_type_specific_content(),
                    'order': training.order,
                    'audio_url': training.voice.url if training.voice else None
                }
                for training in trainings
            ],
            'instructions': {
                'title': 'تمرین تلفظ کلمات',
                'steps': [
                    'توضیحات فارسی تلفظ را بخوانید',
                    'به صدای نمونه گوش دهید',
                    'سوال را بر اساس صدا پاسخ دهید',
                    'در صورت اشتباه، تلفظ صحیح را دوباره یاد بگیرید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate word pronunciation"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Word Pronunciation')

            if 'audio' not in request.FILES:
                return JsonResponse({'error': 'فایل صوتی لازم است'}, status=400)

            target_word = request.POST.get('target_word', '').strip()
            if not target_word:
                return JsonResponse({'error': 'کلمه هدف مشخص نشده'}, status=400)

            # Use WordPronunciationEvaluator
            evaluator = WordPronunciationEvaluator(part, request.user)
            result = evaluator.evaluate(request.FILES['audio'], target_word)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('evaluation', {}).get('score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


# ==================== DASHBOARD VIEWS WITH TEMPLATES ====================

class StudentDashboardView(LoginRequiredMixin, View):
    """Main student dashboard view"""

    def get(self, request):
        """Render student dashboard template"""
        # Get all courses user is enrolled in (courses are now admin-created)
        from apps.course.models import CourseEnrollment
        enrolled_course_ids = CourseEnrollment.objects.filter(
            student=request.user,
            status='active'
        ).values_list('course_id', flat=True)

        courses = CoursesModel.objects.filter(
            id__in=enrolled_course_ids
        ).order_by('-created_at')

        # Calculate overall statistics
        total_parts = ProgressTracker.objects.filter(user=request.user).count()
        completed_parts = ProgressTracker.objects.filter(user=request.user, completed=True).count()

        overall_stats = {
            'completion_rate': (completed_parts / total_parts * 100) if total_parts > 0 else 0,
            'average_score': ProgressTracker.objects.filter(user=request.user).aggregate(
                models.Avg('score')
            )['score__avg'] or 0,
            'total_parts': total_parts,
            'completed_parts': completed_parts
        }

        context = {
            'courses': courses,
            'overall_stats': overall_stats,
            'user': request.user
        }

        return render(request, 'dashboard/student-dashboard.html', context)


class DashboardLessonView(LoginRequiredMixin, View):
    """Dashboard lesson view"""

    def get(self, request, lesson_id):
        """Render dashboard lesson template"""
        lesson = get_object_or_404(LessonsModel, id=lesson_id)

        # Check if user is enrolled in the course (courses are now admin-created)
        from apps.course.models import CourseEnrollment
        if not CourseEnrollment.objects.filter(
            student=request.user,
            course=lesson.course,
            status='active'
        ).exists():
            return HttpResponse("Unauthorized - Please enroll in the course first", status=403)

        # Get parts for this lesson
        parts = PartsModel.objects.filter(lesson=lesson).order_by('order')

        # Get progress for each part
        parts_with_progress = []
        for part in parts:
            progress = ProgressTracker.objects.filter(
                user=request.user,
                part=part
            ).first()

            part_info = self._get_part_info(part)

            parts_with_progress.append({
                'part': part,
                'progress': progress,
                'info': part_info
            })

        context = {
            'lesson': lesson,
            'parts_with_progress': parts_with_progress,
            'user': request.user
        }

        return render(request, 'dashboard/dashboard-lesson.html', context)

    def _get_part_info(self, part):
        """Get part-specific information for dashboard display"""
        part_type = part.type_part

        if part_type == 'Vocabulary':
            return {
                'icon': 'vocabulary',
                'description': 'تمرین واژگان با ارزیابی تلفظ',
                'color': 'blue',
                'url_name': 'course:vocabulary_practice'
            }
        elif part_type == 'Grammar':
            return {
                'icon': 'grammar',
                'description': 'تمرین گرامر با آزمون',
                'color': 'green',
                'url_name': 'course:grammar_practice'
            }
        elif part_type == 'Writing':
            return {
                'icon': 'writing',
                'description': 'تمرین نوشتن با ارزیابی هوش مصنوعی',
                'color': 'purple',
                'url_name': 'course:writing_practice'
            }
        elif part_type == 'Listening':
            return {
                'icon': 'listening',
                'description': 'تمرین شنیداری با پخش صدا',
                'color': 'orange',
                'url_name': 'course:listening_practice'
            }
        elif part_type == 'Conversation':
            return {
                'icon': 'conversation',
                'description': 'تمرین مکالمه با هوش مصنوعی',
                'color': 'red',
                'url_name': 'course:conversation_practice'
            }
        elif part_type == 'Question':
            return {
                'icon': 'question',
                'description': 'ارزیابی سوالات متنوع',
                'color': 'yellow',
                'url_name': 'course:question_assessment'
            }
        elif part_type == 'Vocabulary Exercise':
            return {
                'icon': 'vocabulary-exercise',
                'description': 'تمرین واژگان با سوالات',
                'color': 'teal',
                'url_name': 'course:vocabulary_exercise'
            }
        elif part_type == 'Word Pronunciation':
            return {
                'icon': 'pronunciation',
                'description': 'تمرین تلفظ کلمات',
                'color': 'pink',
                'url_name': 'course:word_pronunciation'
            }
        else:
            return {
                'icon': 'default',
                'description': 'تمرین عمومی',
                'color': 'gray',
                'url_name': None
            }


class DashboardCourseView(LoginRequiredMixin, View):
    """Dashboard course view"""

    def get(self, request, course_id):
        """Render dashboard course template"""
        course = get_object_or_404(CoursesModel, id=course_id)

        # Check if user is enrolled in the course (courses are now admin-created)
        from apps.course.models import CourseEnrollment
        if not CourseEnrollment.objects.filter(
            student=request.user,
            course=course,
            status='active'
        ).exists():
            return HttpResponse("Unauthorized - Please enroll in the course first", status=403)

        # Get lessons for this course
        lessons = LessonsModel.objects.filter(course=course).order_by('order')

        # Get progress for each lesson
        lessons_with_progress = []
        for lesson in lessons:
            parts = PartsModel.objects.filter(lesson=lesson).order_by('order')
            total_parts = parts.count()
            completed_parts = ProgressTracker.objects.filter(
                user=request.user,
                part__in=parts,
                completed=True
            ).count()

            lessons_with_progress.append({
                'lesson': lesson,
                'total_parts': total_parts,
                'completed_parts': completed_parts,
                'completion_rate': (completed_parts / total_parts * 100) if total_parts > 0 else 0
            })

        context = {
            'course': course,
            'lessons_with_progress': lessons_with_progress,
            'user': request.user
        }

        return render(request, 'dashboard/dashboard-course.html', context)


# ==================== COURSE LISTING VIEWS ====================

class CourseListView(LoginRequiredMixin, View):
    """Course listing view for students"""

    def get(self, request):
        """Display course listing page"""
        from apps.course.models import CoursesModel, CourseEnrollment

        # Get all published courses (only admins can create courses)
        courses = CoursesModel.objects.filter(status='published').order_by('-created_at')

        # Get user's enrolled courses
        enrolled_course_ids = CourseEnrollment.objects.filter(
            student=request.user,
            status='active'
        ).values_list('course_id', flat=True)

        # Handle show_all parameter first
        show_all = request.GET.get('show_all', '0') == '1'

        # Get user's level from new assessment system if available - this is also done below for has_completed_assessment
        try:
            from apps.assessment.models import UserLevel
            user_level_obj = UserLevel.objects.get(user=request.user)
            user_level = user_level_obj.level
        except UserLevel.DoesNotExist:
            user_level = None
            user_level_obj = None

        # Apply level filtering only if NOT showing all courses
        if not show_all and user_level:
            courses = courses.filter(level=user_level)

        # Handle search and filters
        search_query = request.GET.get('search', '')
        age_group = request.GET.get('age_group', '')
        level_filter = request.GET.get('level', '')

        if search_query:
            courses = courses.filter(title__icontains=search_query)

        if age_group:
            courses = courses.filter(age_group=age_group)

        if level_filter:
            courses = courses.filter(level=level_filter)

        # If not showing all courses, limit to first 6 (for users without assessment)
        if not show_all:
            if not user_level:
                courses = courses[:6]  # Show only first 6 courses for users without assessment
            # If user has assessment, show all courses (they'll be filtered by level)

        # Get filter options
        age_groups = [
            ('children', 'کودکان'),
            ('teenagers', 'نوجوانان'),
            ('adults', 'بزرگسالان')
        ]

        levels = [
            ('beginner', 'مبتدی'),
            ('intermediate', 'متوسط'),
            ('advanced', 'پیشرفته')
        ]

        # Check if user has completed level assessment
        try:
            from apps.assessment.models import UserLevel
            user_level_obj = UserLevel.objects.get(user=request.user)
            user_level = user_level_obj.level
            has_completed_assessment = True
        except UserLevel.DoesNotExist:
            user_level = None
            has_completed_assessment = False

        context = {
            'courses': courses,
            'enrolled_course_ids': list(enrolled_course_ids),
            'search_query': search_query,
            'selected_age_group': age_group,
            'selected_level': level_filter,
            'age_groups': age_groups,
            'levels': levels,
            'has_taken_level_test': bool(user_level),
            'has_completed_assessment': has_completed_assessment,
            'is_default_filter': bool(user_level and not show_all),
            'show_all': show_all
        }

        return render(request, 'courses/course.html', context)


class CourseDetailView(LoginRequiredMixin, View):
    """Course detail view"""

    def get(self, request, course_id):
        """Display course detail page"""
        from apps.course.models import CoursesModel, CourseEnrollment

        course = get_object_or_404(CoursesModel, id=course_id)

        # Check if user is enrolled
        try:
            enrollment = CourseEnrollment.objects.get(
                student=request.user,
                course=course,
                status='active'
            )
            user_has_course = True
        except CourseEnrollment.DoesNotExist:
            user_has_course = False

        # Check if user has completed level assessment
        try:
            from apps.assessment.models import UserLevel
            user_level_obj = UserLevel.objects.get(user=request.user)
            user_level = user_level_obj.level
            has_completed_assessment = True
        except UserLevel.DoesNotExist:
            user_level = None
            has_completed_assessment = False

        # Get course comments
        comments = course.comments.all().order_by('-created_at')[:10]

        # Calculate average rating
        avg_rating = course.comments.aggregate(models.Avg('rating'))['rating__avg'] or 0
        total_comments = course.comments.count()

        # Get FAQ for this course
        faq_courses = course.faq.all()

        context = {
            'course': course,
            'user_has_course': user_has_course,
            'has_completed_assessment': has_completed_assessment,
            'comments': comments,
            'avg_rating': avg_rating,
            'total_comments': total_comments,
            'faq_courses': faq_courses
        }

        return render(request, 'courses/course-detail.html', context)

    def post(self, request, course_id):
        """Handle course enrollment"""
        from apps.course.models import CourseEnrollment

        course = get_object_or_404(CoursesModel, id=course_id)

        # Check if already enrolled
        if CourseEnrollment.objects.filter(
            student=request.user,
            course=course,
            status='active'
        ).exists():
            return JsonResponse({'error': 'Already enrolled'}, status=400)

        # Create enrollment
        CourseEnrollment.objects.create(
            student=request.user,
            course=course,
            status='active'
        )

        return JsonResponse({'success': True})


class CreateCommentView(LoginRequiredMixin, View):
    """Create course comment"""

    def post(self, request, course_id):
        """Create a new comment"""
        from apps.course.models import CourseComment

        course = get_object_or_404(CoursesModel, id=course_id)

        rating = request.POST.get('rating')
        comment_text = request.POST.get('comment')

        if not rating or not comment_text:
            return JsonResponse({'error': 'Rating and comment are required'}, status=400)

        # Create comment
        CourseComment.objects.create(
            course=course,
            user=request.user,
            rating=int(rating),
            comment=comment_text
        )

        return JsonResponse({'success': True})


# Create your views here.

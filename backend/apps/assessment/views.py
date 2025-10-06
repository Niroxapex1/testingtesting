from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django.db import models
from django.core.files.base import ContentFile
from django.core.management import call_command
import json
import base64
import traceback
from apps.assessment.models import (
    LevelAssessment, AssessmentQuestion, AssessmentResponse, UserLevel
)
from apps.account.models import CustomUser
from config.aiapi import configure_openai


class LevelDeterminationView(LoginRequiredMixin, View):
    """Main level determination assessment view"""

    def get(self, request):
        """Render the level determination template"""
        # Check if user already has a level assessment
        try:
            existing_assessment = LevelAssessment.objects.get(user=request.user)
            if existing_assessment.status == 'completed':
                # User already completed assessment, show results
                return self._show_completed_assessment(request, existing_assessment)
            elif existing_assessment.status == 'in_progress':
                # Resume existing assessment
                return self._resume_assessment(request, existing_assessment)
        except LevelAssessment.DoesNotExist:
            # Create new assessment
            pass

        return render(request, 'assessments/Determinelevel.html', {
            'can_start': True,
            'user': request.user
        })

    def _show_completed_assessment(self, request, assessment):
        """Show completed assessment results"""
        try:
            user_level = UserLevel.objects.get(user=request.user)
            context = {
                'assessment_completed': True,
                'user_level': user_level,
                'can_retake': False,  # One-time only
                'user': request.user
            }
            return render(request, 'assessments/Determinelevel.html', context)
        except UserLevel.DoesNotExist:
            # Assessment completed but no level record - error
            return HttpResponse("Assessment completed but level not determined. Please contact support.", status=500)

    def _resume_assessment(self, request, assessment):
        """Resume in-progress assessment"""
        context = {
            'can_resume': True,
            'assessment_id': assessment.id,
            'current_question_index': assessment.current_question_index,
            'progress_percentage': assessment.get_progress_percentage(),
            'user': request.user
        }
        return render(request, 'assessments/Determinelevel.html', context)


class StartAssessmentView(LoginRequiredMixin, View):
    """Start a new level determination assessment"""

    def post(self, request):
        """Create and start a new assessment"""
        try:
            # Check if user already has an assessment
            try:
                existing_assessment = LevelAssessment.objects.get(user=request.user)
                if existing_assessment.status == 'completed':
                    return JsonResponse({
                        'success': False,
                        'error': 'Assessment already completed. Cannot start new assessment.'
                    }, status=400)
                elif existing_assessment.status == 'in_progress':
                    # Return success with existing assessment ID to allow resume
                    return JsonResponse({
                        'success': True,
                        'assessment_id': existing_assessment.id,
                        'message': 'Assessment resumed successfully',
                        'resumed': True
                    })
                else:
                    # Reset existing assessment
                    existing_assessment.status = 'in_progress'
                    existing_assessment.started_at = timezone.now()
                    existing_assessment.current_question_index = 0
                    existing_assessment.answered_questions = 0
                    existing_assessment.correct_answers = 0
                    existing_assessment.save()
                    assessment = existing_assessment
            except LevelAssessment.DoesNotExist:
                # Create new assessment
                assessment = LevelAssessment.objects.create(
                    user=request.user,
                    status='in_progress',
                    started_at=timezone.now()
                )

            return JsonResponse({
                'success': True,
                'assessment_id': assessment.id,
                'message': 'Assessment started successfully',
                'resumed': False
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class GetAssessmentQuestionsView(LoginRequiredMixin, View):
    """Get questions for level determination assessment"""

    def get(self, request, assessment_id):
        """Get questions for the assessment"""
        try:
            assessment = get_object_or_404(
                LevelAssessment,
                id=assessment_id,
                user=request.user
            )

            if assessment.status != 'in_progress':
                return JsonResponse({
                    'success': False,
                    'error': 'Assessment not in progress'
                }, status=400)

            # Get questions based on difficulty progression
            questions = self._get_progressive_questions(assessment.current_question_index)

            return JsonResponse({
                'success': True,
                'questions': questions,
                'current_index': assessment.current_question_index,
                'total_questions': 20,  # Fixed number for level assessment
                'progress_percentage': assessment.get_progress_percentage()
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

    def _get_progressive_questions(self, current_index):
        """Get questions with progressive difficulty from database, filtered by user's age group"""
        # Filter questions by user's age group
        user_age_group = getattr(self.request.user, 'age_group', 'all')
        questions_query = AssessmentQuestion.objects.filter(is_active=True)

        # Filter by age group (questions marked 'all' are included for all groups)
        if user_age_group != 'all':
            questions_query = questions_query.filter(
                models.Q(age_group=user_age_group) | models.Q(age_group='all')
            )

        # Get questions with progressive difficulty
        questions = questions_query.order_by('difficulty', 'created_at')

        # If no questions match the age group, use all questions as fallback
        if not questions.exists():
            questions = AssessmentQuestion.objects.filter(is_active=True).order_by('difficulty', 'created_at')

        # If still no questions, use fallback questions
        if not questions.exists():
            return self._get_fallback_questions(current_index)

        # Convert ALL questions to the format expected by frontend (not just 5)
        formatted_questions = []
        for i, question in enumerate(questions, 1):
            # Get media files for this question
            media_files = self._get_question_media(question)

            formatted_questions.append({
                'id': question.id,
                'text': question.question_text,
                'type': question.question_type,
                'options': question.get_options_list(),
                'difficulty': question.difficulty,
                'media': media_files,  # Add media information
                'estimated_time': question.estimated_time_seconds
            })

        return formatted_questions

    def _get_question_media(self, question):
        """Get media files for a specific question"""
        try:
            from apps.assessment.models import AssessmentQuestionMedia
            media_files = AssessmentQuestionMedia.objects.filter(
                question=question,
                is_active=True
            ).order_by('display_order')

            media_list = []
            for media in media_files:
                media_list.append({
                    'id': media.id,
                    'type': media.media_type,
                    'file_url': media.file.url if media.file else None,
                    'title': media.title,
                    'description': media.description,
                    'display_order': media.display_order
                })

            return media_list
        except Exception as e:
            print(f"Error getting media for question {question.id}: {e}")
            return []

    def _get_fallback_questions(self, current_index):
        """Fallback questions when database is empty"""
        fallback_questions = [
            {
                'id': 1,
                'text': 'What is your name?',
                'type': 'open_ended',
                'options': [],
                'difficulty': 1
            },
            {
                'id': 2,
                'text': 'Where are you from?',
                'type': 'open_ended',
                'options': [],
                'difficulty': 1
            },
            {
                'id': 3,
                'text': 'I _____ a student. (am/is/are)',
                'type': 'multiple_choice',
                'options': ['am', 'is', 'are'],
                'difficulty': 2
            },
            {
                'id': 4,
                'text': 'She _____ to school every day. (go/goes/going)',
                'type': 'multiple_choice',
                'options': ['go', 'goes', 'going'],
                'difficulty': 2
            },
            {
                'id': 5,
                'text': 'If I _____ rich, I would travel the world. (was/were/be/am)',
                'type': 'multiple_choice',
                'options': ['was', 'were', 'be', 'am'],
                'difficulty': 3
            }
        ]

        return fallback_questions[current_index:current_index+5]

    def _get_question_by_id(self, question_id):
        """Get question by ID from database"""
        try:
            question = AssessmentQuestion.objects.get(id=question_id, is_active=True)
            return {
                'id': question.id,
                'text': question.question_text,
                'type': question.question_type,
                'correct_answer': question.correct_answer,
                'explanation': question.explanation,
                'options': question.get_options_list(),
                'check_answer': lambda user_answer: question.check_answer(user_answer)
            }
        except AssessmentQuestion.DoesNotExist:
            return None


class SubmitAssessmentAnswerView(LoginRequiredMixin, View):
    """Submit answer to assessment question"""

    def post(self, request, assessment_id):
        """Submit answer to a question"""
        try:
            assessment = get_object_or_404(
                LevelAssessment,
                id=assessment_id,
                user=request.user
            )

            if assessment.status != 'in_progress':
                return JsonResponse({
                    'success': False,
                    'error': 'Assessment not in progress'
                }, status=400)

            # Handle both JSON data and form data (for audio files)
            question_id = None
            user_answer = ''
            time_taken = 0

            if request.content_type and 'application/json' in request.content_type:
                # Handle JSON data (legacy support)
                data = json.loads(request.body)
                question_id = data.get('question_id')
                user_answer = data.get('answer', '')
                time_taken = data.get('time_taken_seconds', 0)
            else:
                # Handle form data with audio files
                question_id = request.POST.get('question_id')
                user_answer = request.POST.get('answer', 'Audio response recorded')
                time_taken = int(request.POST.get('time_taken_seconds', 0))

            if not question_id:
                return JsonResponse({
                    'success': False,
                    'error': 'Question ID is required'
                }, status=400)

            # Get the question
            question = self._get_question_by_id(question_id)
            if not question:
                return JsonResponse({
                    'success': False,
                    'error': 'Question not found'
                }, status=404)

            # For audio responses, we need to process the audio file if provided
            audio_file = request.FILES.get('audio_file')
            evaluation_data = None
            is_correct_boolean = False

            if audio_file:
                # Process audio file and get transcript
                transcript = self._process_audio_file(audio_file)
                if transcript:
                    user_answer = transcript
                    # Evaluate the audio response using AI
                    evaluation_data = self._evaluate_audio_response(transcript, question)
                    # Extract boolean value for database
                    is_correct_boolean = bool(evaluation_data.get('is_correct', False))
                else:
                    # If we can't get transcript, still count as answered but with low score
                    is_correct_boolean = False
                    evaluation_data = {
                        'is_correct': False,
                        'score': 0,
                        'pronunciation_score': 0,
                        'grammar_score': 0,
                        'vocabulary_score': 0,
                        'fluency_score': 0,
                        'feedback': 'پاسخ صوتی دریافت نشد.',
                        'strengths': [],
                        'improvements': ['لطفاً دوباره سعی کنید'],
                        'overall_assessment': 'پاسخ ثبت نشد.'
                    }
            else:
                # For text answers, use the provided answer
                is_correct_boolean = question['check_answer'](user_answer) if 'check_answer' in question else False
                evaluation_data = {
                    'is_correct': is_correct_boolean,
                    'score': 50,
                    'pronunciation_score': 50,
                    'grammar_score': 50,
                    'vocabulary_score': 50,
                    'fluency_score': 50,
                    'feedback': 'پاسخ متنی شما ارزیابی شد.',
                    'strengths': ['تلاش شما'],
                    'improvements': ['تمرین بیشتر'],
                    'overall_assessment': 'پاسخ ثبت شد.'
                }

            # Get the question object for the response
            question_obj = AssessmentQuestion.objects.get(id=question_id)

            # Create response record - use boolean value for is_correct field
            response = AssessmentResponse.objects.create(
                assessment=assessment,
                question=question_obj,
                user_answer=user_answer,
                is_correct=is_correct_boolean,  # Only boolean value for database
                points_earned=1 if is_correct_boolean else 0,
                time_taken_seconds=time_taken
            )

            # Update assessment progress
            assessment.answered_questions += 1
            assessment.correct_answers += 1 if is_correct_boolean else 0
            assessment.current_question_index += 1
            assessment.save()

            # Return detailed AI evaluation results
            if not evaluation_data:
                evaluation_data = {
                    'score': 50,
                    'pronunciation_score': 50,
                    'grammar_score': 50,
                    'vocabulary_score': 50,
                    'fluency_score': 50,
                    'is_correct': is_correct_boolean,
                    'feedback': 'پاسخ شما ارزیابی شد.',
                    'strengths': ['تلاش شما'],
                    'improvements': ['تمرین بیشتر'],
                    'overall_assessment': 'پاسخ ثبت شد.'
                }

            return JsonResponse({
                'success': True,
                'is_correct': evaluation_data.get('is_correct', False),
                'explanation': question.get('explanation', ''),
                'next_question_index': assessment.current_question_index,
                'progress_percentage': assessment.get_progress_percentage(),
                'evaluation_details': {
                    'score': evaluation_data.get('score', 50),
                    'pronunciation_score': evaluation_data.get('pronunciation_score', 50),
                    'grammar_score': evaluation_data.get('grammar_score', 50),
                    'vocabulary_score': evaluation_data.get('vocabulary_score', 50),
                    'fluency_score': evaluation_data.get('fluency_score', 50),
                    'feedback': evaluation_data.get('feedback', 'پاسخ شما ارزیابی شد.'),
                    'strengths': evaluation_data.get('strengths', ['تلاش شما']),
                    'improvements': evaluation_data.get('improvements', ['تمرین بیشتر']),
                    'transcript': user_answer if audio_file else user_answer,
                    'question_type': question.get('type', 'audio')
                }
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

    def _get_question_by_id(self, question_id):
        """Get question by ID - helper method - uses AI evaluation like vocabulary app"""
        try:
            question = AssessmentQuestion.objects.get(id=question_id, is_active=True)

            # Extract the target text/answer from the question for AI evaluation
            target_text = question.question_text.strip()

            return {
                'id': question.id,
                'text': question.question_text,
                'type': 'audio',  # Treat as audio question
                'target_text': target_text,
                'check_answer': self._evaluate_audio_response,  # Use AI evaluation method
                'explanation': 'Audio response evaluated by AI.'
            }
        except AssessmentQuestion.DoesNotExist:
            # Fallback questions for audio assessment with target text for evaluation
            questions = {
                1: {
                    'text': 'What is your name?',
                    'type': 'audio',
                    'target_text': 'What is your name?',
                    'check_answer': self._evaluate_audio_response,
                    'explanation': 'Audio response evaluated by AI.'
                },
                2: {
                    'text': 'Where are you from?',
                    'type': 'audio',
                    'target_text': 'Where are you from?',
                    'check_answer': self._evaluate_audio_response,
                    'explanation': 'Audio response evaluated by AI.'
                },
                3: {
                    'text': 'I _____ a student. (am/is/are)',
                    'type': 'audio',
                    'target_text': 'I am a student.',
                    'check_answer': self._evaluate_audio_response,
                    'explanation': 'Audio response evaluated by AI.'
                },
                4: {
                    'text': 'She _____ to school every day. (go/goes/going)',
                    'type': 'audio',
                    'target_text': 'She goes to school every day.',
                    'check_answer': self._evaluate_audio_response,
                    'explanation': 'Audio response evaluated by AI.'
                },
                5: {
                    'text': 'If I _____ rich, I would travel the world. (was/were/be/am)',
                    'type': 'audio',
                    'target_text': 'If I were rich, I would travel the world.',
                    'check_answer': self._evaluate_audio_response,
                    'explanation': 'Audio response evaluated by AI.'
                }
            }
            return questions.get(int(question_id))

    def _process_audio_file(self, audio_file):
        """Process audio file and convert to text using speech-to-text"""
        try:
            # Save audio file temporarily
            import os
            import tempfile

            # Create temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                temp_file.write(audio_file.read())
                temp_file_path = temp_file.name

            try:
                # Configure OpenAI client
                client = configure_openai()

                # Open and read the audio file
                with open(temp_file_path, 'rb') as audio_file:
                    # Use OpenAI Whisper for speech-to-text
                    transcript_response = client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language="en"  # Assume English for assessment
                    )

                return transcript_response.text

            finally:
                # Clean up temp file
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)

        except Exception as e:
            print(f"Error processing audio file: {e}")
            return None

    def _evaluate_audio_response(self, user_transcript, question_data=None):
        """Use AI evaluation to return detailed score 0-100"""
        if not user_transcript or not user_transcript.strip():
            return {
                'score': 0,
                'pronunciation_score': 0,
                'grammar_score': 0,
                'vocabulary_score': 0,
                'fluency_score': 0,
                'is_correct': False,
                'feedback': 'پاسخ صوتی دریافت نشد.',
                'strengths': [],
                'improvements': ['لطفاً دوباره سعی کنید'],
                'overall_assessment': 'پاسخ ثبت نشد.'
            }

        try:
            # Configure OpenAI client
            client = configure_openai()

            # Get the target text from question data
            target_text = ""
            if question_data and 'target_text' in question_data:
                target_text = question_data['target_text']
            else:
                # Fallback: use a generic evaluation
                target_text = "Please provide a clear audio response"

            # Create comprehensive evaluation prompt with strict JSON format
            prompt = f"""
            You are an expert English language assessment evaluator. Evaluate this student's audio response comprehensively.

            Question/Expected Context: {target_text}
            Student's Response: "{user_transcript}"

            IMPORTANT: Return ONLY valid JSON without any additional text, markdown, or explanation.

            JSON format:
            {{
                "score": (numerical score 0-100),
                "pronunciation_score": (0-100),
                "grammar_score": (0-100),
                "vocabulary_score": (0-100),
                "fluency_score": (0-100),
                "is_correct": (true/false),
                "feedback": "Detailed feedback in Persian",
                "strengths": ["specific strengths identified"],
                "improvements": ["specific areas for improvement"],
                "overall_assessment": "Brief overall assessment in Persian"
            }}

            Evaluation Criteria:
            - Pronunciation (30%): Clarity, accent accuracy, word stress
            - Grammar (25%): Sentence structure, verb forms, articles
            - Vocabulary (20%): Word choice, appropriateness, range
            - Fluency (15%): Natural flow, hesitation, coherence
            - Relevance (10%): How well it answers the question

            Provide constructive feedback in Persian that helps the student improve.
            """

            # Get AI evaluation using better model
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert English language assessment evaluator. Provide detailed, constructive feedback in Persian. Return ONLY valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=800,
                temperature=0.3
            )

            result_text = response.choices[0].message.content.strip()

            # Clean the response text to extract JSON
            result_text = result_text.strip()

            # Remove markdown code blocks if present
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

            result_text = result_text.strip()

            # Parse JSON response
            try:
                import json
                evaluation_data = json.loads(result_text)

                # Ensure all required fields are present and valid
                evaluation_data['score'] = max(0, min(100, int(evaluation_data.get('score', 50))))
                evaluation_data['pronunciation_score'] = max(0, min(100, int(evaluation_data.get('pronunciation_score', 50))))
                evaluation_data['grammar_score'] = max(0, min(100, int(evaluation_data.get('grammar_score', 50))))
                evaluation_data['vocabulary_score'] = max(0, min(100, int(evaluation_data.get('vocabulary_score', 50))))
                evaluation_data['fluency_score'] = max(0, min(100, int(evaluation_data.get('fluency_score', 50))))
                evaluation_data['is_correct'] = bool(evaluation_data.get('is_correct', False))
                evaluation_data['feedback'] = str(evaluation_data.get('feedback', 'پاسخ شما ثبت شد اما نیاز به ارزیابی دقیق‌تری دارد.'))
                evaluation_data['strengths'] = list(evaluation_data.get('strengths', ['تلاش خوبی داشتید']))
                evaluation_data['improvements'] = list(evaluation_data.get('improvements', ['به تمرین بیشتری نیاز دارید']))
                evaluation_data['overall_assessment'] = str(evaluation_data.get('overall_assessment', 'پاسخ شما ارزیابی شد.'))

                return evaluation_data

            except json.JSONDecodeError as e:
                print(f"JSON parse error in AI evaluation: {result_text}")
                print(f"JSON decode error: {e}")
                # Fallback: create evaluation data from text response
                return self._parse_text_evaluation_result(result_text, user_transcript, target_text)

        except Exception as e:
            print(f"Error in AI evaluation: {e}")
            # Fallback: return basic evaluation
            return {
                'score': 50,
                'pronunciation_score': 50,
                'grammar_score': 50,
                'vocabulary_score': 50,
                'fluency_score': 50,
                'is_correct': len(user_transcript.strip()) > 3,
                'feedback': 'پاسخ شما ثبت شد اما سیستم ارزیابی در حال حاضر در دسترس نیست.',
                'strengths': ['تلاش شما قابل تحسین است'],
                'improvements': ['سیستم ارزیابی به زودی بهبود خواهد یافت'],
                'overall_assessment': 'پاسخ شما ثبت شد.'
            }

    def _parse_text_evaluation_result(self, text, user_transcript, target_text):
        """Parse text response if JSON parsing fails"""
        try:
            # Use AI to analyze the text response and extract scores
            client = configure_openai()

            parse_prompt = f"""
            Analyze this evaluation text and extract structured data:

            Text: {text}

            Return a JSON object with:
            {{
                "score": (extracted or estimated score 0-100),
                "pronunciation_score": (estimated pronunciation score),
                "grammar_score": (estimated grammar score),
                "vocabulary_score": (estimated vocabulary score),
                "fluency_score": (estimated fluency score),
                "is_correct": (true/false based on text),
                "feedback": "Extract main feedback in Persian",
                "strengths": ["extract 1-2 strengths"],
                "improvements": ["extract 1-2 improvements"],
                "overall_assessment": "Brief assessment in Persian"
            }}
            """

            parse_response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Extract structured evaluation data from text."},
                    {"role": "user", "content": parse_prompt}
                ],
                max_tokens=400,
                temperature=0.3
            )

            parsed_text = parse_response.choices[0].message.content.strip()

            try:
                import json
                return json.loads(parsed_text)
            except json.JSONDecodeError:
                # Final fallback
                return self._create_fallback_evaluation(user_transcript)

        except Exception as e:
            print(f"Error parsing text evaluation: {e}")
            return self._create_fallback_evaluation(user_transcript)

    def _create_fallback_evaluation(self, user_transcript):
        """Create fallback evaluation when AI fails"""
        transcript_length = len(user_transcript.strip())

        # Simple heuristic-based evaluation
        if transcript_length < 5:
            base_score = 30
        elif transcript_length < 15:
            base_score = 50
        elif transcript_length < 30:
            base_score = 70
        else:
            base_score = 85

        return {
            'score': base_score,
            'pronunciation_score': min(100, base_score + 10),
            'grammar_score': min(100, base_score + 5),
            'vocabulary_score': min(100, base_score + 8),
            'fluency_score': min(100, base_score + 3),
            'is_correct': transcript_length > 5,
            'feedback': 'پاسخ شما ثبت شد. برای ارزیابی دقیق‌تر، لطفاً با صدای واضح‌تر صحبت کنید.',
            'strengths': ['تلاش شما برای پاسخگویی'],
            'improvements': ['وضوح تلفظ را بهبود بخشید', 'از جملات کامل‌تر استفاده کنید'],
            'overall_assessment': 'پاسخ شما ثبت و ارزیابی اولیه شد.'
        }


class ClearAssessmentView(LoginRequiredMixin, View):
    """Clear/reset existing assessment for the user"""

    def post(self, request):
        """Clear existing assessment"""
        try:
            # Check if user has an existing assessment
            try:
                assessment = LevelAssessment.objects.get(user=request.user)
                assessment.delete()
                return JsonResponse({
                    'success': True,
                    'message': 'Assessment cleared successfully'
                })

            except LevelAssessment.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'No assessment found to clear'
                })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class CompleteAssessmentView(LoginRequiredMixin, View):
    """Complete the level determination assessment"""

    def post(self, request, assessment_id):
        """Complete assessment and determine final level"""
        try:
            assessment = get_object_or_404(
                LevelAssessment,
                id=assessment_id,
                user=request.user
            )

            if assessment.status != 'in_progress':
                return JsonResponse({
                    'success': False,
                    'error': 'Assessment not in progress'
                }, status=400)

            # Calculate final scores
            final_scores = self._calculate_final_scores(assessment)

            # Determine level
            final_level = self._determine_level(final_scores)

            # Create or update UserLevel record (handle existing records)
            user_level, created = UserLevel.objects.get_or_create(
                user=request.user,
                defaults={
                    'level': final_level,
                    'confidence_score': min(95, final_scores['overall_score'] + 10),
                    'grammar_score': final_scores['grammar_score'],
                    'vocabulary_score': final_scores['vocabulary_score'],
                    'listening_score': final_scores['listening_score'],
                    'reading_score': final_scores['reading_score'],
                    'recommended_course_types': self._get_course_recommendations(final_level),
                    'strengths': self._get_strengths(final_scores),
                    'areas_for_improvement': self._get_improvement_areas(final_scores)
                }
            )

            # If UserLevel already exists, update it with new assessment results
            if not created:
                user_level.level = final_level
                user_level.confidence_score = min(95, final_scores['overall_score'] + 10)
                user_level.grammar_score = final_scores['grammar_score']
                user_level.vocabulary_score = final_scores['vocabulary_score']
                user_level.listening_score = final_scores['listening_score']
                user_level.reading_score = final_scores['reading_score']
                user_level.recommended_course_types = self._get_course_recommendations(final_level)
                user_level.strengths = self._get_strengths(final_scores)
                user_level.areas_for_improvement = self._get_improvement_areas(final_scores)
                user_level.save()

            # Complete the assessment
            assessment.complete_assessment()
            assessment.overall_score = final_scores['overall_score']
            assessment.grammar_score = final_scores['grammar_score']
            assessment.vocabulary_score = final_scores['vocabulary_score']
            assessment.listening_score = final_scores['listening_score']
            assessment.reading_score = final_scores['reading_score']
            assessment.final_level = final_level
            assessment.save()

            return JsonResponse({
                'success': True,
                'final_level': final_level,
                'scores': final_scores,
                'user_level': {
                    'level': user_level.level,
                    'description': user_level.get_level_description(),
                    'recommended_courses': user_level.get_recommended_courses(),
                    'strengths': user_level.strengths,
                    'areas_for_improvement': user_level.areas_for_improvement
                },
                'message': f'Assessment completed! Your level is {final_level}.'
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

    def _calculate_final_scores(self, assessment):
        """Calculate final scores from responses using AI evaluation"""
        responses = assessment.responses.all()

        if not responses:
            return {
                'overall_score': 0,
                'grammar_score': 0,
                'vocabulary_score': 0,
                'listening_score': 0,
                'reading_score': 0
            }

        try:
            # Use AI to evaluate all responses comprehensively
            return self._evaluate_all_responses_with_ai(assessment, responses)
        except Exception as e:
            print(f"Error in AI final evaluation: {e}")
            # Fallback to simple scoring if AI evaluation fails
            return self._calculate_simple_scores(responses)

    def _evaluate_all_responses_with_ai(self, assessment, responses):
        """Use AI to evaluate all responses for comprehensive assessment"""
        try:
            client = configure_openai()

            # Prepare responses data for AI evaluation
            responses_text = []
            for i, response in enumerate(responses, 1):
                responses_text.append(f"""
Question {i}:
Expected: {response.question.question_text}
User Answer: {response.user_answer}
Time taken: {response.time_taken_seconds}s
""")

            all_responses = "\n".join(responses_text)

            # Create comprehensive evaluation prompt
            prompt = f"""
You are an expert English language assessment evaluator. Evaluate this student's complete assessment performance.

Assessment Overview:
- Total Questions: {len(responses)}
- User's Age Group: {getattr(assessment.user, 'age_group', 'unknown')}

All Responses:
{all_responses}

Please provide a comprehensive evaluation in the following JSON format:
{{
    "overall_score": (numerical score 0-100 based on all responses),
    "grammar_score": (0-100 based on grammar across all responses),
    "vocabulary_score": (0-100 based on vocabulary usage across all responses),
    "listening_score": (0-100 based on comprehension and response quality),
    "reading_score": (0-100 based on understanding of questions),
    "detailed_feedback": "Comprehensive feedback in Persian covering all aspects",
    "overall_strengths": ["main strengths identified across all responses"],
    "overall_improvements": ["main areas for improvement across all responses"],
    "level_assessment": "Assessment of overall English level in Persian",
    "confidence_level": "high/medium/low based on response consistency"
}}

Evaluation Criteria:
- Grammar (25%): Sentence structure, verb forms, articles across all responses
- Vocabulary (25%): Word choice, appropriateness, range across all responses
- Comprehension (20%): Understanding of questions and task requirements
- Fluency (15%): Natural flow, coherence, response length appropriateness
- Pronunciation (15%): Based on transcript quality and clarity

Provide detailed, constructive feedback in Persian that helps the student understand their overall performance.
"""

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert English language assessment evaluator. Provide comprehensive, constructive feedback in Persian."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )

            result_text = response.choices[0].message.content.strip()

            # Clean and parse JSON response
            result_text = result_text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            result_text = result_text.strip()

            try:
                import json
                evaluation_data = json.loads(result_text)

                # Ensure all required fields are present and valid
                scores = {
                    'overall_score': max(0, min(100, int(evaluation_data.get('overall_score', 50)))),
                    'grammar_score': max(0, min(100, int(evaluation_data.get('grammar_score', 50)))),
                    'vocabulary_score': max(0, min(100, int(evaluation_data.get('vocabulary_score', 50)))),
                    'listening_score': max(0, min(100, int(evaluation_data.get('listening_score', 50)))),
                    'reading_score': max(0, min(100, int(evaluation_data.get('reading_score', 50))))
                }

                # Store additional evaluation data for later use
                assessment.ai_evaluation_data = {
                    'detailed_feedback': str(evaluation_data.get('detailed_feedback', '')),
                    'overall_strengths': list(evaluation_data.get('overall_strengths', [])),
                    'overall_improvements': list(evaluation_data.get('overall_improvements', [])),
                    'level_assessment': str(evaluation_data.get('level_assessment', '')),
                    'confidence_level': str(evaluation_data.get('confidence_level', 'medium'))
                }

                return scores

            except json.JSONDecodeError as e:
                print(f"JSON parse error in final AI evaluation: {result_text}")
                print(f"JSON decode error: {e}")
                # Fallback to simple scoring
                return self._calculate_simple_scores(responses)

        except Exception as e:
            print(f"Error in AI final evaluation: {e}")
            # Fallback to simple scoring
            return self._calculate_simple_scores(responses)

    def _calculate_simple_scores(self, responses):
        """Fallback simple scoring method"""
        total_points = sum(r.points_earned for r in responses)
        max_points = len(responses)  # Assuming 1 point per question

        overall_score = min(100, (total_points / max_points * 100)) if max_points > 0 else 0

        # Distribute scores across categories (simplified)
        return {
            'overall_score': overall_score,
            'grammar_score': min(100, overall_score + 5),
            'vocabulary_score': min(100, overall_score + 2),
            'listening_score': min(100, overall_score - 3),
            'reading_score': min(100, overall_score + 1)
        }

    def _determine_level(self, scores):
        """Determine final level based on scores"""
        overall = scores['overall_score']

        if overall >= 80:
            return 'advanced'
        elif overall >= 60:
            return 'intermediate'
        else:
            return 'beginner'

    def _get_course_recommendations(self, level):
        """Get course recommendations based on level"""
        recommendations = {
            'beginner': ['Basic Grammar', 'Essential Vocabulary', 'Simple Conversations'],
            'intermediate': ['Advanced Grammar', 'Business English', 'Academic Writing'],
            'advanced': ['Professional Communication', 'Advanced Writing', 'Public Speaking']
        }
        return recommendations.get(level, [])

    def _get_strengths(self, scores):
        """Identify user strengths based on scores"""
        strengths = []
        if scores['grammar_score'] >= 70:
            strengths.append('Good grammar foundation')
        if scores['vocabulary_score'] >= 70:
            strengths.append('Strong vocabulary')
        if scores['listening_score'] >= 70:
            strengths.append('Good listening comprehension')
        if scores['reading_score'] >= 70:
            strengths.append('Good reading comprehension')

        return strengths if strengths else ['Keep practicing to identify strengths']

    def _get_improvement_areas(self, scores):
        """Identify areas for improvement"""
        areas = []
        if scores['grammar_score'] < 60:
            areas.append('Grammar fundamentals')
        if scores['vocabulary_score'] < 60:
            areas.append('Vocabulary building')
        if scores['listening_score'] < 60:
            areas.append('Listening practice')
        if scores['reading_score'] < 60:
            areas.append('Reading comprehension')

        return areas if areas else ['Great job! All areas are strong.']


class GetUserLevelView(LoginRequiredMixin, View):
    """Get user's current English level"""

    def get(self, request):
        """Get user's English level information"""
        try:
            user_level = UserLevel.objects.get(user=request.user)

            return JsonResponse({
                'success': True,
                'level': user_level.level,
                'description': user_level.get_level_description(),
                'confidence_score': user_level.confidence_score,
                'scores': {
                    'grammar': user_level.grammar_score,
                    'vocabulary': user_level.vocabulary_score,
                    'listening': user_level.listening_score,
                    'reading': user_level.reading_score
                },
                'recommended_courses': user_level.get_recommended_courses(),
                'strengths': user_level.strengths,
                'areas_for_improvement': user_level.areas_for_improvement,
                'assessment_completed_at': user_level.assessment_completed_at.isoformat()
            })

        except UserLevel.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Level assessment not completed',
                'needs_assessment': True
            }, status=404)


class AssessmentProgressView(LoginRequiredMixin, View):
    """Get assessment progress for user"""

    def get(self, request, assessment_id):
        """Get current progress of assessment"""
        try:
            assessment = get_object_or_404(
                LevelAssessment,
                id=assessment_id,
                user=request.user
            )

            return JsonResponse({
                'success': True,
                'status': assessment.status,
                'current_question_index': assessment.current_question_index,
                'progress_percentage': assessment.get_progress_percentage(),
                'answered_questions': assessment.answered_questions,
                'correct_answers': assessment.correct_answers,
                'total_questions': assessment.total_questions,
                'started_at': assessment.started_at.isoformat() if assessment.started_at else None,
                'is_expired': assessment.is_expired()
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


# 4 different voices with British/American accents and gender variations
_ALLOWED_VOICES = {
    "alloy",      # British woman accent
    "onyx",       # British man accent
    "brook",      # American woman accent
    "dan"         # American man accent
}

class TTSView(LoginRequiredMixin, View):
    """Text-to-Speech for questions"""

    def post(self, request):
        """
        Generate speech using AvalAI TTS API
        """
        try:
            data = json.loads(request.body.decode("utf-8"))
        except Exception:
            return HttpResponseBadRequest("invalid json")

        text = (data.get("text") or "").strip()
        voice = data.get("voice", "alloy")

        if not text:
            return HttpResponseBadRequest("text is required")

        # Map numeric voice codes to proper AvalAI voice names
        voice_mapping = {
            24: "alloy",    # British woman accent
            31: "onyx",     # British man accent
            35: "brook",    # American woman accent
            38: "dan"       # American man accent
        }

        if isinstance(voice, int):
            voice = voice_mapping.get(voice, "alloy")  # Default to alloy if unknown code
        elif voice not in _ALLOWED_VOICES:
            voice = "alloy"  # Default to alloy if voice not in allowed list

        try:
            # Configure AvalAI client
            client = configure_openai()

            # Generate speech using AvalAI TTS
            response = client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice=voice,
                input=text
            )

            # Return audio data
            resp = HttpResponse(response.content, content_type="audio/wav")
            resp["Content-Disposition"] = f'inline; filename="tts_{voice}.wav"'
            return resp

        except Exception as e:
            tb = traceback.format_exc()
            print(f"[AvalAI TTS] error: {e}")
            print(tb)
            return JsonResponse({"ok": False, "error": f"TTS failed: {str(e)}"}, status=503)

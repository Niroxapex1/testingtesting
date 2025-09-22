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
import json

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
        """Display vocabulary practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary')

        # Get vocabulary data from part content
        vocabulary_data = part.content.get('vocabulary', [])

        # Get user's progress
        progress = ProgressTracker.objects.filter(
            user=request.user,
            part=part
        ).first()

        return JsonResponse({
            'part_id': part.id,
            'title': part.title,
            'vocabulary': vocabulary_data,
            'user_progress': {
                'completed': progress.completed if progress else False,
                'score': progress.score if progress else 0
            },
            'instructions': {
                'title': 'تمرین واژگان',
                'steps': [
                    'هر کلمه را با دقت بخوانید',
                    'روی تلفظ تمرکز کنید',
                    'حداکثر 3 بار تلاش کنید',
                    'در صورت نیاز، صبر کنید و دوباره امتحان کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate pronunciation attempt"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Vocabulary')

            if 'audio' not in request.FILES:
                return JsonResponse({'error': 'فایل صوتی لازم است'}, status=400)

            target_word = request.POST.get('target_word', '').strip()
            if not target_word:
                return JsonResponse({'error': 'کلمه هدف مشخص نشده'}, status=400)

            # Use VocabularyEvaluator
            evaluator = VocabularyEvaluator(part, request.user)
            result = evaluator.evaluate(request.FILES['audio'], target_word)

            # Update progress
            progress, created = ProgressTracker.objects.get_or_create(
                user=request.user,
                part=part,
                defaults={'score': 0}
            )
            progress.update_progress(result.get('part_score', 0))

            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class GrammarPracticeView(LoginRequiredMixin, View):
    """Grammar practice with interactive learning"""

    def get(self, request, part_id):
        """Display grammar practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

        # Get trainings (grammar concepts)
        trainings = part.trainings.all().order_by('order')

        # Get questions for quiz
        questions = part.questions.all()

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
                'title': 'تمرین گرامر',
                'steps': [
                    'مفاهیم گرامری را به دقت بخوانید',
                    'از پخش صدا برای یادگیری بهتر استفاده کنید',
                    'با فلش‌ها بین مفاهیم حرکت کنید',
                    'پس از یادگیری، آزمون را شروع کنید'
                ]
            }
        })

    @method_decorator(csrf_exempt)
    def post(self, request, part_id):
        """Evaluate grammar quiz"""
        try:
            part = get_object_or_404(PartsModel, id=part_id, type_part='Grammar')

            data = json.loads(request.body)
            answers = data.get('answers', {})

            if not answers:
                return JsonResponse({'error': 'پاسخ‌ها لازم است'}, status=400)

            # Use GrammarEvaluator
            evaluator = GrammarEvaluator(part, request.user)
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


class ListeningPracticeView(LoginRequiredMixin, View):
    """Listening practice with audio playback"""

    def get(self, request, part_id):
        """Display listening practice interface"""
        part = get_object_or_404(PartsModel, id=part_id, type_part='Listening')

        # Get questions for this part
        questions = part.questions.all()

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
        questions = part.questions.all()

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
        questions = part.questions.all()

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

        # Get user's level from assessment if available
        user_level = getattr(request.user, 'level', None)

        # Filter courses based on user level if available
        if user_level:
            courses = courses.filter(level=user_level)

        # Handle search and filters
        search_query = request.GET.get('search', '')
        age_group = request.GET.get('age_group', '')
        level_filter = request.GET.get('level', '')
        show_all = request.GET.get('show_all', '0') == '1'

        if search_query:
            courses = courses.filter(title__icontains=search_query)

        if age_group:
            courses = courses.filter(age_group=age_group)

        if level_filter:
            courses = courses.filter(level=level_filter)

        # If user hasn't taken level test and not showing all, show limited courses
        if not show_all and not user_level:
            courses = courses[:6]  # Show only first 6 courses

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

        context = {
            'courses': courses,
            'enrolled_course_ids': list(enrolled_course_ids),
            'search_query': search_query,
            'selected_age_group': age_group,
            'selected_level': level_filter,
            'age_groups': age_groups,
            'levels': levels,
            'has_taken_level_test': bool(user_level),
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

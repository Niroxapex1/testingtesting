from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from django.views import View
from django.views.generic import CreateView, DetailView
from apps.ai.models import AiContentProcessor
from apps.course.models import PartsModel, QuestionsModel
from apps.assessment.models import (
    UserAttempt, PronunciationAssessment, WritingAssessment, AssessmentModel
)
from django.views.decorators.csrf import csrf_exempt
from django.core.exceptions import ValidationError
import json

@method_decorator([login_required, csrf_exempt], name='dispatch')
class PronunciationEvaluationView(View):
    """Evaluate user's pronunciation for a vocabulary item"""
    def post(self, request, question_id, *args, **kwargs):
        if 'audio' not in request.FILES:
            return JsonResponse({'error': 'No audio file provided'}, status=400)
        
        try:
            question = get_object_or_404(QuestionsModel, id=question_id)
            
            # Use AI to evaluate pronunciation
            from config.aiapi import evaluate_pronunciation
            result = evaluate_pronunciation(request.FILES['audio'], question.answer)
            
            # Create assessment record
            assessment = PronunciationAssessment.objects.create(
                user=request.user,
                part=question.part,
                word=question.answer,
                pronunciation_score=result.get('overall_score', 0),
                accent_feedback=json.dumps(result),
                recorded_audio=request.FILES['audio']
            )
            
            return JsonResponse(result)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


# ==================== API ENDPOINTS FOR ALL PART TYPES ====================

@method_decorator(login_required, name='dispatch')
class GetTrainingsView(View):
    """Get trainings for a specific part"""

    def get(self, request, part_id):
        """Get all trainings for a part"""
        try:
            part = get_object_or_404(PartsModel, id=part_id)

            # Check if user has access to this part
            if not self._user_has_access(request.user, part):
                return JsonResponse({'error': 'Unauthorized'}, status=403)

            trainings = part.trainings.all().order_by('order')

            trainings_data = []
            for training in trainings:
                training_data = {
                    'id': training.id,
                    'title': training.title,
                    'content': training.content,
                    'kind': training.kind,
                    'order': training.order,
                    'ai_generated': training.ai_generated,
                    'extra': training.extra
                }
                trainings_data.append(training_data)

            return JsonResponse({
                'success': True,
                'trainings': trainings_data,
                'part_meta': {
                    'id': part.id,
                    'type': part.type_part,
                    'title': part.title
                }
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _user_has_access(self, user, part):
        """Check if user has access to the part"""
        # Check if user is enrolled in the course
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=user,
                course=part.lesson.course,
                status='active'
            )
            return True
        except CourseEnrollment.DoesNotExist:
            return False


@method_decorator(login_required, name='dispatch')
class GetQuestionsView(View):
    """Get questions for a specific part"""

    def get(self, request, part_id):
        """Get all questions for a part"""
        try:
            part = get_object_or_404(PartsModel, id=part_id)

            # Check if user has access to this part
            if not self._user_has_access(request.user, part):
                return JsonResponse({'error': 'Unauthorized'}, status=403)

            questions = QuestionsModel.objects.filter(part=part).order_by('order')

            questions_data = []
            for question in questions:
                question_data = {
                    'id': question.id,
                    'question_type': question.question_type,
                    'text': question.question_text,
                    'options': question.options,
                    'media': question.media.url if question.media else None,
                    'difficulty': question.difficulty,
                    'ai_generated': question.ai_generated,
                    'order': question.order
                }
                questions_data.append(question_data)

            return JsonResponse({
                'success': True,
                'questions': questions_data,
                'part_meta': {
                    'id': part.id,
                    'type': part.type_part,
                    'title': part.title
                }
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _user_has_access(self, user, part):
        """Check if user has access to the part"""
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=user,
                course=part.lesson.course,
                status='active'
            )
            return True
        except CourseEnrollment.DoesNotExist:
            return False


@method_decorator(login_required, name='dispatch')
class SubmitAnswersView(View):
    """Submit answers for questions and get evaluation"""

    def post(self, request, part_id):
        """Submit answers and get evaluation"""
        try:
            part = get_object_or_404(PartsModel, id=part_id)

            # Check if user has access to this part
            if not self._user_has_access(request.user, part):
                return JsonResponse({'error': 'Unauthorized'}, status=403)

            data = json.loads(request.body)
            answers = data.get('answers', [])

            if not answers:
                return JsonResponse({'error': 'No answers provided'}, status=400)

            results = []
            total_score = 0
            correct_count = 0

            for answer_data in answers:
                question_id = answer_data.get('question_id')
                user_answer = answer_data.get('answer')

                question = get_object_or_404(QuestionsModel, id=question_id, part=part)

                # Evaluate answer based on question type
                is_correct, explanation = self._evaluate_answer(question, user_answer)

                if is_correct:
                    correct_count += 1
                    total_score += 100  # Each question worth 100 points

                # Create assessment record
                AssessmentModel.objects.create(
                    user=request.user,
                    part=part,
                    question=question,
                    score=100 if is_correct else 0,
                    feedback=explanation
                )

                results.append({
                    'question_id': question_id,
                    'correct': is_correct,
                    'explanation': explanation
                })

            final_score = (correct_count / len(answers)) * 100 if answers else 0

            return JsonResponse({
                'success': True,
                'results': results,
                'score': final_score,
                'correct_answers': correct_count,
                'total_questions': len(answers),
                'hints': self._generate_hints(part, final_score, results)
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _evaluate_answer(self, question, user_answer):
        """Evaluate answer based on question type"""
        if question.question_type == 'multiple_choice':
            return user_answer.strip().lower() == question.answer.strip().lower(), question.explanation
        elif question.question_type == 'true_false':
            return user_answer.strip().lower() in ['true', 'false'] and user_answer.strip().lower() == question.answer.strip().lower(), question.explanation
        elif question.question_type == 'fill_blank':
            # Allow partial credit for fill-in-the-blank
            return question.answer.strip().lower() in user_answer.strip().lower() or user_answer.strip().lower() in question.answer.strip().lower(), question.explanation
        else:
            # For open-ended questions, basic similarity check
            return self._similarity_check(user_answer, question.answer) > 0.7, question.explanation

    def _similarity_check(self, text1, text2):
        """Simple similarity check for open-ended questions"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union) if union else 0

    def _generate_hints(self, part, score, results):
        """Generate improvement hints"""
        hints = []

        if score < 50:
            hints.append("سوالات را با دقت بیشتری بخوانید")
            hints.append("از راهنمایی‌های موجود استفاده کنید")
        elif score < 70:
            hints.append("به جزئیات سوالات توجه کنید")
            hints.append("پاسخ‌های خود را بازبینی کنید")
        else:
            hints.append("عملکرد خوبی داشتید!")

        return hints

    def _user_has_access(self, user, part):
        """Check if user has access to the part"""
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=user,
                course=part.lesson.course,
                status='active'
            )
            return True
        except CourseEnrollment.DoesNotExist:
            return False


@method_decorator(login_required, name='dispatch')
class GetProgressView(View):
    """Get user progress for parts, lessons, and courses"""

    def get(self, request):
        """Get comprehensive progress data"""
        try:
            from apps.assessment.models import ProgressTracker
            from apps.course.models import CourseEnrollment

            # Get user's enrolled courses
            enrollments = CourseEnrollment.objects.filter(
                student=request.user,
                status='active'
            ).select_related('course')

            progress_data = {
                'courses': [],
                'lessons': [],
                'parts': [],
                'overall_score': 0
            }

            total_score = 0
            total_parts = 0

            for enrollment in enrollments:
                course = enrollment.course

                # Get lessons for this course
                lessons = course.lessons.all()
                course_total_parts = 0
                course_completed_parts = 0
                course_score = 0

                for lesson in lessons:
                    # Get parts for this lesson
                    parts = lesson.parts.all()
                    lesson_total_parts = 0
                    lesson_completed_parts = 0
                    lesson_score = 0

                    for part in parts:
                        lesson_total_parts += 1
                        course_total_parts += 1

                        # Get user's progress for this part
                        progress = ProgressTracker.objects.filter(
                            user=request.user,
                            part=part
                        ).first()

                        if progress and progress.completed:
                            lesson_completed_parts += 1
                            course_completed_parts += 1
                            lesson_score += progress.score
                            course_score += progress.score

                        progress_data['parts'].append({
                            'part_id': part.id,
                            'part_title': part.title,
                            'lesson_id': lesson.id,
                            'lesson_title': lesson.title,
                            'course_id': course.id,
                            'course_title': course.title,
                            'score': progress.score if progress else 0,
                            'completed': progress.completed if progress else False,
                            'last_activity': progress.last_activity.isoformat() if progress else None
                        })

                    # Lesson progress
                    lesson_completion_rate = (lesson_completed_parts / lesson_total_parts * 100) if lesson_total_parts > 0 else 0
                    lesson_avg_score = (lesson_score / lesson_total_parts) if lesson_total_parts > 0 else 0

                    progress_data['lessons'].append({
                        'lesson_id': lesson.id,
                        'lesson_title': lesson.title,
                        'course_id': course.id,
                        'course_title': course.title,
                        'completion_rate': lesson_completion_rate,
                        'average_score': lesson_avg_score,
                        'total_parts': lesson_total_parts,
                        'completed_parts': lesson_completed_parts
                    })

                # Course progress
                course_completion_rate = (course_completed_parts / course_total_parts * 100) if course_total_parts > 0 else 0
                course_avg_score = (course_score / course_total_parts) if course_total_parts > 0 else 0

                progress_data['courses'].append({
                    'course_id': course.id,
                    'course_title': course.title,
                    'completion_rate': course_completion_rate,
                    'average_score': course_avg_score,
                    'total_parts': course_total_parts,
                    'completed_parts': course_completed_parts,
                    'enrolled_at': enrollment.enrolled_at.isoformat()
                })

                total_score += course_score
                total_parts += course_total_parts

            # Overall statistics
            progress_data['overall_score'] = (total_score / total_parts) if total_parts > 0 else 0
            progress_data['total_parts'] = total_parts
            progress_data['completed_parts'] = sum(c['completed_parts'] for c in progress_data['courses'])

            return JsonResponse({
                'success': True,
                'progress': progress_data
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


@method_decorator(login_required, name='dispatch')
class GetPartHistoryView(View):
    """Get historical attempts and scores for a specific part"""

    def get(self, request, part_id):
        """Get attempt history for a part"""
        try:
            part = get_object_or_404(PartsModel, id=part_id)

            # Check if user has access to this part
            if not self._user_has_access(request.user, part):
                return JsonResponse({'error': 'Unauthorized'}, status=403)

            # Get assessment history
            assessments = AssessmentModel.objects.filter(
                user=request.user,
                part=part
            ).order_by('-created_at')

            # Get pronunciation attempts if it's a vocabulary part
            pronunciation_attempts = []
            if part.type_part == 'Vocabulary':
                pronunciation_attempts = PronunciationAssessment.objects.filter(
                    user=request.user,
                    part=part
                ).order_by('-created_at').values(
                    'id', 'word', 'pronunciation_score', 'accent_feedback', 'created_at'
                )

            history_data = {
                'assessments': list(assessments.values(
                    'id', 'score', 'feedback', 'improvement_suggestions', 'created_at'
                )),
                'pronunciation_attempts': list(pronunciation_attempts),
                'part_info': {
                    'id': part.id,
                    'title': part.title,
                    'type': part.type_part
                }
            }

            return JsonResponse({
                'success': True,
                'history': history_data
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    def _user_has_access(self, user, part):
        """Check if user has access to the part"""
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=user,
                course=part.lesson.course,
                status='active'
            )
            return True
        except CourseEnrollment.DoesNotExist:
            return False

@method_decorator([login_required, csrf_exempt], name='dispatch')
class WritingEvaluationView(View):
    """Evaluate user's writing submission"""
    def post(self, request, part_id, *args, **kwargs):
        try:
            data = json.loads(request.body)
            submitted_text = data.get('text')
            if not submitted_text:
                return JsonResponse({'error': 'No text provided'}, status=400)
            
            part = get_object_or_404(PartsModel, id=part_id)
            
            # TODO: Implement writing evaluation using AI
            result = {
                'grammar_score': 85,
                'vocabulary_score': 90,
                'structure_score': 80,
                'overall_score': 85,
                'feedback': 'Good writing. Consider using more varied vocabulary.',
                'improvements': {
                    'grammar': ['Subject-verb agreement in paragraph 2'],
                    'vocabulary': ['Consider synonyms for "good"'],
                    'structure': ['Add a clear conclusion']
                }
            }
            
            # Create assessment record
            assessment = WritingAssessment.objects.create(
                user=request.user,
                part=part,
                submitted_text=submitted_text,
                grammar_score=result['grammar_score'],
                vocabulary_score=result['vocabulary_score'],
                structure_score=result['structure_score'],
                overall_score=result['overall_score'],
                feedback=json.dumps(result)
            )
            
            return JsonResponse(result)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

@method_decorator([login_required, csrf_exempt], name='dispatch')
class ConversationResponseView(View):
    """Handle AI response in conversation practice"""
    def post(self, request, part_id, *args, **kwargs):
        try:
            data = json.loads(request.body)
            user_message = data.get('message')
            if not user_message:
                return JsonResponse({'error': 'No message provided'}, status=400)
            
            part = get_object_or_404(PartsModel, id=part_id)
            
            # TODO: Implement conversation AI response
            response = {
                'message': 'AI response based on conversation context',
                'corrections': [],
                'suggestions': []
            }
            
            return JsonResponse(response)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

@method_decorator(login_required, name='dispatch')
class AttemptAvailabilityView(View):
    """Check if user can attempt a part again"""
    def get(self, request, part_id, *args, **kwargs):
        try:
            part = get_object_or_404(PartsModel, id=part_id)
            attempt = UserAttempt.objects.get_or_create(
                user=request.user,
                part=part
            )[0]
            
            return JsonResponse({
                'can_attempt': attempt.can_attempt(),
                'next_attempt': attempt.next_attempt_available.isoformat() if attempt.next_attempt_available else None,
                'attempts_made': attempt.attempt_count
            })
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

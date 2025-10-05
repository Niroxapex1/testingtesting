from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django.db import models
from django.core.files.base import ContentFile
import json
import base64
from apps.assessment.models import (
    LevelAssessment, AssessmentQuestion, AssessmentResponse, UserLevel
)
from apps.account.models import CustomUser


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
                    return JsonResponse({
                        'success': False,
                        'error': 'Assessment already in progress. Please resume.'
                    }, status=400)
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
                'message': 'Assessment started successfully'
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
        """Get questions with progressive difficulty from database"""
        # Get questions from the database with progressive difficulty
        questions = AssessmentQuestion.objects.filter(is_active=True).order_by('difficulty', 'created_at')

        # Convert to the format expected by frontend
        formatted_questions = []
        for i, question in enumerate(questions[current_index:current_index+5], current_index+1):
            formatted_questions.append({
                'id': question.id,
                'text': question.question_text,
                'type': question.question_type,
                'options': question.get_options_list(),
                'difficulty': question.difficulty
            })

        return formatted_questions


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

            data = json.loads(request.body)
            question_id = data.get('question_id')
            user_answer = data.get('answer', '')
            time_taken = data.get('time_taken_seconds', 0)

            if not question_id or not user_answer:
                return JsonResponse({
                    'success': False,
                    'error': 'Question ID and answer are required'
                }, status=400)

            # Get the question (in production, from AssessmentQuestion model)
            question = self._get_question_by_id(question_id)
            if not question:
                return JsonResponse({
                    'success': False,
                    'error': 'Question not found'
                }, status=404)

            # Check answer
            is_correct = question['check_answer'](user_answer) if 'check_answer' in question else False

            # Create response record
            response = AssessmentResponse.objects.create(
                assessment=assessment,
                question_id=question_id,  # This would be AssessmentQuestion ID
                user_answer=user_answer,
                is_correct=is_correct,
                points_earned=1 if is_correct else 0,
                time_taken_seconds=time_taken
            )

            # Update assessment progress
            assessment.answered_questions += 1
            assessment.correct_answers += 1 if is_correct else 0
            assessment.current_question_index += 1
            assessment.save()

            return JsonResponse({
                'success': True,
                'is_correct': is_correct,
                'explanation': question.get('explanation', ''),
                'next_question_index': assessment.current_question_index,
                'progress_percentage': assessment.get_progress_percentage()
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

    def _get_question_by_id(self, question_id):
        """Get question by ID - helper method"""
        # Sample questions with check_answer methods
        questions = {
            1: {
                'text': 'What is your name?',
                'type': 'open_ended',
                'check_answer': lambda x: len(x.strip()) > 0,
                'explanation': 'Any name is acceptable for this question.'
            },
            2: {
                'text': 'Where are you from?',
                'type': 'open_ended',
                'check_answer': lambda x: len(x.strip()) > 0,
                'explanation': 'Any place name is acceptable.'
            },
            3: {
                'text': 'I _____ a student. (am/is/are)',
                'type': 'multiple_choice',
                'correct_answer': 'am',
                'check_answer': lambda x: x.strip().lower() == 'am',
                'explanation': 'The correct form is "am" for first person singular with "I".'
            },
            4: {
                'text': 'She _____ to school every day. (go/goes/going)',
                'type': 'multiple_choice',
                'correct_answer': 'goes',
                'check_answer': lambda x: x.strip().lower() == 'goes',
                'explanation': 'We add "es" to verbs ending in "o" for third person singular.'
            },
            5: {
                'text': 'If I _____ rich, I would travel the world. (was/were/be/am)',
                'type': 'multiple_choice',
                'correct_answer': 'were',
                'check_answer': lambda x: x.strip().lower() == 'were',
                'explanation': 'We use "were" for hypothetical situations in the past subjunctive.'
            }
        }
        return questions.get(int(question_id))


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

            # Create UserLevel record
            user_level = UserLevel.objects.create(
                user=request.user,
                level=final_level,
                confidence_score=min(95, final_scores['overall_score'] + 10),
                grammar_score=final_scores['grammar_score'],
                vocabulary_score=final_scores['vocabulary_score'],
                listening_score=final_scores['listening_score'],
                reading_score=final_scores['reading_score'],
                recommended_course_types=self._get_course_recommendations(final_level),
                strengths=self._get_strengths(final_scores),
                areas_for_improvement=self._get_improvement_areas(final_scores)
            )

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
        """Calculate final scores from responses"""
        responses = assessment.responses.all()

        if not responses:
            return {
                'overall_score': 0,
                'grammar_score': 0,
                'vocabulary_score': 0,
                'listening_score': 0,
                'reading_score': 0
            }

        # Simple scoring - in production, this would be more sophisticated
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


class TTSView(LoginRequiredMixin, View):
    """Text-to-Speech for questions"""

    def post(self, request):
        """Convert text to speech"""
        try:
            data = json.loads(request.body)
            text = data.get('text', '')

            if not text:
                return JsonResponse({
                    'success': False,
                    'error': 'No text provided'
                }, status=400)

            # In production, this would use a TTS service
            # For now, return a sample response
            return JsonResponse({
                'success': True,
                'audio_data': '/media/audio/sample-question.mp3',  # Sample audio file
                'message': 'TTS conversion completed'
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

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
    AssessmentModel, UserAttempt, ProgressTracker, PronunciationAssessment
)
from apps.course.models import QuestionsModel, PartsModel, LessonsModel, CoursesModel
from apps.account.models import CustomUser
from config.aiapi import evaluate_conversation_response


class LevelDeterminationView(LoginRequiredMixin, View):
    """Main level determination assessment view"""

    def get(self, request):
        """Render the level determination template"""
        return render(request, 'assessments/Determinelevel.html')


class GetQuestionsView(LoginRequiredMixin, View):
    """Get questions for level determination assessment"""

    def get(self, request):
        """Get questions for the assessment"""
        try:
            # Get questions from the database - for now, create sample questions
            # In production, these would come from a specific assessment part
            questions = []

            # Sample questions for level determination
            sample_questions = [
                {
                    'id': 1,
                    'text': 'خودتان را معرفی کنید و بگویید چرا می‌خواهید زبان انگلیسی یاد بگیرید.'
                },
                {
                    'id': 2,
                    'text': 'در مورد خانواده‌تان صحبت کنید. چند نفر هستید و چه کارهایی انجام می‌دهید؟'
                },
                {
                    'id': 3,
                    'text': 'در مورد علایق و سرگرمی‌هایتان بگویید. در اوقات فراغت چه کارهایی انجام می‌دهید؟'
                },
                {
                    'id': 4,
                    'text': 'در مورد شغل یا تحصیلاتتان صحبت کنید. چه کار می‌کنید یا چه می‌خوانید؟'
                },
                {
                    'id': 5,
                    'text': 'در مورد یک تجربه سفر یا تعطیلات اخیرتان بگویید.'
                }
            ]

            for i, q_data in enumerate(sample_questions, 1):
                question = QuestionsModel.objects.create(
                    part_id=1,  # This would be a specific assessment part
                    question_type='open_ended',
                    question_text=q_data['text'],
                    answer='Sample answer',  # Not used for level determination
                    explanation='This is a level determination question'
                )
                questions.append({
                    'id': question.id,
                    'text': question.question_text
                })

            return JsonResponse({
                'success': True,
                'questions': questions,
                'total_questions': len(questions),
                'remaining_attempts': 3  # Allow 3 attempts per day
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class CreateAssessmentView(LoginRequiredMixin, View):
    """Create a new assessment"""

    def post(self, request):
        """Create a new assessment record"""
        try:
            # Create assessment record
            assessment = AssessmentModel.objects.create(
                user=request.user,
                part_id=1,  # Level determination part
                score=0,  # Will be calculated later
                feedback='',
                improvement_suggestions=''
            )

            return JsonResponse({
                'success': True,
                'assessment_id': assessment.id
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class UploadAudioView(LoginRequiredMixin, View):
    """Upload audio files for assessment answers"""

    def post(self, request):
        """Handle audio file upload"""
        try:
            question_id = request.POST.get('question_id')
            assessment_id = request.POST.get('assessment_id')

            if 'audio' not in request.FILES:
                return JsonResponse({
                    'success': False,
                    'error': 'No audio file provided'
                }, status=400)

            audio_file = request.FILES['audio']

            # Save the audio file
            # In production, you'd save this to a proper file storage
            # For now, we'll just acknowledge the upload

            return JsonResponse({
                'success': True,
                'message': 'Audio uploaded successfully'
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class FinalizeAssessmentView(LoginRequiredMixin, View):
    """Finalize and evaluate the assessment"""

    def post(self, request, assessment_id):
        """Finalize the assessment and determine level"""
        try:
            assessment = get_object_or_404(
                AssessmentModel,
                id=assessment_id,
                user=request.user
            )

            # Simulate level determination based on assessment
            # In production, this would use AI evaluation of the audio files
            determined_level = self._determine_level()

            # Update assessment with final score and level
            assessment.score = 75  # Sample score
            assessment.feedback = f'Your determined level is: {determined_level}'
            assessment.improvement_suggestions = 'Continue practicing to improve your level.'
            assessment.save()

            return JsonResponse({
                'success': True,
                'determined_level': determined_level,
                'assessment_score': assessment.score,
                'feedback': assessment.feedback,
                'redirect_url': '/dashboard/'  # Redirect to dashboard after completion
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

    def _determine_level(self):
        """Determine user level based on assessment performance"""
        # Simple level determination logic
        # In production, this would be based on AI evaluation of audio responses
        import random
        levels = ['Beginner', 'Elementary', 'Pre-Intermediate', 'Intermediate', 'Upper-Intermediate', 'Advanced']
        return random.choice(levels)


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
                'audio_data': '/static/audio/sample-question.mp3',  # Sample audio file
                'message': 'TTS conversion completed'
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

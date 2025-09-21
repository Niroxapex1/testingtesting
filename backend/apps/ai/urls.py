from django.urls import path
from apps.ai import views

app_name = 'ai'

urlpatterns = [
    # ==================== ADMIN / AI PROCESSING ====================
    # PDF/Audio upload and processing endpoints (admin only)
    # path('admin/upload-material/', views.UploadMaterialView.as_view(), name='upload_material'),
    # path('admin/force-reextract/<int:part_id>/', views.ForceReextractView.as_view(), name='force_reextract'),

    # ==================== TRAININGS & QUESTIONS RETRIEVAL ====================
    # Get trainings and questions for parts
    path('parts/<int:part_id>/trainings/', views.GetTrainingsView.as_view(), name='get_trainings'),
    path('parts/<int:part_id>/questions/', views.GetQuestionsView.as_view(), name='get_questions'),

    # ==================== VOCABULARY / PRONUNCIATION ====================
    # Pronunciation evaluation and attempts
    path('parts/<int:part_id>/vocab/record/', views.PronunciationEvaluationView.as_view(), name='pronunciation_record'),
    path('parts/<int:part_id>/vocab/attempts/', views.GetPartHistoryView.as_view(), name='pronunciation_attempts'),

    # ==================== WRITING ====================
    # Writing evaluation
    path('parts/<int:part_id>/writing/submit/', views.WritingEvaluationView.as_view(), name='writing_submit'),

    # ==================== CONVERSATION ====================
    # Conversation practice
    path('parts/<int:part_id>/conversation/', views.ConversationResponseView.as_view(), name='conversation_response'),

    # ==================== QUESTIONS / ASSESSMENTS ====================
    # General question answering
    path('parts/<int:part_id>/questions/answer/', views.SubmitAnswersView.as_view(), name='submit_answers'),

    # ==================== PROGRESS & DASHBOARD ====================
    # Progress tracking
    path('users/me/progress/', views.GetProgressView.as_view(), name='user_progress'),
    path('users/me/part/<int:part_id>/history/', views.GetPartHistoryView.as_view(), name='part_history'),

    # ==================== ATTEMPT MANAGEMENT ====================
    # Check attempt availability
    path('check-attempt/<int:part_id>/', views.AttemptAvailabilityView.as_view(), name='check_attempt'),

    # ==================== LEGACY ENDPOINTS ====================
    # Keep existing endpoints for backward compatibility
    path('evaluate/pronunciation/<int:question_id>/', views.PronunciationEvaluationView.as_view(), name='evaluate_pronunciation'),
    path('evaluate/writing/<int:part_id>/', views.WritingEvaluationView.as_view(), name='evaluate_writing'),
]

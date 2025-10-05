from django.urls import path
from apps.assessment import views

app_name = 'assessments'

urlpatterns = [
    # Main level determination view
    path('determine-level/', views.LevelDeterminationView.as_view(), name='determine_level'),

    # Assessment management
    path('start/', views.StartAssessmentView.as_view(), name='start_assessment'),
    path('clear/', views.ClearAssessmentView.as_view(), name='clear_assessment'),
    path('<int:assessment_id>/questions/', views.GetAssessmentQuestionsView.as_view(), name='get_questions'),
    path('<int:assessment_id>/answer/', views.SubmitAssessmentAnswerView.as_view(), name='submit_answer'),
    path('<int:assessment_id>/complete/', views.CompleteAssessmentView.as_view(), name='complete_assessment'),
    path('<int:assessment_id>/progress/', views.AssessmentProgressView.as_view(), name='assessment_progress'),

    # User level information
    path('user-level/', views.GetUserLevelView.as_view(), name='get_user_level'),

    # TTS endpoint
    path('tts/', views.TTSView.as_view(), name='tts'),

    # Legacy endpoints (for backward compatibility)
    path('get-questions-legacy/', views.GetAssessmentQuestionsView.as_view(), name='get_questions_legacy'),
    path('create-assessment-legacy/', views.StartAssessmentView.as_view(), name='create_assessment_legacy'),
    path('finalize-assessment-legacy/<int:assessment_id>/', views.CompleteAssessmentView.as_view(), name='finalize_assessment_legacy'),
]

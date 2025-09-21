from django.urls import path
from apps.assessment import views

app_name = 'assessments'

urlpatterns = [
    # Main level determination view
    path('determine-level/', views.LevelDeterminationView.as_view(), name='determine_level'),

    # API endpoints for level determination
    path('get-questions/', views.GetQuestionsView.as_view(), name='get_questions'),
    path('create-assessment/', views.CreateAssessmentView.as_view(), name='create_assessment'),
    path('upload-audio/', views.UploadAudioView.as_view(), name='upload_audio'),
    path('finalize-assessment/<int:assessment_id>/', views.FinalizeAssessmentView.as_view(), name='finalize_assessment'),

    # TTS endpoint
    path('tts/', views.TTSView.as_view(), name='tts'),
]

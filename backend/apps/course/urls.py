from django.urls import path
from apps.course import views

app_name = 'course'

urlpatterns = [
    # PDF and existing functionality
    path('lesson/<int:lesson_id>/download-pdf/', views.LessonPDFDownloadView.as_view(), name='download_lesson_pdf'),
    path('part/<int:part_id>/pronunciation-evaluation/', views.PronunciationEvaluationView.as_view(), name='pronunciation_evaluation'),

    # ==================== PHASE 1: CORE LEARNING VIEWS ====================

    # Vocabulary Practice
    path('part/<int:part_id>/vocabulary/', views.VocabularyPracticeView.as_view(), name='vocabulary_practice'),
    path('part/<int:part_id>/vocabulary/progress/', views.VocabularyProgressView.as_view(), name='vocabulary_progress'),
    path('part/<int:part_id>/vocabulary/evaluate/', views.VocabularyPracticeView.as_view(), name='vocabulary_evaluate'),

    # Grammar Practice
    path('part/<int:part_id>/grammar/', views.GrammarPracticeView.as_view(), name='grammar_practice'),
    path('part/<int:part_id>/grammar/evaluate/', views.GrammarPracticeView.as_view(), name='grammar_evaluate'),
    path('part/<int:part_id>/grammar/progress/', views.GrammarPracticeView.as_view(), name='grammar_progress'),
    path('part/<int:part_id>/grammar/ask/', views.GrammarPracticeView.as_view(), name='grammar_ask'),
    path('part/<int:part_id>/grammar/tts/', views.GrammarPracticeView.as_view(), name='grammar_tts'),
    path('part/<int:part_id>/grammar/speech-to-text/', views.GrammarPracticeView.as_view(), name='grammar_speech_to_text'),
    path('part/<int:part_id>/grammar/evaluate-semantic/', views.GrammarPracticeView.as_view(), name='grammar_evaluate_semantic'),

    # Writing Practice
    path('part/<int:part_id>/writing/', views.WritingPracticeView.as_view(), name='writing_practice'),
    path('part/<int:part_id>/writing/evaluate/', views.WritingPracticeView.as_view(), name='writing_evaluate'),

    # Listening Practice
    path('part/<int:part_id>/listening/', views.ListeningPracticeView.as_view(), name='listening_practice'),
    path('part/<int:part_id>/listening/evaluate/', views.ListeningPracticeView.as_view(), name='listening_evaluate'),

    # Reading Practice
    path('part/<int:part_id>/reading/', views.ReadingPracticeView.as_view(), name='reading_practice'),
    path('part/<int:part_id>/reading/evaluate/', views.ReadingPracticeView.as_view(), name='reading_evaluate'),

    # ==================== PROGRESS AND DASHBOARD ====================

    # Student Progress
    path('progress/', views.StudentProgressView.as_view(), name='student_progress'),
    path('progress/course/<int:course_id>/', views.StudentProgressView.as_view(), name='course_progress'),

    # ==================== PHASE 2: ADVANCED LEARNING VIEWS ====================

    # Conversation Practice
    path('part/<int:part_id>/conversation/', views.ConversationPracticeView.as_view(), name='conversation_practice'),
    path('part/<int:part_id>/conversation/evaluate/', views.ConversationPracticeView.as_view(), name='conversation_evaluate'),

    # Question Assessment
    path('part/<int:part_id>/questions/', views.QuestionAssessmentView.as_view(), name='question_assessment'),
    path('part/<int:part_id>/questions/evaluate/', views.QuestionAssessmentView.as_view(), name='question_evaluate'),

    # Vocabulary Exercise
    path('part/<int:part_id>/vocabulary-exercise/', views.VocabularyExerciseView.as_view(), name='vocabulary_exercise'),
    path('part/<int:part_id>/vocabulary-exercise/evaluate/', views.VocabularyExerciseView.as_view(), name='vocabulary_exercise_evaluate'),

    # Word Pronunciation
    path('part/<int:part_id>/word-pronunciation/', views.WordPronunciationView.as_view(), name='word_pronunciation'),
    path('part/<int:part_id>/word-pronunciation/evaluate/', views.WordPronunciationView.as_view(), name='word_pronunciation_evaluate'),

    # ==================== DASHBOARD VIEWS WITH TEMPLATES ====================

    # Dashboard views moved to separate dashboard app
    # Use /dashboard/ instead of /course/dashboard/
    # Legacy JSON dashboard (kept for API compatibility)
    path('dashboard/json/', views.StudentProgressView.as_view(), name='json_dashboard'),

    # ==================== COURSE LISTING VIEWS ====================

    # Course listing and detail views
    path('', views.CourseListView.as_view(), name='course_list'),
    path('<int:course_id>/', views.CourseDetailView.as_view(), name='course-detail'),
    path('<int:course_id>/comment/', views.CreateCommentView.as_view(), name='create-comment'),
]

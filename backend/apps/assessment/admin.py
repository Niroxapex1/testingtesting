from django.contrib import admin
from apps.assessment.models import (
    LevelAssessment, AssessmentQuestion, AssessmentQuestionMedia, AssessmentResponse, UserLevel,
    # Legacy models
    AssessmentModel, UserAttempt, ProgressTracker, PronunciationAssessment, WritingAssessment
)


@admin.register(LevelAssessment)
class LevelAssessmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'status', 'final_level', 'overall_score', 'started_at', 'completed_at']
    list_filter = ['status', 'final_level', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['started_at', 'completed_at', 'time_taken', 'created_at', 'updated_at']

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.status == 'completed':
            return self.readonly_fields + ['user', 'status', 'final_level', 'overall_score']
        return self.readonly_fields


class AssessmentQuestionMediaInline(admin.TabularInline):
    model = AssessmentQuestionMedia
    extra = 1
    fields = ['media_type', 'file', 'title', 'description', 'display_order', 'is_active']
    readonly_fields = ['created_at', 'updated_at']

    def get_readonly_fields(self, request, obj=None):
        return self.readonly_fields


@admin.register(AssessmentQuestion)
class AssessmentQuestionAdmin(admin.ModelAdmin):
    list_display = ['question_text', 'question_type', 'skill_category', 'difficulty', 'is_active', 'media_count']
    list_filter = ['question_type', 'skill_category', 'target_level', 'difficulty', 'is_active']
    search_fields = ['question_text', 'correct_answer']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [AssessmentQuestionMediaInline]

    fieldsets = (
        ('Question Content', {
            'fields': ('question_text', 'question_type', 'skill_category', 'target_level')
        }),
        ('Answer', {
            'fields': ('options', 'correct_answer', 'explanation')
        }),
        ('Settings', {
            'fields': ('difficulty', 'points', 'estimated_time_seconds', 'is_active', 'created_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def media_count(self, obj):
        return obj.media_files.count()
    media_count.short_description = 'Media Files'


@admin.register(AssessmentResponse)
class AssessmentResponseAdmin(admin.ModelAdmin):
    list_display = ['assessment', 'question', 'is_correct', 'points_earned', 'time_taken_seconds', 'responded_at']
    list_filter = ['is_correct', 'responded_at']
    search_fields = ['assessment__user__username', 'user_answer']
    readonly_fields = ['assessment', 'question', 'user_answer', 'is_correct', 'points_earned', 'time_taken_seconds', 'responded_at']


@admin.register(UserLevel)
class UserLevelAdmin(admin.ModelAdmin):
    list_display = ['user', 'level', 'confidence_score', 'assessment_completed_at']
    list_filter = ['level', 'assessment_completed_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['user', 'assessment_completed_at', 'updated_at']

    fieldsets = (
        ('User Information', {
            'fields': ('user', 'level', 'confidence_score')
        }),
        ('Detailed Scores', {
            'fields': ('grammar_score', 'vocabulary_score', 'listening_score', 'reading_score'),
            'classes': ('collapse',)
        }),
        ('Assessment Details', {
            'fields': ('assessment_completed_at', 'assessment_version'),
            'classes': ('collapse',)
        }),
        ('Recommendations', {
            'fields': ('recommended_course_types', 'strengths', 'areas_for_improvement'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('updated_at',),
            'classes': ('collapse',)
        })
    )


# Legacy models (for backward compatibility)
@admin.register(AssessmentModel)
class LegacyAssessmentModelAdmin(admin.ModelAdmin):
    list_display = ['user', 'score', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username']
    readonly_fields = ['user', 'score', 'feedback', 'created_at']


@admin.register(UserAttempt)
class LegacyUserAttemptAdmin(admin.ModelAdmin):
    list_display = ['user', 'attempt_count', 'last_attempt']
    list_filter = ['last_attempt']
    search_fields = ['user__username']
    readonly_fields = ['user', 'attempt_count', 'last_attempt']


@admin.register(ProgressTracker)
class LegacyProgressTrackerAdmin(admin.ModelAdmin):
    list_display = ['user', 'completed', 'score', 'last_activity']
    list_filter = ['completed', 'last_activity']
    search_fields = ['user__username']
    readonly_fields = ['user', 'completed', 'score', 'last_activity']


@admin.register(PronunciationAssessment)
class LegacyPronunciationAssessmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'word', 'pronunciation_score', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'word']
    readonly_fields = ['user', 'word', 'pronunciation_score', 'created_at']


@admin.register(WritingAssessment)
class LegacyWritingAssessmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'overall_score', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username']
    readonly_fields = ['user', 'submitted_text', 'overall_score', 'created_at']


@admin.register(AssessmentQuestionMedia)
class AssessmentQuestionMediaAdmin(admin.ModelAdmin):
    list_display = ['question', 'media_type', 'title', 'display_order', 'is_active', 'created_at']
    list_filter = ['media_type', 'is_active', 'created_at']
    search_fields = ['question__question_text', 'title', 'description']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Media Information', {
            'fields': ('question', 'media_type', 'file', 'title', 'description')
        }),
        ('Display Settings', {
            'fields': ('display_order', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

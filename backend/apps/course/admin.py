from django.contrib import admin
from django.utils.html import format_html
from apps.course.models import (
    CoursesModel, LessonsModel, PartsModel, 
    QuestionsModel, TrainingsModel, CourseEnrollment
)

@admin.register(CoursesModel)
class CoursesAdmin(admin.ModelAdmin):
    list_display = ('title', 'level', 'age_group', 'status', 'created_at')
    search_fields = ('title', 'description')
    list_filter = ('level', 'age_group', 'status', 'created_at')
    

@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'enrolled_at', 'status')
    list_filter = ('status', 'enrolled_at')
    search_fields = ('student__username', 'course__title')


@admin.register(LessonsModel)
class LessonsAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order', 'created_at')
    list_filter = ('course', 'created_at')
    search_fields = ('title',)
    ordering = ('course', 'order')

@admin.register(PartsModel)
class PartsAdmin(admin.ModelAdmin):
    list_display = ('title', 'lesson', 'course', 'type_part', 'order')
    list_filter = ('type_part', 'lesson__course', 'created_at')
    search_fields = ('title',)
    ordering = ('lesson', 'order')

    def course(self, obj):
        return obj.lesson.course.title
    course.short_description = 'Course'
    course.admin_order_field = 'lesson__course__title'

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return ('type_part',)  # Make type_part readonly for existing objects
        return ()

@admin.register(QuestionsModel)
class QuestionsAdmin(admin.ModelAdmin):
    list_display = ('get_short_question', 'question_type', 'part', 'get_answer_preview', 'created_at')
    list_filter = ('question_type', 'part__type_part', 'created_at')
    search_fields = ('question_text', 'answer')

    def get_short_question(self, obj):
        return format_html("{}...", obj.question_text[:50])
    get_short_question.short_description = 'Question'

    def get_answer_preview(self, obj):
        if obj.question_type == 'multiple_choice':
            answer_options = obj.get_options_list()
            if obj.answer in answer_options:
                idx = answer_options.index(obj.answer)
                return f"A: {chr(ord('A') + idx)}"
        return obj.answer[:20]
    get_answer_preview.short_description = 'Answer'

    fieldsets = (
        ('Question Information', {
            'fields': ('part', 'question_type', 'question_text')
        }),
        ('Answer & Options', {
            'fields': ('answer', 'options', 'image')
        }),
        ('Feedback', {
            'fields': ('explanation', 'voice'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ('created_at', 'updated_at')

@admin.register(TrainingsModel)
class TrainingsAdmin(admin.ModelAdmin):
    list_display = ('title', 'part', 'order', 'has_image', 'has_voice')
    list_filter = ('part__type_part', 'created_at')
    search_fields = ('title',)
    ordering = ('part', 'order')

    def has_image(self, obj):
        return bool(obj.image)
    has_image.boolean = True

    def has_voice(self, obj):
        return bool(obj.voice)
    has_voice.boolean = True

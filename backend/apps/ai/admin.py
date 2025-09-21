from django.contrib import admin
from .models import AiContentProcessor
from django.utils.html import format_html

@admin.register(AiContentProcessor)
class AiContentProcessorAdmin(admin.ModelAdmin):
    list_display = ['lesson', 'part_type', 'ai_hint', 'content_type', 'is_processed', 'processing_status', 'created_at']
    list_filter = ['part_type', 'content_type', 'is_processed', 'created_at']
    search_fields = ['lesson__title']
    readonly_fields = ['is_processed', 'created_at', 'updated_at']
    
    def processing_status(self, obj):
        if obj.is_processed:
            return format_html('<span style="color: green;">✓ Processed</span>')
        return format_html('<span style="color: red;">× Not Processed</span>')
    
    processing_status.short_description = 'Status'

    fieldsets = (
        ('Basic Information', {
            'fields': ('lesson', 'part_type', 'content_type', 'file', 'ai_hint')
        }),
        ('Processing Status', {
            'fields': ('is_processed', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('part_type', 'content_type')  # Make type fields readonly for existing objects
        return self.readonly_fields
from django.contrib import admin, messages
from .models import AiContentProcessor, ContentFile
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.db.models import Q


class ContentFileInline(admin.TabularInline):
    model = ContentFile
    extra = 1  # Show one empty form by default
    fields = ['file_type', 'file']
    readonly_fields = ['uploaded_at']

    def get_queryset(self, request):
        """Show existing files"""
        return super().get_queryset(request).order_by('-uploaded_at')

    def has_add_permission(self, request, obj=None):
        """Allow adding files"""
        return True

    def has_change_permission(self, request, obj=None):
        """Allow changing files"""
        return True

    def has_delete_permission(self, request, obj=None):
        """Allow deleting files"""
        return True


@admin.register(AiContentProcessor)
class AiContentProcessorAdmin(admin.ModelAdmin):
    list_display = ['lesson', 'part_type', 'ai_hint', 'files_count', 'is_processed', 'processing_status', 'created_at']
    list_filter = ['part_type', 'is_processed', 'created_at']
    search_fields = ['lesson__title', 'ai_hint']
    readonly_fields = ['is_processed', 'created_at', 'updated_at', 'detected_type']
    actions = ['bulk_process_content']
    inlines = [ContentFileInline]

    def files_count(self, obj):
        """Show count of uploaded files"""
        count = obj.content_files.count()
        if count == 0:
            return format_html('<span style="color: red;">No files</span>')
        elif count == 1:
            return format_html('<span style="color: blue;">1 file</span>')
        else:
            return format_html('<span style="color: green;">{} files</span>', count)

    files_count.short_description = 'Files'

    def processing_status(self, obj):
        if obj.is_processed:
            return format_html('<span style="color: green;">✓ Processed</span>')
        return format_html('<span style="color: red;">× Not Processed</span>')

    processing_status.short_description = 'Status'

    def get_queryset(self, request):
        """Optimize queryset with prefetch"""
        return super().get_queryset(request).select_related('lesson').prefetch_related('content_files')

    fieldsets = (
        ('🧠 AI Content Creator', {
            'description': mark_safe('''
                <div style="background: #f0f9ff; padding: 12px; border-radius: 8px; margin-bottom: 16px;">
                    <h4 style="margin-top: 0; color: #0ea5e9;">🎯 Flexible Multi-File Upload System</h4>
                    <p>You can upload multiple files (PDFs, DOCXs, images, audio) for the same lesson and part type.
                    They'll be automatically combined and presented as rich, comprehensive learning content.</p>

                    <strong>Supported File Types:</strong>
                    <ul style="margin-bottom: 8px;">
                        <li>📄 <strong>PDFs:</strong> Documents, articles, worksheets</li>
                        <li>📝 <strong>DOCXs:</strong> Word documents, lesson plans</li>
                        <li>🖼️ <strong>Images:</strong> Pictures, diagrams, flashcards</li>
                        <li>🎵 <strong>Audio:</strong> Pronunciation guides, listening exercises</li>
                    </ul>

                    <strong>How to use:</strong>
                    <ol style="margin-bottom: 0;">
                        <li>Select the <strong>Lesson</strong> this content belongs to</li>
                        <li>Choose the <strong>Part Type</strong> (Vocabulary, Grammar, etc.)</li>
                        <li>Use the <strong>Content Files</strong> section below to upload multiple files</li>
                        <li>AI will combine all files automatically</li>
                    </ol>
                </div>
            '''),
            'fields': ('lesson', 'part_type', 'ai_hint')
        }),
        ('⚙️ Processing Status', {
            'fields': ('detected_type', 'is_processed', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        """Add helpful description to form"""
        form = super().get_form(request, obj, **kwargs)

        # Add helpful text to lesson field
        form.base_fields['lesson'].help_text = "The lesson this content belongs to. All content for the same lesson and part type will be combined."

        # Add helpful text to part_type field
        form.base_fields['part_type'].help_text = "Choose the learning section type. Multiple files will be combined for this section."

        # Add helpful text to ai_hint field
        form.base_fields['ai_hint'].help_text = "Optional: Describe your content to help AI understand it better (e.g., 'Business vocabulary with example sentences and pronunciation audio')."

        return form

    def save_model(self, request, obj, form, change):
        """Custom save logic with better error handling"""
        try:
            super().save_model(request, obj, form, change)

            # Only process if there are files and it's not already processed
            if obj.content_files.exists() and not obj.is_processed:
                # Trigger processing by saving again (will call save method logic)
                pass

            if obj.is_processed:
                files_count = obj.content_files.count()
                self.message_user(
                    request,
                    format_html(
                        '✅ Content processed successfully! {} files combined for rich learning experience.',
                        files_count
                    ),
                    messages.SUCCESS
                )
        except Exception as e:
            self.message_user(
                request,
                format_html('❌ Error processing content: {}', str(e)),
                messages.ERROR
            )

    def bulk_process_content(self, request, queryset):
        """Bulk action to process multiple content items"""
        processed_count = 0
        error_count = 0

        for obj in queryset:
            try:
                if not obj.is_processed and obj.content_files.exists():
                    # Force reprocessing
                    obj.is_processed = False
                    obj.save()  # This triggers the processing logic
                    processed_count += 1
            except Exception as e:
                error_count += 1
                self.message_user(
                    request,
                    format_html('Error processing {}: {}', obj, str(e)),
                    messages.WARNING
                )

        if processed_count > 0:
            self.message_user(
                request,
                format_html(f'✅ Successfully processed {processed_count} content items.'),
                messages.SUCCESS
            )

        if error_count > 0:
            self.message_user(
                request,
                format_html(f'⚠️ Failed to process {error_count} items. Check logs for details.'),
                messages.WARNING
            )

    bulk_process_content.short_description = "🔄 Process selected content items"

    def changelist_view(self, request, extra_context=None):
        """Add helpful context to changelist"""
        extra_context = extra_context or {}
        extra_context['title'] = format_html('{}', '🤖 AI Content Creator - Multi-File Upload System')

        # Add usage tips
        extra_context['usage_tips'] = mark_safe('''
            <div style="background: #fff3cd; border: 1px solid #ffeeba; padding: 12px; border-radius: 4px; margin-bottom: 16px;">
                <h5>📚 How to create rich learning content:</h5>
                <ol>
                    <li><strong>Select Lesson:</strong> Choose which lesson this content belongs to</li>
                    <li><strong>Choose Part Type:</strong> Vocabulary, Grammar, Writing, etc.</li>
                    <li><strong>Upload Multiple Files:</strong> Use the "Content Files" inline section to add PDFs, DOCXs, images, audio</li>
                    <li><strong>AI Processing:</strong> All files are processed by AI and combined into one rich experience</li>
                    <li><strong>Student Experience:</strong> Students see all content seamlessly combined</li>
                </ol>
                <p><em>Example: Upload lesson PDFs + vocabulary images + pronunciation audio → students get complete learning experience!</em></p>
            </div>
        ''')

        return super().changelist_view(request, extra_context)

    class Media:
        css = {
            'all': ('admin/css/ai-content-admin.css',)
        }
        js = ('admin/js/ai-content-admin.js',)


@admin.register(ContentFile)
class ContentFileAdmin(admin.ModelAdmin):
    list_display = ['processor', 'file_type', 'file', 'uploaded_at']
    list_filter = ['file_type', 'uploaded_at']
    search_fields = ['processor__lesson__title', 'file']
    readonly_fields = ['uploaded_at']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('processor__lesson')

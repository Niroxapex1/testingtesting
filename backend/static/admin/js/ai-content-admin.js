/**
 * AI Content Creator Admin JavaScript Enhancement
 * Provides interactive features for flexible multi-file content creation
 */

(function($) {
    'use strict';

    // Initialize when document is ready
    $(document).ready(function() {
        initAiContentCreator();
        setupHelpModal();
        enhanceBulkActions();
        setupFormValidation();
    });

    /**
     * Initialize AI Content Creator enhancements
     */
    function initAiContentCreator() {
        // Add visual enhancements to the admin interface
        addVisualIndicators();

        // Add success/warning messages for file operations
        enhanceMessages();

        // Setup file upload progress indicators
        setupFileUploadFeedback();

        // Add quick tips for common actions
        addQuickTips();
    }

    /**
     * Add visual indicators for file relationships
     */
    function addVisualIndicators() {
        // Highlight rows with related files
        $('td:contains("related files")').each(function() {
            var $cell = $(this);
            if ($cell.text().includes('related files')) {
                $cell.closest('tr').addClass('has-related-files');
            }
        });

        // Add progress badges for processing status
        $('.field-is_processed input[type="checkbox"]').each(function() {
            var $checkbox = $(this);
            var $row = $checkbox.closest('tr');
            var isProcessed = $checkbox.is(':checked');

            $row.find('.status-indicator').remove();

            var statusBadge = isProcessed ?
                '<span class="status-indicator processed">✓ Processed</span>' :
                '<span class="status-indicator pending">○ Pending</span>';

            $row.find('td:last').append(statusBadge);
        });
    }

    /**
     * Enhance message display
     */
    function enhanceMessages() {
        // Convert plain messages to enhanced styled messages
        $('.messagelist li').each(function() {
            var $message = $(this);

            // Style success messages
            if ($message.hasClass('success')) {
                $message.addClass('alert alert-success');
                addIconToMessage($message, 'check-circle');
            }

            // Style error messages
            if ($message.hasClass('error')) {
                $message.addClass('alert alert-danger');
                addIconToMessage($message, 'exclamation-triangle');
            }

            // Style warning messages
            if ($message.hasClass('warning')) {
                $message.addClass('alert alert-warning');
                addIconToMessage($message, 'exclamation-circle');
            }
        });
    }

    /**
     * Add icons to messages
     */
    function addIconToMessage($message, iconClass) {
        var iconHtml = '<i class="fas fa-' + iconClass + '" style="margin-right: 8px;"></i>';
        $message.prepend(iconHtml);
    }

    /**
     * Setup file upload feedback for inline files
     */
    function setupFileUploadFeedback() {
        // Handle inline file uploads
        $(document).on('change', 'input[type="file"][name$="-file"]', function() {
            var file = this.files[0];
            if (file) {
                // Show file info for this specific file upload
                showFileInfo(file, $(this).closest('.inline-related'));

                // Validate file type
                validateFileType(file);

                // Show processing preview
                showProcessingPreview(file);
            }
        });
    }

    /**
     * Show file information in the correct location
     */
    function showFileInfo(file, $container) {
        if (!$container) {
            // Fallback to old method if no container provided
            $container = $('#id_file').closest('.field');
        }

        var fileInfo = $('<div class="file-info-alert alert alert-info" style="margin-top: 10px;"></div>');

        var fileType = getFileTypeLabel(file.type);
        var fileSize = formatFileSize(file.size);
        var partType = $('#id_part_type').val();

        fileInfo.html(`
            <strong>Selected File:</strong> ${file.name}<br>
            <strong>Type:</strong> ${fileType}<br>
            <strong>Size:</strong> ${fileSize}
            ${partType ? '<strong>Will be processed as:</strong> ' + getPartTypeDescription(partType) : ''}
        `);

        $('.file-info-alert').remove();
        $container.append(fileInfo);
    }

    /**
     * Validate file type
     */
    function validateFileType(file) {
        var allowedTypes = {
            'PDF': ['application/pdf'],
            'image': ['image/jpeg', 'image/jpg', 'image/png'],
            'audio': ['audio/mpeg', 'audio/mp3', 'audio/wav']
        };

        var selectedContentType = $('#id_content_type').val();

        if (selectedContentType && !allowedTypes[selectedContentType].includes(file.type)) {
            showValidationError('File type does not match selected content type. Please select the correct content type.');
        } else {
            $('.validation-error').remove();
        }
    }

    /**
     * Show processing preview
     */
    function showProcessingPreview(file) {
        var selectedPartType = $('#id_part_type').val();
        var previewContent = '';

        switch(selectedPartType) {
            case 'Vocabulary':
                previewContent = '🔤 Will extract English words and create pronunciation exercises';
                break;
            case 'Grammar':
                previewContent = '📝 Will analyze grammar rules and create practice exercises';
                break;
            case 'Listening':
                previewContent = '🎧 Will transcribe audio and create comprehension questions';
                break;
            case 'Writing':
                previewContent = '✍️  Will create writing prompts and evaluation criteria';
                break;
            case 'Reading':
                previewContent = '📖 Will extract passages and create comprehension questions';
                break;
            default:
                previewContent = '🤖 AI will process this content automatically';
        }

        if (!$('.processing-preview').length) {
            var preview = $('<div class="processing-preview alert alert-light" style="margin-top: 10px; border: 2px solid #dee2e6;"></div>');
            preview.html('<strong>AI Processing Preview:</strong><br>' + previewContent);
            $('#id_file').after(preview);
        } else {
            $('.processing-preview').find('div').html('<strong>AI Processing Preview:</strong><br>' + previewContent);
        }
    }

    /**
     * Add quick tips
     */
    function addQuickTips() {
        // Add floating help button (if needed)
        if (!$('.quick-help-float').length) {
            var helpButton = $(`
                <div class="quick-help-float" style="
                    position: fixed;
                    bottom: 20px;
                    right: 20px;
                    background: #007bff;
                    color: white;
                    padding: 10px 15px;
                    border-radius: 50px;
                    cursor: pointer;
                    box-shadow: 0 4px 8px rgba(0,0,0,0.2);
                    z-index: 1000;
                    display: none;
                ">
                    <i class="fas fa-question-circle"></i>
                    <span style="margin-right: 8px;">Help</span>
                </div>
            `);

            $('body').append(helpButton);
            helpButton.fadeIn();

            helpButton.on('click', function() {
                showHelpModal();
            });
        }
    }

    /**
     * Setup help modal
     */
    function setupHelpModal() {
        // Create help modal if it doesn't exist
        if (!$('#help-modal').length) {
            var helpModal = $(`
                <div id="help-modal" class="help-modal" style="
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: rgba(0, 0, 0, 0.7);
                    display: none;
                    z-index: 10000;
                    align-items: center;
                    justify-content: center;
                ">
                    <div class="help-modal-content" style="
                        background: white;
                        padding: 30px;
                        border-radius: 8px;
                        max-width: 600px;
                        max-height: 80vh;
                        overflow-y: auto;
                        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                    ">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
                            <h3 style="margin: 0; color: #007bff;">🎯 Flexible Multi-File Upload Guide</h3>
                            <button id="close-help-modal" style="
                                background: none;
                                border: none;
                                font-size: 24px;
                                cursor: pointer;
                                color: #666;
                            ">×</button>
                        </div>

                        <div class="help-sections">
                            <div class="help-section" style="margin-bottom: 20px;">
                                <h4 style="color: #28a745; border-bottom: 2px solid #28a745; padding-bottom: 5px;">
                                    ✅ How It Works
                                </h4>
                                <ul style="line-height: 1.6;">
                                    <li>Upload multiple files for the same lesson and part type</li>
                                    <li>AI automatically processes and combines all files</li>
                                    <li>Students see integrated, rich learning content</li>
                                </ul>
                            </div>

                            <div class="help-section" style="margin-bottom: 20px;">
                                <h4 style="color: #007bff; border-bottom: 2px solid #007bff; padding-bottom: 5px;">
                                    📁 Supported File Types
                                </h4>
                                <ul style="line-height: 1.6;">
                                    <li><strong>PDF:</strong> Detailed materials, textbooks, articles</li>
                                    <li><strong>Images:</strong> Visual aids, charts, diagrams</li>
                                    <li><strong>Audio:</strong> Pronunciation guides, listening exercises</li>
                                </ul>
                            </div>

                            <div class="help-section" style="margin-bottom: 20px;">
                                <h4 style="color: #ffc107; border-bottom: 2px solid #ffc107; padding-bottom: 5px;">
                                    🚀 File Upload Tips
                                </h4>
                                <ul style="line-height: 1.6;">
                                    <li>Select the same <strong>Lesson</strong> for all related files</li>
                                    <li>Choose matching <strong>Part Type</strong> (Vocabulary, Grammar, etc.)</li>
                                    <li>Use descriptive file names for better AI understanding</li>
                                    <li>Add AI hints to help processing</li>
                                </ul>
                            </div>

                            <div class="help-section">
                                <h4 style="color: #dc3545; border-bottom: 2px solid #dc3545; padding-bottom: 5px;">
                                    📊 Example Scenarios
                                </h4>
                                <div style="background: #f8f9fa; padding: 15px; border-radius: 5px;">
                                    <strong>Business English Vocabulary:</strong>
                                    <ul style="margin-top: 5px;">
                                        <li>Upload 2 PDF files with vocabulary lists</li>
                                        <li>Upload 3 images of charts/diagrams</li>
                                        <li>Upload 1 audio file with pronunciation guide</li>
                                        <li>Result: Rich multimodal learning experience</li>
                                    </ul>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            `);

            $('body').append(helpModal);

            // Close modal events
            $('#close-help-modal, #help-modal').on('click', function(e) {
                if (e.target === this) {
                    closeHelpModal();
                }
            });
        }

        // Global showHelp function (called from admin template)
        window.showHelp = function() {
            showHelpModal();
        };
    }

    /**
     * Show help modal with dark mode detection
     */
    function showHelpModal() {
        // Detect dark mode and apply appropriate styling
        const isDarkMode = document.documentElement.getAttribute('data-theme') === 'dark' ||
                          window.matchMedia('(prefers-color-scheme: dark)').matches;

        if (isDarkMode) {
            $('#help-modal').addClass('dark-mode');
            $('.help-modal-content').css({
                'background': '#1a1a1a',
                'color': '#ffffff'
            });
            $('.help-sections h4').css('color', '#64b5f6');
            $('.help-section strong').css('color', '#ffffff');
        } else {
            $('#help-modal').removeClass('dark-mode');
            $('.help-modal-content').css({
                'background': 'white',
                'color': '#212529'
            });
            $('.help-sections h4').css('color', '#28a745');
            $('.help-section strong').css('color', 'inherit');
        }

        $('#help-modal').fadeIn();
    }

    /**
     * Close help modal
     */
    function closeHelpModal() {
        $('#help-modal').fadeOut();
    }

    /**
     * Enhance bulk actions
     */
    function enhanceBulkActions() {
        // Add confirmation to bulk processing action
        $('button[name="action"][value="bulk_process_content"]').on('click', function(e) {
            var checkedBoxes = $('input[name="_selected_action"]:checked');

            if (checkedBoxes.length === 0) {
                alert('Please select items to process.');
                e.preventDefault();
                return;
            }

            var confirmMessage = 'Process ' + checkedBoxes.length + ' selected content item(s)?\nThis will trigger AI processing for each file.';

            if (!confirm(confirmMessage)) {
                e.preventDefault();
            }
        });
    }

    /**
     * Get part type description for file preview
     */
    function getPartTypeDescription(partType) {
        var descriptions = {
            'Vocabulary': 'English words with pronunciation exercises',
            'Grammar': 'Grammar rules and practice exercises',
            'Writing': 'Writing prompts and evaluation criteria',
            'Listening': 'Audio transcription and comprehension questions',
            'Conversation': 'Conversation segments and practice',
            'Reading': 'Reading passages and comprehension questions',
            'Question': 'General practice questions',
            'Vocabulary Exercise': 'Vocabulary-focused exercises',
            'Word Pronunciation': 'Pronunciation training materials'
        };
        return descriptions[partType] || 'Learning content';
    }

    /**
     * Setup form validation
     */
    function setupFormValidation() {
        // Validate lesson and part type consistency
        $('form').on('submit', function(e) {
            var lesson = $('#id_lesson').val();
            var partType = $('#id_part_type').val();

            if (!lesson) {
                showValidationError('Please select a lesson.');
                e.preventDefault();
                return false;
            }

            if (!partType) {
                showValidationError('Please select a part type.');
                e.preventDefault();
                return false;
            }

            // Check that at least one file is selected in the inline forms
            var fileInputs = $('input[type="file"][name$="-file"]');
            var hasFile = false;

            fileInputs.each(function() {
                if (this.files && this.files.length > 0) {
                    hasFile = true;
                    return false; // Break out of loop
                }
            });

            if (!hasFile) {
                showValidationError('Please upload at least one file before saving.');
                e.preventDefault();
                return false;
            }

            return true; // Allow form submission
        });
    }

    /**
     * Show validation error
     */
    function showValidationError(message) {
        $('.validation-error').remove();

        var errorDiv = $('<div class="validation-error alert alert-danger" style="margin-top: 10px;"></div>');
        errorDiv.html('<i class="fas fa-exclamation-triangle" style="margin-right: 8px;"></i>' + message);

        $('.submit-row').before(errorDiv);

        // Scroll to error
        $('html, body').animate({
            scrollTop: errorDiv.offset().top - 20
        }, 200);
    }

    /**
     * Get file type label
     */
    function getFileTypeLabel(mimeType) {
        var typeMap = {
            'application/pdf': 'PDF Document',
            'image/jpeg': 'JPEG Image',
            'image/jpg': 'JPEG Image',
            'image/png': 'PNG Image',
            'audio/mpeg': 'MP3 Audio',
            'audio/mp3': 'MP3 Audio',
            'audio/wav': 'WAV Audio'
        };

        return typeMap[mimeType] || mimeType || 'Unknown';
    }

    /**
     * Format file size
     */
    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';

        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));

        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

})(django.jQuery || jQuery);

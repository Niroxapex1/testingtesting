from django.db import models
import PyPDF2
import pytesseract
from PIL import Image
from pydub import AudioSegment
import json
import logging
import os
from django.core.files.storage import default_storage
from django.core.exceptions import ValidationError
from docx import Document

class ContentFile(models.Model):
    """Individual files uploaded for AI content processing"""
    FILE_TYPES = (
        ('PDF', 'pdf'),
        ('DOCX', 'docx'),
        ('IMAGE', 'image'),
        ('AUDIO', 'audio'),
    )

    processor = models.ForeignKey('AiContentProcessor', on_delete=models.CASCADE, related_name='content_files')
    file = models.FileField(upload_to='ai_content/')
    file_type = models.CharField(max_length=10, choices=FILE_TYPES)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.file:
            if self.file_type == 'PDF' and not self.file.name.endswith('.pdf'):
                raise ValidationError('Please upload a PDF file.')
            elif self.file_type == 'DOCX' and not self.file.name.endswith('.docx'):
                raise ValidationError('Please upload a DOCX file.')
            elif self.file_type == 'IMAGE' and not any(self.file.name.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png']):
                raise ValidationError('Please upload a valid image file (jpg, jpeg, png).')
            elif self.file_type == 'AUDIO' and not any(self.file.name.lower().endswith(ext) for ext in ['.mp3', '.wav']):
                raise ValidationError('Please upload a valid audio file (mp3, wav).')

    class Meta:
        ordering = ['uploaded_at']
from config.aiapi import (
    analyze_vocabulary_content, create_vocabulary_questions, analyze_content_type,
    analyze_grammar_content, analyze_writing_content, analyze_listening_content,
    analyze_conversation_content, analyze_questions_content, analyze_reading_content,
    analyze_vocabulary_exercise_content, analyze_pronunciation_content,
    generate_listening_questions
)
from apps.course.models import PartsModel, QuestionsModel, LessonsModel, TrainingsModel
from apps.assessment.models import AssessmentModel
from django.conf import settings

logger = logging.getLogger(__name__)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': 'debug.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'ERROR',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'apps.ai.models': {
            'handlers': ['file', 'console'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}

class AiContentProcessor(models.Model):
    """Process different types of content and create corresponding course parts"""
    PART_TYPES = (
        ('Vocabulary', 'vocabulary'),
        ('Grammar', 'grammar'),
        ('Writing', 'writing'),
        ('Listening', 'listening'),
        ('Conversation', 'conversation'),
        ('Reading', 'reading'),
        ('Question', 'question'),
        ('Vocabulary Exercise', 'vocabulary_exercise'),
        ('Word Pronunciation', 'word_pronunciation'),
    )

    lesson = models.ForeignKey(LessonsModel, on_delete=models.CASCADE)
    part_type = models.CharField(max_length=20, choices=PART_TYPES, null=True, blank=True)
    ai_hint = models.TextField(
        null=True,
        blank=True,
        help_text="Optional hint to help AI better understand the content (e.g., 'This PDF contains vocabulary with example sentences' or 'Audio file for pronunciation practice')"
    )
    detected_type = models.CharField(max_length=20, null=True, blank=True)
    is_processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        type_display = self.get_part_type_display() if self.part_type else self.detected_type
        return f"{type_display} Content for {self.lesson.title}"

    def clean(self):
        # Validation is now handled by ContentFile model
        pass

    def detect_content_type(self):
        """Use AI to detect the type of content"""
        content = self._extract_text_content()
        
        # Combine content with AI hint if available
        if self.ai_hint:
            analysis_content = f"Content Context/Hint: {self.ai_hint}\n\nContent: {content}"
        else:
            analysis_content = content
            
        detected_type = analyze_content_type(analysis_content)
        
        # The detected type will already be capitalized from the AI response
        if detected_type in dict(self.PART_TYPES).keys():
            self.detected_type = detected_type
            if not self.part_type:  # Only set if not manually specified
                self.part_type = detected_type
            self.save(update_fields=['detected_type', 'part_type'])
        else:
            raise ValidationError(f"Could not detect content type from material")

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        self.clean()
        super().save(*args, **kwargs)
        
        if is_new and not self.is_processed:
            try:
                if not self.part_type:
                    self.detect_content_type()
                self.process_content()
            except Exception as e:
                logger.error(f"Error processing content: {str(e)}")
                self.is_processed = False
                super().save(update_fields=['is_processed'])
                raise ValidationError(f"Failed to process content: {str(e)}")

    def process_content(self):
        processors = {
            'Vocabulary': self._process_vocabulary,
            'Grammar': self._process_grammar,
            'Writing': self._process_writing,
            'Listening': self._process_listening,
            'Conversation': self._process_conversation,
            'Reading': self._process_reading,
            'Question': self._process_general_questions,
            'Vocabulary Exercise': self._process_vocabulary_exercise,
            'Word Pronunciation': self._process_pronunciation,
        }

        if self.part_type not in processors:
            raise ValidationError(f"Unsupported part type: {self.part_type}")

        try:
            processors[self.part_type]()
            self.is_processed = True
            super().save(update_fields=['is_processed'])
        except Exception as e:
            logger.error(f"Processing error for {self.part_type}: {str(e)}")
            raise ValidationError(f"Content processing failed: {str(e)}")

    def _extract_text_content(self):
        """Extract text from all uploaded files (PDF, DOCX, IMAGE)"""
        texts = []

        for content_file in self.content_files.all():
            try:
                if content_file.file_type == 'PDF':
                    with default_storage.open(content_file.file.name, 'rb') as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        text = " ".join(page.extract_text() for page in pdf_reader.pages)
                        texts.append(f"[PDF: {content_file.file.name}] {text}")

                elif content_file.file_type == 'DOCX':
                    document = Document(default_storage.open(content_file.file.name))
                    doc_text = []
                    for paragraph in document.paragraphs:
                        if paragraph.text.strip():
                            doc_text.append(paragraph.text)
                    text = "\n".join(doc_text)
                    texts.append(f"[DOCX: {content_file.file.name}] {text}")

                elif content_file.file_type == 'IMAGE':
                    image = Image.open(default_storage.open(content_file.file.name))
                    text = pytesseract.image_to_string(image)
                    texts.append(f"[IMAGE: {content_file.file.name}] {text}")

            except Exception as e:
                logger.warning(f"Error extracting text from {content_file.file.name}: {str(e)}")
                continue

        return "\n\n".join(texts)

    def _process_vocabulary(self):
        """Process vocabulary content"""
        content = self._extract_text_content()
        vocabulary_data = json.loads(analyze_vocabulary_content(content))
        
        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Vocabulary Practice",
            content=vocabulary_data,
            type_part='Vocabulary'
        )

        # Create questions and training materials for vocabulary practice
        for idx, word_data in enumerate(vocabulary_data.get('vocabulary', [])):
            QuestionsModel.objects.create(
                part=part,
                question_text=f"Pronounce the word: {word_data['word']}",
                answer=word_data['word']
            )

            TrainingsModel.objects.create(
                part=part,
                title=f"Vocabulary: {word_data['word']}",
                order=idx,  # Use the index as order
                content=json.dumps({
                    'word': word_data['word'],
                    'meaning': word_data['meaning'],
                    'example': word_data.get('example', ''),
                    'pronunciation': word_data.get('pronunciation', '')
                })
            )

    def _process_grammar(self):
        """Process grammar content"""
        content = self._extract_text_content()
        grammar_data = json.loads(self._analyze_grammar_content(content))

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Grammar Practice",
            content=grammar_data,
            type_part='Grammar'
        )

        # Create trainings for grammar concepts
        for idx, training in enumerate(grammar_data.get('trainings', [])):
            TrainingsModel.objects.create(
                part=part,
                title=f"Grammar Concept {idx+1}",
                content=json.dumps(training),
                order=idx
            )

        # Create practice questions
        for idx, question in enumerate(grammar_data.get('questions', [])):
            QuestionsModel.objects.create(
                part=part,
                question_text=question['text'],
                answer=question['answer']
            )

    def _process_writing(self):
        """Process writing content"""
        content = self._extract_text_content()
        writing_data = json.loads(self._analyze_writing_content(content))

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Writing Exercise",
            content=writing_data,
            type_part='Writing'
        )

        # Create writing prompts and examples
        for idx, training in enumerate(writing_data.get('trainings', [])):
            TrainingsModel.objects.create(
                part=part,
                title=f"Writing Prompt {idx+1}",
                content=json.dumps(training),
                order=idx
            )

        # Create evaluation questions if any
        for question in writing_data.get('questions', []):
            QuestionsModel.objects.create(
                part=part,
                question_text=question['text'],
                answer=question['answer']
            )

    def _process_listening(self):
        """Process listening content"""
        # Check if we have audio files
        audio_files = self.content_files.filter(file_type='AUDIO')
        if not audio_files.exists():
            raise ValidationError("Listening exercises require audio content")

        # For now, use the first audio file - in future we could support multiple
        audio_file = audio_files.first()

        # Initialize combined listening data
        all_listening_data = []
        combined_transcript = ""
        all_audio_variants = {}

        # Process each audio file
        for audio_file in audio_files:
            try:
                # Analyze individual audio file
                individual_data = json.loads(self._analyze_listening_content_individual(audio_file))

                # Create audio speed variants for each file
                speed_variants = self._create_audio_speed_variants(audio_file.file.path)
                all_audio_variants[audio_file.file.name] = speed_variants

                individual_data['audio_variants'] = speed_variants
                all_listening_data.append(individual_data)

                # Combine transcripts
                if 'transcript' in individual_data:
                    combined_transcript += f"[Audio: {audio_file.file.name}] {individual_data['transcript']}\n\n"

                logger.info(f"Successfully processed audio file: {audio_file.file.name}")

            except Exception as e:
                logger.error(f"Error processing audio file {audio_file.file.name}: {str(e)}")
                continue

        # Combine all listening data
        if all_listening_data:
            combined_data = all_listening_data[0]  # Use first one as base
            combined_data['transcript'] = combined_transcript.strip()
            combined_data['audio_variants'] = all_audio_variants

            # Combine questions from all audio files
            all_questions = []
            for data in all_listening_data:
                if 'questions' in data:
                    all_questions.extend(data['questions'])
            combined_data['questions'] = all_questions

            listening_data = combined_data
        else:
            # Fallback to processing without specific audio files
            content = self._extract_text_content()
            listening_data = json.loads(self._analyze_listening_content_from_text(content))

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Listening Exercise",
            content=listening_data,
            type_part='Listening'
        )

        # Create comprehension questions with audio variants
        for question in listening_data.get('questions', []):
            # Add audio variants information to each question
            question_data = {
                'question_text': question['text'],
                'audio_variants': all_audio_variants if all_audio_variants else {}
            }

            # Link to first audio file for voice field (legacy compatibility)
            first_audio = audio_files.first() if audio_files.exists() else None

            QuestionsModel.objects.create(
                part=part,
                question_text=json.dumps(question_data),  # Store structured data
                answer=question['answer'],
                voice=first_audio.file if first_audio else None
            )

    def _process_conversation(self):
        """Process conversation content"""
        content = self._extract_text_content()
        conversation_data = json.loads(self._analyze_conversation_content(content))

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Conversation Practice",
            content=conversation_data,
            type_part='Conversation'
        )

        # Create conversation trainings
        for idx, training in enumerate(conversation_data.get('trainings', [])):
            TrainingsModel.objects.create(
                part=part,
                title=f"Conversation Segment {idx+1}",
                content=json.dumps(training),
                order=idx
            )

        # Create practice questions if any
        for question in conversation_data.get('questions', []):
            QuestionsModel.objects.create(
                part=part,
                question_text=question['text'],
                answer=question['answer']
            )

    def _process_reading(self):
        """Process reading content"""
        content = self._extract_text_content()
        reading_data = json.loads(self._analyze_reading_content(content))

        # Enhance with audio processing if audio files are provided
        audio_files = self.content_files.filter(file_type='AUDIO')
        if audio_files.exists():
            # Use first audio file for now - could be extended to support multiple
            first_audio = audio_files.first()

            # Create audio speed variants
            speed_variants = self._create_audio_speed_variants(first_audio.file.path)
            reading_data['audio_variants'] = speed_variants

            # Create line-by-line audio segments
            line_segments = self._create_line_audio_segments(content, first_audio.file.path)
            if line_segments:
                reading_data['line_segments'] = line_segments

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Reading Comprehension",
            content=reading_data,
            type_part='Reading'
        )

        # Create reading trainings (passages/sections) with enhanced audio data
        for idx, training in enumerate(reading_data.get('trainings', [])):
            # Add audio information if available
            if 'audio_variants' in reading_data:
                training['audio_variants'] = reading_data['audio_variants']
            if 'line_segments' in reading_data:
                training['line_segments'] = reading_data['line_segments']

            TrainingsModel.objects.create(
                part=part,
                title=f"Reading Passage {idx+1}",
                content=json.dumps(training),
                order=idx
            )

        # Create comprehension questions
        for question in reading_data.get('questions', []):
            QuestionsModel.objects.create(
                part=part,
                question_type=question.get('type', 'open_ended'),
                question_text=question['text'],
                options=question.get('options'),
                answer=question['answer'],
                explanation=question.get('explanation', ''),
            )

    def _process_general_questions(self):
        """Process general questions content"""
        content = self._extract_text_content()
        questions_data = json.loads(self._analyze_questions_content(content))

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Practice Questions",
            content=questions_data,
            type_part='Question'
        )

        for question in questions_data.get('questions', []):
            QuestionsModel.objects.create(
                part=part,
                question_type=question.get('type', 'open_ended'),
                question_text=question['text'],
                options=question.get('options'),  # For multiple choice
                answer=question['answer'],
                explanation=question.get('explanation', ''),  # Feedback for wrong answers
            )

    def _process_vocabulary_exercise(self):
        """Process vocabulary exercise content"""
        content = self._extract_text_content()
        exercise_data = json.loads(self._analyze_vocabulary_exercise_content(content))

        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Vocabulary Exercise",
            content=exercise_data,
            type_part='Vocabulary Exercise'
        )

        # Store display words as trainings
        for idx, word in enumerate(exercise_data.get('display_words', [])):
            TrainingsModel.objects.create(
                part=part,
                title=f"Word {idx+1}",
                content=json.dumps(word),
                order=idx
            )

        # Create questions
        for question in exercise_data.get('questions', []):
            QuestionsModel.objects.create(
                part=part,
                question_text=question['question_text'],
                answer=json.dumps(question['correct_answers'])  # List of answers
            )

    def _process_pronunciation(self):
        """Process pronunciation content"""
        content = self._extract_text_content()
        pronunciation_data = json.loads(self._analyze_pronunciation_content(content))
        
        part = PartsModel.objects.create(
            lesson=self.lesson,
            title="Pronunciation Practice",
            content=pronunciation_data,
            type_part='Word Pronunciation'
        )

        for word_data in pronunciation_data.get('words', []):
            TrainingsModel.objects.create(
                part=part,
                content=json.dumps(word_data)
            )

    # AI Analysis Methods
    def _analyze_grammar_content(self, content):
        """Analyze grammar content using AI"""
        return analyze_grammar_content(content)

    def _analyze_writing_content(self, content):
        """Analyze writing content using AI"""
        return analyze_writing_content(content)

    def _analyze_listening_content_individual(self, audio_file):
        """Analyze individual listening content using AI"""
        try:
            # Transcribe the audio file first
            import whisper
            model = whisper.load_model("base")
            transcript = model.transcribe(str(audio_file.file.file))
            transcript_text = transcript["text"]

            # Then generate questions from the transcript
            listening_data = json.loads(generate_listening_questions(transcript_text))
            listening_data['transcript'] = transcript_text
            return json.dumps(listening_data)
        except Exception as e:
            logger.error(f"Error in listening analysis for {audio_file.file.name}: {str(e)}")
            return json.dumps({
                'questions': [],
                'transcript': 'Error processing audio',
                'error': str(e)
            })

    def _analyze_listening_content(self):
        """Analyze listening content using AI (legacy method for backward compatibility)"""
        # This method is kept for backward compatibility but should not be used
        # with the new multi-file system
        audio_files = self.content_files.filter(file_type='AUDIO')
        if audio_files.exists():
            return self._analyze_listening_content_individual(audio_files.first())
        return json.dumps({'questions': [], 'transcript': '', 'error': 'No audio files'})

    def _analyze_listening_content_from_text(self, content):
        """Analyze listening content from text when no audio files are present"""
        # This is a fallback for text-based listening exercises
        try:
            # Generate questions from text content
            listening_data = json.loads(generate_listening_questions(content))
            listening_data['transcript'] = content
            return json.dumps(listening_data)
        except Exception as e:
            return json.dumps({'questions': [], 'transcript': content, 'error': str(e)})

    def _analyze_conversation_content(self, content):
        """Analyze conversation content using AI"""
        return analyze_conversation_content(content)

    def _analyze_reading_content(self, content):
        """Analyze reading content using AI"""
        return analyze_reading_content(content)

    def _analyze_questions_content(self, content):
        """Analyze and generate questions using AI"""
        return analyze_questions_content(content)

    def _analyze_vocabulary_exercise_content(self, content):
        """Analyze vocabulary exercise content using AI"""
        return analyze_vocabulary_exercise_content(content)

    def _analyze_pronunciation_content(self, content):
        """Analyze pronunciation content using AI"""
        return analyze_pronunciation_content(content)

    def _create_audio_speed_variants(self, audio_file_path):
        """Create multiple speed variants of audio file (0.75x, 1x, 1.5x)"""
        try:
            audio = AudioSegment.from_file(audio_file_path)

            variants = {}
            speeds = [0.75, 1.0, 1.5]

            base_name = os.path.splitext(audio_file_path)[0]

            for speed in speeds:
                if speed != 1.0:  # Skip creating 1x since original is 1x
                    # Change speed and save
                    if speed == 0.75:
                        slowed_audio = audio.speedup(playback_speed=speed)
                        variant_path = f"{base_name}_slow.mp3"
                    elif speed == 1.5:
                        sped_audio = audio.speedup(playback_speed=speed)
                        variant_path = f"{base_name}_fast.mp3"

                    # Export with high quality
                    if speed == 0.75:
                        slowed_audio.export(variant_path, format="mp3", bitrate="192k")
                        variants['slow'] = variant_path
                    elif speed == 1.5:
                        sped_audio.export(variant_path, format="mp3", bitrate="192k")
                        variants['fast'] = variant_path

            variants['normal'] = audio_file_path  # Original is normal speed
            return variants

        except Exception as e:
            logger.error(f"Error creating audio speed variants: {str(e)}")
            return {'normal': audio_file_path}  # Return original on error

    def _create_line_audio_segments(self, text_content, audio_file_path):
        """Create audio segments for each line/sentence in the text"""
        try:
            # Split text into lines/sentences
            lines = [line.strip() for line in text_content.split('\n') if line.strip()]
            if len(lines) < 2:  # If not enough lines, split by sentences
                import re
                lines = re.split(r'[.!?]+', text_content)
                lines = [line.strip() for line in lines if line.strip()]

            if len(lines) <= 1:
                return {}  # No segmentation needed

            audio = AudioSegment.from_file(audio_file_path)
            duration_ms = len(audio)

            # Estimate timing per line (simple equal distribution)
            time_per_line = duration_ms / len(lines)

            segments = {}
            base_name = os.path.splitext(audio_file_path)[0]

            for i, line in enumerate(lines):
                start_time = int(i * time_per_line)
                end_time = int((i + 1) * time_per_line)

                if i == len(lines) - 1:  # Last segment goes to end
                    end_time = duration_ms

                # Extract segment
                segment_audio = audio[start_time:end_time]
                segment_path = f"{base_name}_line_{i+1}.mp3"
                segment_audio.export(segment_path, format="mp3", bitrate="192k")

                segments[f"line_{i+1}"] = {
                    'text': line,
                    'audio_path': segment_path,
                    'start_time': start_time,
                    'end_time': end_time
                }

            return segments

        except Exception as e:
            logger.error(f"Error creating line audio segments: {str(e)}")
            return {}

    class Meta:
        ordering = ['-created_at']

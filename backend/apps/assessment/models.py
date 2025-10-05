from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.account.models import CustomUser

# ==================== LEVEL DETERMINATION ASSESSMENT ====================

class LevelAssessment(models.Model):
    """Independent assessment for determining student English level"""

    LEVEL_CHOICES = (
        ('beginner', 'Beginner (A1-A2)'),
        ('intermediate', 'Intermediate (B1-B2)'),
        ('advanced', 'Advanced (C1-C2)'),
    )

    STATUS_CHOICES = (
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('expired', 'Expired'),
    )

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='level_assessment')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    time_taken = models.DurationField(null=True, blank=True)  # Total time spent
    current_question_index = models.PositiveIntegerField(default=0)

    # Final results (populated after completion)
    final_level = models.CharField(max_length=20, choices=LEVEL_CHOICES, null=True, blank=True)
    overall_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    grammar_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    vocabulary_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    listening_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    reading_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)

    # Assessment metadata
    total_questions = models.PositiveIntegerField(default=0)
    answered_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Level Assessment - {self.user.username}"

    def can_start_assessment(self):
        """Check if user can start the assessment"""
        return self.status == 'not_started'

    def can_resume_assessment(self):
        """Check if user can resume an in-progress assessment"""
        return self.status == 'in_progress'

    def start_assessment(self):
        """Start the assessment"""
        self.status = 'in_progress'
        self.started_at = timezone.now()
        self.save()

    def complete_assessment(self):
        """Mark assessment as completed and calculate final level"""
        self.status = 'completed'
        self.completed_at = timezone.now()

        if self.started_at:
            self.time_taken = self.completed_at - self.started_at

        # Calculate final level based on scores
        self._calculate_final_level()
        self.save()

    def _calculate_final_level(self):
        """Calculate final English level based on scores"""
        if not self.overall_score:
            return

        if self.overall_score >= 80:
            self.final_level = 'advanced'
        elif self.overall_score >= 60:
            self.final_level = 'intermediate'
        else:
            self.final_level = 'beginner'

    def get_progress_percentage(self):
        """Get assessment completion percentage"""
        if self.total_questions == 0:
            return 0
        return (self.answered_questions / self.total_questions) * 100

    def is_expired(self, max_duration_minutes=60):
        """Check if assessment has expired"""
        if self.status != 'in_progress' or not self.started_at:
            return False

        elapsed = timezone.now() - self.started_at
        return elapsed.total_seconds() > (max_duration_minutes * 60)

    class Meta:
        ordering = ['-created_at']


class AssessmentQuestion(models.Model):
    """Questions for level determination assessment"""

    AGE_GROUPS = (
        ('child', 'کودک'),
        ('teen', 'نوجوان'),
        ('adult', 'بزرگسال'),
        ('all', 'همه گروه‌های سنی'),
    )

    QUESTION_TYPES = (
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('fill_blank', 'Fill in the Blank'),
        ('listening', 'Listening Comprehension'),
        ('reading', 'Reading Comprehension'),
        ('audio', 'Audio Response'),  # New type for audio-based questions
    )

    SKILL_CATEGORIES = (
        ('grammar', 'Grammar'),
        ('vocabulary', 'Vocabulary'),
        ('listening', 'Listening'),
        ('reading', 'Reading'),
        ('mixed', 'Mixed Skills'),
    )

    LEVEL_TARGET = (
        ('beginner', 'Beginner (A1-A2)'),
        ('intermediate', 'Intermediate (B1-B2)'),
        ('advanced', 'Advanced (C1-C2)'),
        ('all', 'All Levels'),
    )

    # Question content
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='multiple_choice')
    skill_category = models.CharField(max_length=20, choices=SKILL_CATEGORIES, default='mixed')
    target_level = models.CharField(max_length=20, choices=LEVEL_TARGET, default='all')
    age_group = models.CharField(max_length=10, choices=AGE_GROUPS, default='all', help_text="Which age group this question is targeted for")

    # Answer options and correct answer
    options = models.JSONField(null=True, blank=True, help_text="List of options for multiple choice")
    correct_answer = models.TextField(help_text="Correct answer or explanation")
    explanation = models.TextField(blank=True, help_text="Explanation shown after answering")

    # Question metadata
    difficulty = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(5)])
    points = models.PositiveIntegerField(default=1)
    estimated_time_seconds = models.PositiveIntegerField(default=60)

    # Status
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_assessment_questions')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.question_type}: {self.question_text[:50]}..."

    def get_options_list(self):
        """Get options as a list"""
        if self.question_type == 'multiple_choice' and self.options:
            return self.options
        elif self.question_type == 'true_false':
            return ['True', 'False']
        return []

    def check_answer(self, user_answer):
        """Check if user's answer is correct"""
        user_answer = user_answer.strip().lower()
        correct_answer = self.correct_answer.strip().lower()

        if self.question_type == 'multiple_choice':
            return user_answer == correct_answer
        elif self.question_type == 'true_false':
            return user_answer in ['true', 'false'] and user_answer == correct_answer
        elif self.question_type == 'fill_blank':
            # Allow partial credit for fill-in-the-blank
            return correct_answer in user_answer or user_answer in correct_answer
        else:
            # For other types, do similarity check
            return self._calculate_similarity(user_answer, correct_answer) > 0.7

    def _calculate_similarity(self, text1, text2):
        """Calculate text similarity for open-ended questions"""
        words1 = set(text1.split())
        words2 = set(text2.split())
        if not words1 or not words2:
            return 0
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union)

    class Meta:
        ordering = ['difficulty', 'created_at']


class AssessmentQuestionMedia(models.Model):
    """Media files associated with assessment questions (supports multiple media per question)"""

    MEDIA_TYPES = (
        ('image', 'Image'),
        ('audio', 'Audio'),
        ('video', 'Video'),
        ('document', 'Document'),
    )

    question = models.ForeignKey(AssessmentQuestion, on_delete=models.CASCADE, related_name='media_files')
    media_type = models.CharField(max_length=20, choices=MEDIA_TYPES)
    file = models.FileField(upload_to='assessment/questions/media/')
    title = models.CharField(max_length=200, blank=True, help_text="Optional title for the media")
    description = models.TextField(blank=True, help_text="Optional description")
    display_order = models.PositiveIntegerField(default=0, help_text="Order for displaying media (0 = first)")
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.question.question_text[:30]}... - {self.media_type}: {self.title or self.file.name}"

    class Meta:
        ordering = ['question', 'display_order', 'created_at']
        unique_together = ['question', 'file']  # Prevent duplicate files for same question


class AssessmentResponse(models.Model):
    """User responses to assessment questions"""

    assessment = models.ForeignKey(LevelAssessment, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(AssessmentQuestion, on_delete=models.CASCADE, related_name='responses')
    user_answer = models.TextField()
    is_correct = models.BooleanField(default=False)
    points_earned = models.PositiveIntegerField(default=0)
    time_taken_seconds = models.PositiveIntegerField(default=0)
    responded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Response by {self.assessment.user.username} - {'Correct' if self.is_correct else 'Incorrect'}"

    class Meta:
        unique_together = ['assessment', 'question']
        ordering = ['responded_at']


class UserLevel(models.Model):
    """Store user's determined English level"""

    LEVEL_CHOICES = (
        ('beginner', 'Beginner (A1-A2)'),
        ('intermediate', 'Intermediate (B1-B2)'),
        ('advanced', 'Advanced (C1-C2)'),
    )

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='english_level')
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    confidence_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], help_text="How confident we are in this level assessment")

    # Detailed scores
    grammar_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    vocabulary_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    listening_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    reading_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)

    # Assessment details
    assessment_completed_at = models.DateTimeField(auto_now_add=True)
    assessment_version = models.CharField(max_length=20, default='1.0', help_text="Version of assessment used")

    # Recommendations
    recommended_course_types = models.JSONField(default=list, help_text="List of recommended course types")
    strengths = models.JSONField(default=list, help_text="List of user's strengths")
    areas_for_improvement = models.JSONField(default=list, help_text="Areas that need improvement")

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.level}"

    def get_level_description(self):
        """Get detailed description of the level"""
        descriptions = {
            'beginner': 'Basic English learner focusing on fundamental grammar, vocabulary, and communication skills.',
            'intermediate': 'Intermediate English learner with good foundational knowledge, working on fluency and complex structures.',
            'advanced': 'Advanced English learner with strong language skills, focusing on nuances, idioms, and professional communication.'
        }
        return descriptions.get(self.level, 'Unknown level')

    def get_recommended_courses(self):
        """Get course recommendations based on level"""
        recommendations = {
            'beginner': ['Basic Grammar', 'Essential Vocabulary', 'Simple Conversations', 'Pronunciation Basics'],
            'intermediate': ['Advanced Grammar', 'Business English', 'Academic Writing', 'Listening Comprehension'],
            'advanced': ['Professional Communication', 'Advanced Writing', 'Public Speaking', 'Literature Analysis']
        }
        return recommendations.get(self.level, [])

    class Meta:
        ordering = ['-assessment_completed_at']


# ==================== LEGACY MODELS (for backward compatibility) ====================
# These models are kept for existing functionality but should not be used for new features

class UserAttempt(models.Model):
    """Track user attempts at questions/exercises - LEGACY"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='legacy_attempts')
    attempt_count = models.PositiveIntegerField(default=1)
    last_attempt = models.DateTimeField(default=timezone.now)
    next_attempt_available = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-last_attempt']

    def can_attempt(self):
        if self.next_attempt_available:
            return timezone.now() >= self.next_attempt_available
        return True

    def record_attempt(self, cooldown_minutes=None):
        self.attempt_count += 1
        self.last_attempt = timezone.now()
        if cooldown_minutes:
            self.next_attempt_available = self.last_attempt + timezone.timedelta(minutes=cooldown_minutes)
        self.save()


class AssessmentModel(models.Model):
    """Track user assessment scores and feedback - LEGACY"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='legacy_assessments')
    score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    feedback = models.TextField(blank=True)
    improvement_suggestions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Legacy Assessment by {self.user} - Score: {self.score}"


class ProgressTracker(models.Model):
    """Track user progress on specific parts, lessons, and courses"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='progress_tracks')
    part = models.ForeignKey('course.PartsModel', on_delete=models.CASCADE, null=True, blank=True, related_name='progress_tracks')
    lesson = models.ForeignKey('course.LessonsModel', on_delete=models.CASCADE, null=True, blank=True, related_name='progress_tracks')
    course = models.ForeignKey('course.CoursesModel', on_delete=models.CASCADE, null=True, blank=True, related_name='progress_tracks')

    completed = models.BooleanField(default=False)
    score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], default=0)
    progress_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, help_text="Completion percentage 0-100")

    # Vocabulary lesson progress (for learning position tracking)
    current_vocabulary_word_index = models.IntegerField(default=0, help_text="Current word position in vocabulary lessons")

    last_activity = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-last_activity']
        unique_together = [
            ['user', 'part'],  # One progress track per user per part
            ['user', 'lesson'],  # One progress track per user per lesson
            ['user', 'course'],  # One progress track per user per course
        ]

    def __str__(self):
        if self.part:
            return f"{self.user.username} - Part: {self.part.title} - {self.progress_percentage}%"
        elif self.lesson:
            return f"{self.user.username} - Lesson: {self.lesson.title} - {self.progress_percentage}%"
        elif self.course:
            return f"{self.user.username} - Course: {self.course.title} - {self.progress_percentage}%"
        return f"{self.user.username} - Progress Track"

    def update_progress(self, new_score, completed=False):
        """Update progress when a new assessment is completed"""
        if new_score is not None:
            self.score = max(self.score, new_score)
        if completed:
            self.completed = True
        self._calculate_progress_percentage()
        self.save()
        self._update_parent_progress()

    def _calculate_progress_percentage(self):
        """Calculate progress percentage based on score for parts"""
        if self.part and self.score > 0:
            # Parts are considered complete at score >= 70
            self.progress_percentage = min(100.0, self.score)
            if self.score >= 70:
                self.completed = True
        elif self.lesson or self.course:
            # For lessons and courses, this will be calculated from child completion
            pass

    def _update_parent_progress(self):
        """Update progress of parent entities (part -> lesson -> course)"""
        if self.part and not self.lesson:
            # Update lesson progress based on completed parts
            self._update_lesson_progress()
        elif self.lesson and not self.course:
            # Update course progress based on completed lessons
            self._update_course_progress()

    def _update_lesson_progress(self):
        """Update lesson progress based on completed parts"""
        lesson = self.part.lesson
        total_parts = lesson.parts.count()
        completed_parts = lesson.parts.filter(
            progress_tracks__user=self.user,
            progress_tracks__completed=True
        ).count()

        lesson_progress, created = ProgressTracker.objects.get_or_create(
            user=self.user,
            lesson=lesson,
            defaults={'score': 0, 'progress_percentage': 0.0}
        )

        if total_parts > 0:
            lesson_progress.progress_percentage = (completed_parts / total_parts) * 100
            lesson_progress.completed = completed_parts == total_parts
            lesson_progress.score = min(100, int(lesson_progress.progress_percentage))

        lesson_progress.save()
        lesson_progress._update_course_progress()

    def _update_course_progress(self):
        """Update course progress based on completed lessons"""
        if self.lesson:
            course = self.lesson.course
            # Update course progress from lesson
            course_progress, created = ProgressTracker.objects.get_or_create(
                user=self.user,
                course=course,
                defaults={'score': 0, 'progress_percentage': 0.0}
            )

            total_lessons = course.lessons.count()
            completed_lessons = course.lessons.filter(
                progress_tracks__user=self.user,
                progress_tracks__completed=True
            ).count()

            if total_lessons > 0:
                course_progress.progress_percentage = (completed_lessons / total_lessons) * 100
                course_progress.completed = completed_lessons == total_lessons
                course_progress.score = min(100, int(course_progress.progress_percentage))

            course_progress.save()

        elif self.course:
            # Direct course progress update (rare case)
            pass

    @classmethod
    def get_or_create_part_progress(cls, user, part):
        """Get or create progress tracker for a specific part"""
        return cls.objects.get_or_create(
            user=user,
            part=part,
            defaults={'score': 0, 'progress_percentage': 0.0}
        )

    @classmethod
    def get_or_create_lesson_progress(cls, user, lesson):
        """Get or create progress tracker for a specific lesson"""
        progress, created = cls.objects.get_or_create(
            user=user,
            lesson=lesson,
            defaults={'score': 0, 'progress_percentage': 0.0}
        )

        # If newly created, calculate current progress based on parts
        if created:
            total_parts = lesson.parts.count()
            completed_parts = lesson.parts.filter(
                progress_tracks__user=user,
                progress_tracks__completed=True
            ).count()

            if total_parts > 0:
                progress.progress_percentage = (completed_parts / total_parts) * 100
                progress.completed = completed_parts == total_parts
                progress.score = min(100, int(progress.progress_percentage))
                progress.save()

        return progress, created

    @classmethod
    def get_or_create_course_progress(cls, user, course):
        """Get or create progress tracker for a specific course"""
        progress, created = cls.objects.get_or_create(
            user=user,
            course=course,
            defaults={'score': 0, 'progress_percentage': 0.0}
        )

        # If newly created, calculate current progress based on lessons
        if created:
            total_lessons = course.lessons.count()
            completed_lessons = course.lessons.filter(
                progress_tracks__user=user,
                progress_tracks__completed=True
            ).count()

            if total_lessons > 0:
                progress.progress_percentage = (completed_lessons / total_lessons) * 100
                progress.completed = completed_lessons == total_lessons
                progress.score = min(100, progress.progress_percentage)
                progress.save()

        return progress, created


class PronunciationAssessment(models.Model):
    """Track pronunciation assessment results - LEGACY"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='legacy_pronunciation_assessments')
    word = models.CharField(max_length=100)
    pronunciation_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    accent_feedback = models.TextField()
    recorded_audio = models.FileField(upload_to='pronunciation_attempts/', null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class VocabularyWordProgress(models.Model):
    """Track individual word progress within vocabulary parts"""

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='vocabulary_word_progress')
    part = models.ForeignKey('course.PartsModel', on_delete=models.CASCADE, related_name='word_progress_tracks')
    word = models.CharField(max_length=200)  # The English word
    meaning = models.CharField(max_length=500)  # Persian translation/meaning

    # Progress tracking
    attempts_count = models.PositiveIntegerField(default=0)  # Total attempts (max 3 per session)
    correct_pronunciation_count = models.PositiveIntegerField(default=0)  # Correct pronunciations
    is_mastered = models.BooleanField(default=False)  # True when 3/3 correct or after 3 attempts

    # Scores from last attempts
    last_pronunciation_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    last_accent_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)
    last_reading_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], null=True, blank=True)

    # Average scores across all attempts
    avg_pronunciation_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], default=0)
    avg_accent_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], default=0)
    avg_reading_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], default=0)

    # Metadata
    first_attempt_at = models.DateTimeField(null=True, blank=True)
    last_attempt_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'part', 'word']  # One progress record per user per word per part
        ordering = ['-last_attempt_at']

    def __str__(self):
        return f"{self.user.username} - {self.word} - {self.correct_pronunciation_count}/3 correct"

    def record_attempt(self, pronunciation_score, accent_score=None, reading_score=None):
        """Record a new pronunciation attempt"""

        # Update attempt counts
        self.attempts_count += 1

        if self.attempts_count == 1:
            self.first_attempt_at = timezone.now()

        # Update scores
        if pronunciation_score >= 60:  # Consider 60% as correct
            self.correct_pronunciation_count += 1

        # Update last scores
        self.last_pronunciation_score = pronunciation_score
        if accent_score is not None:
            self.last_accent_score = accent_score
        if reading_score is not None:
            self.last_reading_score = reading_score

        # Recalculate averages
        self._update_averages()

        # Check mastery conditions
        self._check_mastery()

        self.save()

        # Update part progress after word progress update
        self._update_part_progress()

        return self.is_mastered

    def _update_averages(self):
        """Recalculate average scores based on all attempts"""
        # This is a simplified approach - in production, you might want to store all attempts
        if self.attempts_count == 1:
            self.avg_pronunciation_score = self.last_pronunciation_score or 0
            self.avg_accent_score = self.last_accent_score or 0
            self.avg_reading_score = self.last_reading_score or 0
        else:
            # Calculate weighted average (more recent attempts have more weight)
            weight_new = 0.7
            weight_old = 1 - weight_new

            self.avg_pronunciation_score = int(
                self.avg_pronunciation_score * weight_old +
                (self.last_pronunciation_score or 0) * weight_new
            )
            self.avg_accent_score = int(
                self.avg_accent_score * weight_old +
                (self.last_accent_score or 50) * weight_new
            )
            self.avg_reading_score = int(
                self.avg_reading_score * weight_old +
                (self.last_reading_score or 50) * weight_new
            )

    def _check_mastery(self):
        """Check if word is mastered based on attempt history"""
        # Mastery conditions:
        # 1. 3 correct pronunciations (perfect mastery)
        # 2. After 3 attempts total, mark as completed even if not perfect
        # 3. High average scores (>=70%) can also indicate mastery

        if self.correct_pronunciation_count >= 3:
            self.is_mastered = True
        elif self.attempts_count >= 3:
            self.is_mastered = True  # Allow progression after 3 attempts
        elif self.avg_pronunciation_score >= 70 and self.attempts_count >= 2:
            self.is_mastered = True  # Early mastery for consistently good performers

    def _update_part_progress(self):
        """Update the parent part's progress based on word completion"""
        from apps.course.models import PartsModel

        # Get total words in this part
        try:
            part = PartsModel.objects.get(id=self.part_id)
            # Assuming vocabulary words come from trainings with titles containing words
            total_words = part.trainings.filter(title__icontains=':').count() or 1

            # Count mastered words
            mastered_words = VocabularyWordProgress.objects.filter(
                user=self.user,
                part=self.part,
                is_mastered=True
            ).count()

            # Calculate part progress percentage
            part_progress_pct = min(100.0, (mastered_words / total_words) * 100.0 if total_words > 0 else 0)

            # Update ProgressTracker for this part
            progress_track, created = ProgressTracker.objects.get_or_create(
                user=self.user,
                part=self.part,
                defaults={'score': 0, 'progress_percentage': 0.0}
            )

            progress_track.score = int(part_progress_pct)
            progress_track.progress_percentage = part_progress_pct
            progress_track.completed = (mastered_words >= total_words) if total_words > 0 else False
            progress_track.save()

            # The ProgressTracker model will automatically update lesson and course progress

        except Exception as e:
            print(f"Error updating part progress: {e}")  # Should use logging in production


class WritingAssessment(models.Model):
    """Track writing assessment results - LEGACY"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='legacy_writing_assessments')
    submitted_text = models.TextField()
    grammar_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    vocabulary_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    structure_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    overall_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    feedback = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

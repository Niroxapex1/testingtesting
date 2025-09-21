from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.course.models import QuestionsModel, PartsModel, LessonsModel
from apps.account.models import CustomUser

class UserAttempt(models.Model):
    """Track user attempts at questions/exercises"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='attempts')
    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE, related_name='user_attempts')
    question = models.ForeignKey(QuestionsModel, on_delete=models.CASCADE, related_name='user_attempts', null=True)
    attempt_count = models.PositiveIntegerField(default=1)
    last_attempt = models.DateTimeField(default=timezone.now)
    next_attempt_available = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ['user', 'part', 'question']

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
    """Track user assessment scores and feedback"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='assessments')
    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE, related_name='assessments')
    question = models.ForeignKey(QuestionsModel, on_delete=models.CASCADE, related_name='assessments', null=True)
    score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    feedback = models.TextField(blank=True)
    improvement_suggestions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Assessment by {self.user} - Score: {self.score}"

class ProgressTracker(models.Model):
    """Track overall user progress in courses and lessons"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='progress')
    lesson = models.ForeignKey(LessonsModel, on_delete=models.CASCADE, related_name='user_progress')
    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE, related_name='user_progress')
    completed = models.BooleanField(default=False)
    score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], default=0)
    last_activity = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'lesson', 'part']
        ordering = ['-last_activity']

    def update_progress(self, new_score):
        """Update progress when a new assessment is completed"""
        self.score = max(self.score, new_score)  # Keep highest score
        if self.score >= 70:  # Consider part completed if score is 70% or higher
            self.completed = True
        self.save()

class PronunciationAssessment(models.Model):
    """Track pronunciation assessment results"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='pronunciation_assessments')
    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE, related_name='pronunciation_assessments')
    word = models.CharField(max_length=100)
    pronunciation_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    accent_feedback = models.TextField()
    recorded_audio = models.FileField(upload_to='pronunciation_attempts/', null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

class WritingAssessment(models.Model):
    """Track writing assessment results"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='writing_assessments')
    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE, related_name='writing_assessments')
    submitted_text = models.TextField()
    grammar_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    vocabulary_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    structure_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    overall_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    feedback = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
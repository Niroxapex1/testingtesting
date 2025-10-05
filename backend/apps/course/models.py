from django.db import models
from apps.account.models import CustomUser
from django.utils import timezone
import json
# Create your models here.

class CoursesModel(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    )

    LEVEL_CHOICES = (
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    )

    AGE_GROUP_CHOICES = (
        ('children', 'Children'),
        ('teenagers', 'Teenagers'),
        ('adults', 'Adults'),
    )

    # Removed user field - only admins can create courses now
    title = models.CharField(max_length=100)
    description = models.TextField()
    poster = models.ImageField(upload_to='courses/posters/', null=True, blank=True)

    # Course categorization
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='beginner')
    age_group = models.CharField(max_length=20, choices=AGE_GROUP_CHOICES, default='adults')

    # Purchase/Pricing fields
    is_free = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    currency = models.CharField(max_length=3, default='USD')

    # Publication status
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_purchasable(self):
        """Check if course is available for purchase"""
        return self.status == 'published' and not self.is_free

    @property
    def display_price(self):
        """Get formatted price display"""
        if self.is_free:
            return 'Free'
        return f"${self.price}"

    @property
    def lesson_count(self):
        """Get the number of lessons in this course"""
        return self.lessons.count()

    def __str__(self):
        return f"{self.title} - {self.display_price}"

    class Meta:
        ordering = ['-created_at']


class CourseEnrollment(models.Model):
    """Track which students are enrolled in which courses"""
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(CoursesModel, on_delete=models.CASCADE, related_name='enrollments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    progress_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)

    class Meta:
        unique_together = ['student', 'course']
        ordering = ['-enrolled_at']

    def __str__(self):
        return f"{self.student.username} - {self.course.title}"

    def update_progress(self):
        """Update progress percentage based on completed parts"""
        from apps.assessment.models import ProgressTracker

        total_parts = self.course.lessons.aggregate(
            total=models.Count('parts')
        )['total'] or 0

        if total_parts == 0:
            self.progress_percentage = 0
            self.save()
            return

        completed_parts = ProgressTracker.objects.filter(
            user=self.student,
            part__lesson__course=self.course,
            completed=True
        ).count()

        self.progress_percentage = (completed_parts / total_parts) * 100
        self.save()

        # Mark as completed if 100%
        if self.progress_percentage >= 100:
            self.status = 'completed'
            self.completed_at = timezone.now()
            self.save()


class CourseComment(models.Model):
    """Course comments and ratings from students"""
    course = models.ForeignKey(CoursesModel, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='course_comments')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])  # 1-5 stars
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['course', 'user']  # One comment per user per course
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.course.title} - {self.rating} stars"


class CourseFAQ(models.Model):
    """Frequently Asked Questions for courses"""
    course = models.ForeignKey(CoursesModel, on_delete=models.CASCADE, related_name='faq')
    question = models.CharField(max_length=255)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['course', 'order']
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"FAQ: {self.course.title} - {self.question[:50]}"


class LessonsModel(models.Model):
    course = models.ForeignKey(CoursesModel, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    @property
    def parts(self):
        """Get parts for this lesson"""
        return PartsModel.objects.filter(lesson=self)

    class Meta:
        ordering = ['-created_at']

class PartsModel(models.Model):
    TYPE_CHOICES = (
        ('Vocabulary','vocabulary'),
        ('Grammar','grammar'),
        ('Writing','writing'),
        ('Listening','listening'),
        ('Conversation','conversation'),
        ('Question','question'),
        ('Reading','reading'),
        ('Vocabulary Exercise','vocabulary_exercise'),
        ('Word Pronunciation','word_pronunciation'),
        ('Test','test'),

    )
    lesson = models.ForeignKey(LessonsModel, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    title = models.CharField(max_length=100)
    content = models.JSONField()
    type_part = models.CharField(max_length=20, choices=TYPE_CHOICES)  # Changed field name
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.lesson.course.title} - {self.title}'

    class Meta:
        ordering = ['-created_at']



class QuestionsModel(models.Model):
    QUESTION_TYPES = (
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('fill_blank', 'Fill in the Blank'),
        ('open_ended', 'Open Ended'),
        ('image_based', 'Image Based'),
        ('pronunciation', 'Pronunciation Practice'),
    )

    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE)
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='open_ended')
    question_text = models.TextField()
    options = models.JSONField(null=True, blank=True, help_text="For multiple choice: list of options")
    answer = models.TextField()
    explanation = models.TextField(null=True, blank=True, help_text="Feedback shown when answer is incorrect")
    image = models.ImageField(upload_to='questions/images/', null=True, blank=True)
    voice = models.FileField(upload_to='questions/voices/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.question_text:
            raise ValueError("Question text is required.")

        # Set question_type based on part type if not set
        if not self.question_type or self.question_type == 'open_ended':
            if self.part.type_part == 'Vocabulary':
                self.question_type = 'pronunciation'
            elif self.part.type_part == 'Question':
                # For Question parts, type will be set by processing
                pass

        super().save(*args, **kwargs)

    def get_options_list(self):
        """Get options as a list for multiple choice questions"""
        if self.question_type == 'multiple_choice' and self.options:
            return self.options
        elif self.question_type == 'true_false':
            return ['True', 'False']
        return []

    def __str__(self):
        return f"{self.question_type}: {self.question_text[:50]}"

    class Meta:
        ordering = ['-created_at']

class TrainingsModel(models.Model):
    """Model for storing training materials and examples"""
    part = models.ForeignKey(PartsModel, on_delete=models.CASCADE, related_name='trainings')
    title = models.CharField(max_length=200)
    content = models.JSONField(help_text="JSON content specific to part type")
    order = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='trainings/images/', null=True, blank=True)
    voice = models.FileField(upload_to='trainings/voices/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    def get_type_specific_content(self):
        """Get content formatted according to part type"""
        part_type = self.part.type_part
        content = self.content or {}
        
        if part_type == 'Vocabulary':
            return {
                'word': content.get('word', ''),
                'meaning': content.get('meaning', ''),
                'example': content.get('example', ''),
                'pronunciation_guide': content.get('pronunciation_guide', '')
            }
        elif part_type == 'Grammar':
            return {
                'concept': content.get('concept', ''),
                'explanation': content.get('explanation', ''),
                'examples': content.get('examples', [])
            }
        elif part_type == 'Writing':
            return {
                'prompt': content.get('prompt', ''),
                'guidelines': content.get('guidelines', ''),
                'example': content.get('example', '')
            }
        elif part_type == 'Conversation':
            return {
                'dialogue': content.get('dialogue', []),
                'context': content.get('context', ''),
                'vocabulary': content.get('vocabulary', [])
            }
        return content

    class Meta:
        ordering = ['order', '-created_at']
        unique_together = ['part', 'order']


# Evaluation Classes for Each Part Type
class PartEvaluator:
    """Base class for part-specific evaluation logic"""

    def __init__(self, part, user):
        self.part = part
        self.user = user

    def evaluate(self, user_input, **kwargs):
        """Base evaluation method - should be overridden"""
        raise NotImplementedError("Subclasses must implement evaluate method")


class VocabularyEvaluator(PartEvaluator):
    """Evaluation logic specific to Vocabulary parts"""

    def evaluate(self, audio_file, target_word, attempt_number=1):
        """Evaluate pronunciation with attempt tracking and word progress saving"""
        from config.aiapi import evaluate_pronunciation
        from apps.assessment.models import VocabularyWordProgress

        # Evaluate pronunciation
        result = json.loads(evaluate_pronunciation(audio_file, target_word))

        # Extract scores for progress tracking
        overall_score = result.get('overall_score', 0)
        pronunciation_score = result.get('pronunciation_accuracy', overall_score)
        accent_score = result.get('accent_quality', overall_score)
        reading_score = result.get('fluency_score', overall_score)

        # Get or create word progress record
        word_progress, created = VocabularyWordProgress.objects.get_or_create(
            user=self.user,
            part=self.part,
            word=target_word.lower(),
            defaults={
                'meaning': self._get_word_meaning(target_word),  # Get from part content
                'attempts_count': 0,
                'correct_pronunciation_count': 0
            }
        )

        # Record this attempt
        is_mastered = word_progress.record_attempt(
            pronunciation_score=int(pronunciation_score),
            accent_score=int(accent_score),
            reading_score=int(reading_score)
        )

        # Calculate part-level score (average of mastered words * individual attempts)
        part_score = self._calculate_part_score()

        return {
            'can_attempt': not is_mastered or word_progress.attempts_count < 3,
            'evaluation': result,
            'word_progress': {
                'attempts_count': word_progress.attempts_count,
                'correct_pronunciation_count': word_progress.correct_pronunciation_count,
                'is_mastered': word_progress.is_mastered,
                'avg_pronunciation_score': word_progress.avg_pronunciation_score,
                'part_score': part_score
            },
            'attempt_number': attempt_number,
            'improvement_hints': self._get_improvement_hints(result),
            'part_score': part_score  # Overall part progress score
        }

    def _get_word_meaning(self, target_word):
        """Get the Persian meaning for a word from trainings data"""
        # Look through trainings to find the word and its meaning
        trainings = self.part.trainings.all()
        target_word_lower = target_word.lower()

        for training in trainings:
            # Parse training content
            content = training.content
            if isinstance(content, str):
                try:
                    content = json.loads(content)
                except json.JSONDecodeError:
                    continue

            # Check if this training contains the target word
            word_in_content = content.get('word', '').lower()
            if word_in_content == target_word_lower:
                return content.get('meaning', target_word)

            # Alternative: check training title format like "Word: album"
            title_parts = training.title.split(':')
            if len(title_parts) > 1 and title_parts[1].strip().lower() == target_word_lower:
                return content.get('meaning', target_word) if isinstance(content, dict) else title_parts[1].strip()

        return target_word  # Fallback to the word itself

    def _calculate_part_score(self):
        """Calculate overall part score based on mastered words progress"""
        from apps.assessment.models import VocabularyWordProgress

        # Get all words in this part
        all_words = VocabularyWordProgress.objects.filter(
            user=self.user,
            part=self.part
        )

        if not all_words.exists():
            return 0

        # Calculate weighted score based on mastery and attempts
        total_score = 0
        total_weight = 0

        for word_progress in all_words:
            # Weight mastered words higher (they're fully learned)
            weight = 3 if word_progress.is_mastered else min(word_progress.attempts_count, 3)
            total_weight += weight
            total_score += word_progress.avg_pronunciation_score * weight

        # Return weighted average
        return int(total_score / total_weight) if total_weight > 0 else 0

    def _get_improvement_hints(self, result):
        """Generate improvement hints based on evaluation"""
        score = result.get('overall_score', 0)
        hints = []

        if score < 50:
            hints.append("تمرکز بیشتری روی تلفظ حروف صدادار داشته باشید")
            hints.append("کلمه را چندین بار با صدای بلند تکرار کنید")
        elif score < 70:
            hints.append("به ریتم و سرعت طبیعی انگلیسی توجه کنید")
            hints.append("از آینه برای کنترل حرکات دهان استفاده کنید")
        else:
            hints.append("عالی! به تمرین ادامه دهید")

        return hints


class ConversationEvaluator(PartEvaluator):
    """Evaluation logic specific to Conversation parts"""

    def evaluate(self, conversation_data):
        """Evaluate conversation practice performance"""
        from apps.assessment.models import AssessmentModel
        from config.aiapi import evaluate_conversation_response

        total_exchanges = len(conversation_data.get('exchanges', []))
        correct_responses = 0
        feedback = []

        for exchange in conversation_data.get('exchanges', []):
            user_input = exchange.get('user_input', '')
            expected_response = exchange.get('expected_response', '')

            if user_input and expected_response:
                # Evaluate using AI
                evaluation = json.loads(evaluate_conversation_response(
                    user_input, expected_response
                ))

                if evaluation.get('overall_score', 0) >= 70:
                    correct_responses += 1

                feedback.append({
                    'user_input': user_input,
                    'expected_response': expected_response,
                    'evaluation': evaluation,
                    'score': evaluation.get('overall_score', 0)
                })

                # Record individual assessment
                AssessmentModel.objects.create(
                    user=self.user,
                    part=self.part,
                    score=evaluation.get('overall_score', 0),
                    feedback=json.dumps(evaluation)
                )

        score = (correct_responses / total_exchanges * 100) if total_exchanges > 0 else 0

        return {
            'score': score,
            'correct_responses': correct_responses,
            'total_exchanges': total_exchanges,
            'feedback': feedback,
            'improvement_hints': self._get_conversation_hints(score, feedback)
        }

    def _get_conversation_hints(self, score, feedback):
        """Generate conversation-specific improvement hints"""
        hints = []

        if score < 50:
            hints.append("به تلفظ و ساختار جملات در مکالمه توجه کنید")
            hints.append("سعی کنید طبیعی‌تر صحبت کنید")
        elif score < 70:
            hints.append("واژگان مکالمه خود را گسترش دهید")
            hints.append("به ریتم طبیعی انگلیسی توجه کنید")
        else:
            hints.append("مکالمه خوبی داشتید!")

        return hints


class QuestionEvaluator(PartEvaluator):
    """Evaluation logic specific to Question parts"""

    def evaluate(self, answers_dict):
        """Evaluate general question answers"""
        from apps.assessment.models import AssessmentModel

        total_questions = len(answers_dict)
        correct_answers = 0
        feedback = []

        for question_id, user_answer in answers_dict.items():
            try:
                question = QuestionsModel.objects.get(id=question_id, part=self.part)
                is_correct = self._check_question_answer(question, user_answer)

                if is_correct:
                    correct_answers += 1
                else:
                    feedback.append({
                        'question': question.question_text,
                        'user_answer': user_answer,
                        'correct_answer': question.answer,
                        'explanation': question.explanation
                    })

                AssessmentModel.objects.create(
                    user=self.user,
                    part=self.part,
                    question=question,
                    score=100 if is_correct else 0,
                    feedback=question.explanation if not is_correct else ""
                )
            except QuestionsModel.DoesNotExist:
                continue

        score = (correct_answers / total_questions * 100) if total_questions > 0 else 0

        return {
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'feedback': feedback,
            'improvement_hints': self._get_question_hints(score, feedback)
        }

    def _check_question_answer(self, question, user_answer):
        """Check question answer based on type"""
        user_answer = user_answer.strip().lower()
        correct_answer = question.answer.strip().lower()

        if question.question_type == 'multiple_choice':
            return user_answer == correct_answer
        elif question.question_type == 'true_false':
            return user_answer in ['true', 'false'] and user_answer == correct_answer
        elif question.question_type == 'fill_blank':
            # Allow partial credit for fill-in-the-blank
            return correct_answer in user_answer or user_answer in correct_answer
        else:
            # For open-ended, do similarity check
            return self._similarity_check(user_answer, correct_answer) > 0.7

    def _similarity_check(self, text1, text2):
        """Simple similarity check for open-ended questions"""
        words1 = set(text1.split())
        words2 = set(text2.split())
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union) if union else 0

    def _get_question_hints(self, score, feedback):
        """Generate question-specific improvement hints"""
        hints = []

        if score < 50:
            hints.append("سوالات را با دقت بیشتری بخوانید")
            hints.append("از راهنمایی‌های موجود استفاده کنید")
        elif score < 70:
            hints.append("به جزئیات سوالات توجه کنید")
            hints.append("پاسخ‌های خود را بازبینی کنید")
        else:
            hints.append("عملکرد خوبی داشتید!")

        return hints


class VocabularyExerciseEvaluator(PartEvaluator):
    """Evaluation logic specific to Vocabulary Exercise parts"""

    def evaluate(self, answers_dict):
        """Evaluate vocabulary exercise answers"""
        from apps.assessment.models import AssessmentModel

        total_questions = len(answers_dict)
        correct_answers = 0
        feedback = []

        for question_id, user_answer in answers_dict.items():
            try:
                question = QuestionsModel.objects.get(id=question_id, part=self.part)
                is_correct = self._check_vocabulary_answer(question, user_answer)

                if is_correct:
                    correct_answers += 1
                else:
                    feedback.append({
                        'question': question.question_text,
                        'user_answer': user_answer,
                        'correct_answer': question.answer,
                        'explanation': question.explanation
                    })

                AssessmentModel.objects.create(
                    user=self.user,
                    part=self.part,
                    question=question,
                    score=100 if is_correct else 0,
                    feedback=question.explanation if not is_correct else ""
                )
            except QuestionsModel.DoesNotExist:
                continue

        score = (correct_answers / total_questions * 100) if total_questions > 0 else 0

        return {
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'feedback': feedback,
            'improvement_hints': self._get_vocabulary_exercise_hints(score, feedback)
        }

    def _check_vocabulary_answer(self, question, user_answer):
        """Check vocabulary exercise answer"""
        # Answer is stored as JSON array of correct answers
        correct_answers = json.loads(question.answer)
        user_answer = user_answer.strip().lower()

        # Check if user answer matches any correct answer
        for correct in correct_answers:
            if user_answer == correct.strip().lower():
                return True

        return False

    def _get_vocabulary_exercise_hints(self, score, feedback):
        """Generate vocabulary exercise-specific improvement hints"""
        hints = []

        if score < 50:
            hints.append("واژگان را بهتر تمرین کنید")
            hints.append("معنی کلمات را مرور کنید")
        elif score < 70:
            hints.append("به کاربرد کلمات در جمله توجه کنید")
            hints.append("تمرین بیشتری با کلمات جدید داشته باشید")
        else:
            hints.append("واژگان خوبی دارید!")

        return hints


class WordPronunciationEvaluator(PartEvaluator):
    """Evaluation logic specific to Word Pronunciation parts"""

    def evaluate(self, audio_file, target_word):
        """Evaluate word pronunciation"""
        from config.aiapi import evaluate_pronunciation

        # Evaluate pronunciation
        result = json.loads(evaluate_pronunciation(audio_file, target_word))

        return {
            'evaluation': result,
            'improvement_hints': self._get_pronunciation_hints(result)
        }

    def _get_pronunciation_hints(self, result):
        """Generate pronunciation-specific improvement hints"""
        score = result.get('overall_score', 0)
        hints = []

        if score < 50:
            hints.append("قوانین آواشناسی را بهتر تمرین کنید")
            hints.append("به تلفظ حروف بی‌صدا توجه کنید")
        elif score < 70:
            hints.append("صدای مصوت‌ها را بهتر تمرین کنید")
            hints.append("از دیکشنری آوایی استفاده کنید")
        else:
            hints.append("تلفظ خوبی دارید!")

        return hints


class GrammarEvaluator(PartEvaluator):
    """Evaluation logic specific to Grammar parts"""

    def evaluate(self, answers_dict):
        """Evaluate grammar quiz answers"""
        from apps.assessment.models import AssessmentModel

        total_questions = len(answers_dict)
        correct_answers = 0
        feedback = []

        # Evaluate each answer
        for question_id, user_answer in answers_dict.items():
            try:
                question = QuestionsModel.objects.get(id=question_id, part=self.part)
                is_correct = self._check_answer(question, user_answer)

                if is_correct:
                    correct_answers += 1
                else:
                    feedback.append({
                        'question': question.question_text,
                        'user_answer': user_answer,
                        'correct_answer': question.answer,
                        'explanation': question.explanation
                    })

                # Record individual assessment
                AssessmentModel.objects.create(
                    user=self.user,
                    part=self.part,
                    question=question,
                    score=100 if is_correct else 0,
                    feedback=question.explanation if not is_correct else ""
                )
            except QuestionsModel.DoesNotExist:
                continue

        # Calculate overall score
        score = (correct_answers / total_questions * 100) if total_questions > 0 else 0

        return {
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'feedback': feedback,
            'improvement_hints': self._get_grammar_hints(score, feedback)
        }

    def _check_answer(self, question, user_answer):
        """Check if user's answer is correct"""
        if question.question_type == 'multiple_choice':
            return user_answer.strip().lower() == question.answer.strip().lower()
        elif question.question_type == 'true_false':
            return user_answer.strip().lower() in ['true', 'false'] and user_answer.strip().lower() == question.answer.strip().lower()
        else:
            # For other types, do basic comparison
            return user_answer.strip().lower() == question.answer.strip().lower()

    def _get_grammar_hints(self, score, feedback):
        """Generate grammar-specific improvement hints"""
        hints = []

        if score < 50:
            hints.append("قوانین گرامری پایه را مرور کنید")
            hints.append("از کتاب‌های گرامر مقدماتی استفاده کنید")
        elif score < 70:
            hints.append("به ساختار جملات توجه بیشتری کنید")
            hints.append("زمان‌های فعل را بهتر تمرین کنید")
        else:
            hints.append("گرامر خوبی دارید! به تمرین ادامه دهید")

        # Add specific feedback based on mistakes
        if feedback:
            hints.append("به توضیحات سوالات اشتباه توجه کنید")

        return hints


class WritingEvaluator(PartEvaluator):
    """Evaluation logic specific to Writing parts"""

    def evaluate(self, submitted_text):
        """Evaluate writing submission"""
        from config.aiapi import evaluate_writing
        from apps.assessment.models import WritingAssessment

        # Get evaluation criteria from part content
        criteria = self.part.content.get('evaluation_criteria', {})

        # Evaluate using AI
        result = json.loads(evaluate_writing(submitted_text, json.dumps(criteria)))

        # Create assessment record
        assessment = WritingAssessment.objects.create(
            user=self.user,
            part=self.part,
            submitted_text=submitted_text,
            grammar_score=result.get('grammar_score', 0),
            vocabulary_score=result.get('vocabulary_score', 0),
            structure_score=result.get('structure_score', 0),
            overall_score=result.get('overall_score', 0),
            feedback=json.dumps(result)
        )

        return {
            'evaluation': result,
            'improvement_hints': self._get_writing_hints(result)
        }

    def _get_writing_hints(self, result):
        """Generate writing-specific improvement hints"""
        hints = []
        overall_score = result.get('overall_score', 0)

        if overall_score < 50:
            hints.append("ساختار نوشتاری خود را بهبود بخشید")
            hints.append("از جملات ساده‌تر استفاده کنید")
        elif overall_score < 70:
            hints.append("واژگان متنوع‌تری استفاده کنید")
            hints.append("به انسجام متن توجه کنید")
        else:
            hints.append("نوشتار خوبی دارید!")

        return hints


class ListeningEvaluator(PartEvaluator):
    """Evaluation logic specific to Listening parts"""

    def evaluate(self, answers_dict):
        """Evaluate listening comprehension answers"""
        from apps.assessment.models import AssessmentModel

        total_questions = len(answers_dict)
        correct_answers = 0
        feedback = []

        for question_id, user_answer in answers_dict.items():
            try:
                question = QuestionsModel.objects.get(id=question_id, part=self.part)
                is_correct = self._check_listening_answer(question, user_answer)

                if is_correct:
                    correct_answers += 1
                else:
                    feedback.append({
                        'question': question.question_text,
                        'user_answer': user_answer,
                        'correct_answer': question.answer,
                        'explanation': question.explanation
                    })

                AssessmentModel.objects.create(
                    user=self.user,
                    part=self.part,
                    question=question,
                    score=100 if is_correct else 0,
                    feedback=question.explanation if not is_correct else ""
                )
            except QuestionsModel.DoesNotExist:
                continue

        score = (correct_answers / total_questions * 100) if total_questions > 0 else 0

        return {
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'feedback': feedback,
            'improvement_hints': self._get_listening_hints(score, feedback)
        }

    def _check_listening_answer(self, question, user_answer):
        """Check listening comprehension answer"""
        # More lenient checking for listening (allow minor variations)
        user_answer = user_answer.strip().lower()
        correct_answer = question.answer.strip().lower()

        # Direct match
        if user_answer == correct_answer:
            return True

        # For multiple choice, check if user selected correct option
        if question.question_type == 'multiple_choice' and question.options:
            return user_answer in [opt.lower() for opt in question.options if opt.lower() == correct_answer]

        return False

    def _get_listening_hints(self, score, feedback):
        """Generate listening-specific improvement hints"""
        hints = []

        if score < 50:
            hints.append("به فایل صوتی چندین بار گوش دهید")
            hints.append("یادداشت‌برداری همزمان با گوش دادن را تمرین کنید")
        elif score < 70:
            hints.append("روی کلمات کلیدی تمرکز کنید")
            hints.append("سرعت پخش را تنظیم کنید")
        else:
            hints.append("درک شنیداری خوبی دارید!")

        return hints

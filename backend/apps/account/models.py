from django.db import models
from django.contrib.auth.models import AbstractUser, PermissionsMixin

class CustomUser(AbstractUser, PermissionsMixin):

    # تعریف گروه‌های سنی
    AGE_GROUPS = (
        ('child', 'کودک'),
        ('teen', 'نوجوان'),
        ('adult', 'بزرگسال'),
    )
    # تعریف سطوح آموزشی
    LEVELS = (
        ('beginner', 'مبتدی'),
        ('intermediate', 'متوسط'),
        ('advanced', 'پیشرفته'),
    )
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=100, unique=True)
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    age_group = models.CharField(max_length=10, choices=AGE_GROUPS, blank=True, verbose_name='گروه سنی')
    level = models.CharField(max_length=20, choices=LEVELS, blank=True, verbose_name='سطح')
    age = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.age is not None:
            if self.age < 13:
                self.age_group = 'child'
            elif 13 <= self.age <= 18:
                self.age_group = 'teen'
            else:
                self.age_group = 'adult'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username

    class Meta:
        ordering = ['-created_at']


class SignupModel(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Signup for {self.user.username}"
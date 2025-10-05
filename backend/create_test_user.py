#!/usr/bin/env python
"""
Script to create a test user and enroll them in vocabulary course
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.account.models import CustomUser
from apps.course.models import CoursesModel, CourseEnrollment, PartsModel

def create_test_user():
    """Create a test user and enroll them"""

    print("👤 Creating test user...")

    # Create or get test user
    test_user, created = CustomUser.objects.get_or_create(
        email='test@example.com',
        defaults={
            'username': 'testuser',
            'first_name': 'Test',
            'last_name': 'User',
        }
    )

    if created:
        test_user.set_password('test123')
        test_user.save()
        print("✅ Created test user: test@example.com / test123")
    else:
        print("ℹ️  Test user already exists")

    # Find vocabulary course
    vocab_course = CoursesModel.objects.filter(
        status='published',
        title__icontains='vocabulary'
    ).first()

    if not vocab_course:
        vocab_courses = CoursesModel.objects.filter(status='published')
        if vocab_courses.exists():
            vocab_course = vocab_courses.first()
            print(f"ℹ️  Using course: {vocab_course.title}")
        else:
            print("❌ No published courses found. Run create_vocabulary_data.py first.")
            return False

    # Check enrollment
    enrollment, created = CourseEnrollment.objects.get_or_create(
        student=test_user,
        course=vocab_course,
        defaults={
            'status': 'active'
        }
    )

    if created:
        print("✅ Enrolled test user in vocabulary course")
    else:
        print("ℹ️  Test user already enrolled")

    # Get vocabulary parts
    vocab_parts = PartsModel.objects.filter(
        type_part='Vocabulary',
        lesson__course=vocab_course
    )

    if vocab_parts.exists():
        part = vocab_parts.first()
        print(f"📝 Vocabulary part ID: {part.id}")
        print(f"🎤 Access URL: /course/part/{part.id}/vocabulary/")
        print("\n🔐 Login credentials:")
        print("   Email: test@example.com")
        print("   Password: test123")
        print("\n🎯 Test the vocabulary learning system!")

        return part.id
    else:
        print("❌ No vocabulary parts found")
        return False

if __name__ == '__main__':
    try:
        part_id = create_test_user()
        if part_id:
            print(f"\n✅ Test setup completed! Part ID: {part_id}")
        else:
            print("\n❌ Test setup failed")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

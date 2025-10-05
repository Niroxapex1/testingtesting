#!/usr/bin/env python
"""
Script to verify that all database data is properly set up
"""

import os
import json
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import (
    CoursesModel, LessonsModel, PartsModel, TrainingsModel,
    CourseEnrollment, ProgressTracker
)
from apps.account.models import CustomUser

def check_database_setup():
    """Check all database components"""

    print("🔍 DATABASE VERIFICATION")
    print("=" * 40)

    # Check courses
    courses = list(CoursesModel.objects.all())
    print(f"📚 Courses: {len(courses)}")
    for course in courses:
        print(f"  ✅ {course.title} (Level: {course.level}, Status: {course.status})")

    # Check lessons
    lessons = list(LessonsModel.objects.all())
    print(f"\n📖 Lessons: {len(lessons)}")
    for lesson in lessons:
        print(f"  📚 {lesson.title} (Course: {lesson.course.title})")

    # Check parts
    parts = list(PartsModel.objects.all())
    print(f"\n🔧 Parts: {len(parts)}")
    for part in parts:
        print(f"  📄 {part.title} ({part.type_part}) - Lesson: {part.lesson.title}")

    # Check vocabulary parts specifically
    vocab_parts = list(PartsModel.objects.filter(type_part='Vocabulary'))
    print(f"\n🎤 Vocabulary Parts: {len(vocab_parts)}")
    for part in vocab_parts:
        trainings = list(TrainingsModel.objects.filter(part=part))
        print(f"  🎯 Part {part.id}: {len(trainings)} vocabulary items")
        for i, training in enumerate(trainings[:5]):  # Show first 5
            try:
                content = training.content if isinstance(training.content, dict) else json.loads(training.content or '{}')
                word = content.get('word', 'N/A')
                meaning = content.get('meaning', 'N/A')
                print(f"    {i+1}. {word} → {meaning}")
            except:
                print(f"    {i+1}. {training.title} (content parse error)")

        if len(trainings) > 5:
            print(f"    ... and {len(trainings) - 5} more words")

    # Check users
    users = list(CustomUser.objects.all())
    print(f"\n👥 Users: {len(users)}")

    # Check enrollments
    enrollments = list(CourseEnrollment.objects.all())
    print(f"\n🎓 Enrollments: {len(enrollments)}")

    # Check progress
    progress_entries = list(ProgressTracker.objects.all())
    print(f"\n📈 Progress Entries: {len(progress_entries)}")

    print("\n" + "=" * 40)
    print("✅ DATABASE VERIFICATION COMPLETE")

    # Summary
    has_course = len(courses) > 0
    has_lesson = len(lessons) > 0
    has_vocab_part = len(vocab_parts) > 0
    has_vocab_data = any(len(list(TrainingsModel.objects.filter(part=part))) > 0 for part in vocab_parts)

    if has_course and has_lesson and has_vocab_part and has_vocab_data:
        print("\n🎉 All core data is present! System should be functional.")
        print("🚀 Ready for vocabulary learning and AI pronunciation evaluation.")
        return True
    else:
        print("\n⚠️  Missing some required data:")
        if not has_course: print("  - No courses available")
        if not has_lesson: print("  - No lessons available")
        if not has_vocab_part: print("  - No vocabulary parts")
        if not has_vocab_data: print("  - No vocabulary training data")
        return False

if __name__ == '__main__':
    check_database_setup()

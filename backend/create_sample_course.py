#!/usr/bin/env python
"""
Script to create a sample published course for testing
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import CoursesModel, LessonsModel, PartsModel

def create_sample_course():
    """Create a sample published course with lessons and parts"""

    # # Check if we already have published courses
    # published_courses = CoursesModel.objects.filter(status='published')
    # if published_courses.exists():
    #     print("✅ Published courses already exist:")
    #     for course in published_courses:
    #         print(f"  - {course.title} (Level: {course.level})")
    #     return True

    print("📝 Creating sample published course...")

    # Create sample course (without poster image since it's now optional)
    course = CoursesModel.objects.create(
        title="English Basics Course",
        description="A comprehensive beginner-level English course covering vocabulary, grammar, and basic communication skills.",
        level="beginner",
        age_group="adults",
        is_free=True,
        status="published"
    )

    print(f"✅ Created course: {course.title}")

    # Create sample lessons
    lessons_data = [
        {
            'title': 'Introduction to English',
            'parts': [
                {
                    'title': 'Basic Greetings',
                    'type_part': 'Vocabulary',
                    'content': {
                        'vocabulary': [
                            {'word': 'Hello', 'meaning': 'سلام', 'example': 'Hello, how are you?'},
                            {'word': 'Goodbye', 'meaning': 'خداحافظ', 'example': 'Goodbye, see you later!'},
                            {'word': 'Thank you', 'meaning': 'ممنون', 'example': 'Thank you for your help.'}
                        ]
                    }
                },
                {
                    'title': 'Basic Grammar',
                    'type_part': 'Grammar',
                    'content': {
                        'concept': 'Present Simple Tense',
                        'explanation': 'We use present simple for habits and routines.',
                        'examples': ['I eat breakfast every day.', 'She works in an office.']
                    }
                }
            ]
        },
        {
            'title': 'Everyday Communication',
            'parts': [
                {
                    'title': 'At the Restaurant',
                    'type_part': 'Conversation',
                    'content': {
                        'dialogue': [
                            {'speaker': 'Waiter', 'text': 'What would you like to order?'},
                            {'speaker': 'Customer', 'text': 'I would like the pasta, please.'}
                        ]
                    }
                }
            ]
        }
    ]

    for lesson_data in lessons_data:
        # Create lesson
        lesson = LessonsModel.objects.create(
            course=course,
            title=lesson_data['title'],
            order=lessons_data.index(lesson_data)
        )

        # Create parts for this lesson
        for part_data in lesson_data['parts']:
            part = PartsModel.objects.create(
                lesson=lesson,
                title=part_data['title'],
                type_part=part_data['type_part'],
                content=part_data['content'],
                order=lesson_data['parts'].index(part_data)
            )
            print(f"  ✅ Created part: {part.title} ({part.type_part})")

    print("\n🎉 Sample course created successfully!")
    print(f"📖 Course: {course.title}")
    print(f"📚 Lessons created successfully")
    print("🌐 You can now access the course at: /courses/")
    return True

if __name__ == '__main__':
    try:
        success = create_sample_course()
        if success:
            print("\n✅ Course creation completed!")
        else:
            print("\n❌ Course creation failed!")
    except Exception as e:
        print(f"\n❌ Error creating course: {e}")
        sys.exit(1)

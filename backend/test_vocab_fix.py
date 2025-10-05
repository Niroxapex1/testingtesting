#!/usr/bin/env python
"""
Test script to verify vocabulary system fixes
"""
import os
import sys
import django
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from apps.course.models import PartsModel, TrainingsModel
from apps.ai.models import AiContentProcessor


def test_vocabulary_parsing():
    """Test vocabulary content parsing"""
    print("=== Testing Vocabulary Content Parsing ===")

    # Get vocabulary parts
    vocab_parts = PartsModel.objects.filter(type_part='Vocabulary')
    print(f"Found {vocab_parts.count()} vocabulary parts")

    for part in vocab_parts:
        print(f"\nTesting part: {part.title} (ID: {part.id})")

        # Get trainings for this part
        trainings = part.trainings.all().order_by('order')
        print(f"  Trainings count: {trainings.count()}")

        parsed_words = []
        for training in trainings:
            try:
                # Parse content (same logic as in view)
                if isinstance(training.content, str):
                    try:
                        training_content = json.loads(training.content)
                    except json.JSONDecodeError as e:
                        print(f"    ERROR: JSON parse error for training {training.id}: {e}")
                        continue
                else:
                    training_content = training.content or {}

                # Get vocabulary data with fallbacks
                vocab_item = {
                    'word': training.title,  # Title contains the word
                    'meaning': training_content.get('meaning', training_content.get('translation', 'معنی')),
                    'example': training_content.get('example', ''),
                    'pronunciation': training_content.get('pronunciation', ''),
                    'image_url': training.image.url if training.image else None,
                    'audio_url': training.voice.url if training.voice else None
                }
                parsed_words.append(vocab_item)
                print(f"    ✅ Training {training.id}: '{vocab_item['word']}' -> '{vocab_item['meaning']}'")

            except Exception as e:
                print(f"    ERROR: Failed to parse training {training.id}: {e}")
                print(f"        Content: {training.content[:200]}...")

        if len(parsed_words) == 0:
            print("    ⚠️  No valid vocabulary data found")
        else:
            print(f"    ✅ Successfully parsed {len(parsed_words)} vocabulary words")

        # Test the view
        test_view_access(part)


def test_view_access(part):
    """Test if the vocabulary view can be accessed without errors"""
    print(f"\nTesting view access for part {part.id}...")

    # Create test client
    client = Client()

    # Try to access the vocabulary view
    try:
        # We need to be logged in and enrolled
        # Let's try unauthenticated first to see what happens
        response = client.get(f'/course/part/{part.id}/vocabulary/', follow=False)
        print(f"  Unauthenticated access: {response.status_code}")

        if response.status_code == 302:
            print(f"  Redirected to: {response.url}")

        # Try with authenticated user (if exists)
        regular_users = User.objects.filter(is_superuser=False)
        if regular_users.exists():
            user = regular_users.first()
            client.force_login(user)
            response = client.get(f'/course/part/{part.id}/vocabulary/', follow=True)
            print(f"  Authenticated access: {response.status_code}")

            if response.status_code == 200:
                print("    ✅ View loaded successfully")
                if "vocabulary_words" in str(response.content):
                    print("    ✅ Template contains vocabulary_words variable")
                else:
                    print("    ⚠️  Template missing vocabulary_words variable")
            elif response.status_code == 403:
                print("    ℹ️  Access denied (not enrolled in course)")

    except Exception as e:
        print(f"    ERROR: View access test failed: {e}")


def test_ai_content_consistency():
    """Test AI content maker output format consistency"""
    print("\n=== Testing AI Content Consistency ===")

    from config.aiapi import analyze_vocabulary_content

    # Test with sample content
    test_content = """
    Here are some basic English words:
    Hello - سلام
    Goodbye - خداحافظ
    Thank you - ممنون
    Please - لطفا
    """

    try:
        ai_result = analyze_vocabulary_content(test_content)
        print(f"  AI function returned: {type(ai_result)} (length: {len(ai_result)})")

        # Try to parse as JSON
        try:
            parsed_result = json.loads(ai_result)
            print("    ✅ AI result is valid JSON")

            if 'vocabulary' in parsed_result:
                vocab_count = len(parsed_result['vocabulary'])
                print(f"    ✅ Found {vocab_count} vocabulary items")
                if vocab_count > 0:
                    print(f"      Sample: {parsed_result['vocabulary'][0]}")
            else:
                print("    ⚠️  No 'vocabulary' key in AI result")

        except json.JSONDecodeError as e:
            print(f"    ❌ AI result is not valid JSON: {e}")
            print(f"      Raw result: {ai_result[:200]}...")

    except Exception as e:
        print(f"    ERROR: AI function call failed: {e}")


def create_sample_vocab_part():
    """Create a sample vocabulary part if none exist"""
    print("\n=== Creating Sample Vocabulary Data ===")

    vocab_parts = PartsModel.objects.filter(type_part='Vocabulary')
    if vocab_parts.exists():
        print("  Sample vocabulary parts already exist")
        return

    # Create a basic lesson first if needed
    from apps.course.models import LessonsModel, CoursesModel

    courses = CoursesModel.objects.filter(status='published')
    if not courses.exists():
        print("  No published courses found - creating sample course first")
        from create_sample_course import create_sample_course
        create_sample_course()
        courses = CoursesModel.objects.filter(status='published')

    if not courses.exists():
        print("  Still no courses - cannot create vocabulary part")
        return

    course = courses.first()

    # Create or get first lesson
    lessons = LessonsModel.objects.filter(course=course)
    if not lessons.exists():
        lesson = LessonsModel.objects.create(
            course=course,
            title="Vocabulary Lesson",
            order=0
        )
    else:
        lesson = lessons.first()

    # Create vocabulary part if needed
    vocab_parts = PartsModel.objects.filter(lesson=lesson, type_part='Vocabulary')
    if not vocab_parts.exists():
        part = PartsModel.objects.create(
            lesson=lesson,
            title="Basic Vocabulary",
            type_part='Vocabulary',
            content={
                'vocabulary': [
                    {'word': 'Hello', 'meaning': 'سلام', 'example': 'Hello, how are you?'},
                    {'word': 'Goodbye', 'meaning': 'خداحافظ', 'example': 'Goodbye, see you later!'},
                    {'word': 'Thank you', 'meaning': 'ممنون', 'example': 'Thank you for your help.'}
                ]
            },
            order=0
        )

        print(f"  Created vocabulary part: {part.title}")

        # Create trainings for the part
        for idx, word_data in enumerate(part.content['vocabulary']):
            training_content = {
                'word': word_data['word'],
                'meaning': word_data['meaning'],
                'example': word_data.get('example', ''),
                'pronunciation': '',
            }

            TrainingsModel.objects.create(
                part=part,
                title=word_data['word'],
                order=idx,
                content=json.dumps(training_content)
            )

        print(f"  Created {len(part.content['vocabulary'])} trainings")
    else:
        print("  Vocabulary part already exists")


if __name__ == '__main__':
    print("🔍 Testing AiTeacher Vocabulary System Fixes\n")

    # Ensure we have sample data
    create_sample_vocab_part()

    # Test parsing
    test_vocabulary_parsing()

    # Test AI consistency
    test_ai_content_consistency()

    print("\n✅ Vocabulary fix testing completed!")

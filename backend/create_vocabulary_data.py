#!/usr/bin/env python
"""
Script to create proper vocabulary training data for testing
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import CoursesModel, LessonsModel, PartsModel, TrainingsModel

def create_vocabulary_data():
    """Create proper vocabulary training data"""

    print("🔍 Looking for existing vocabulary parts...")

    # Find vocabulary parts
    vocab_parts = PartsModel.objects.filter(type_part='Vocabulary')
    if not vocab_parts.exists():
        print("⚠️  No vocabulary parts found. Creating a sample vocabulary part...")

        # Check if we have a course
        course = CoursesModel.objects.filter(status='published').first()
        if not course:
            course = CoursesModel.objects.create(
                title="Vocabulary Learning Course",
                description="Learn English vocabulary with AI pronunciation evaluation",
                level="beginner",
                status="published",
                is_free=True
            )

        # Check if we have a lesson
        lesson = LessonsModel.objects.filter(course=course).first()
        if not lesson:
            lesson = LessonsModel.objects.create(
                course=course,
                title="Basic English Words",
                order=0
            )

        # Create vocabulary part
        part = PartsModel.objects.create(
            lesson=lesson,
            title="Essential English Vocabulary Practice",
            type_part='Vocabulary',
            content={
                'description': 'Practice pronunciation of essential English words',
                'target_audience': 'English learners with basic knowledge'
            },
            order=0
        )
        vocab_parts = [part]

    print(f"📚 Found {vocab_parts.count()} vocabulary parts")

    # Vocabulary data with real content
    vocabulary_list = [
        {
            'word': 'album',
            'meaning': 'آلبوم',
            'example': 'I bought a new album of my favorite band.',
            'pronunciation': '/ˈæl.bəm/',
        },
        {
            'word': 'am',
            'meaning': 'هستم',
            'example': 'I am happy today.',
            'pronunciation': '/æm/',
        },
        {
            'word': 'book',
            'meaning': 'کتاب',
            'example': 'She is reading a fascinating book.',
            'pronunciation': '/bʊk/',
        },
        {
            'word': 'bye',
            'meaning': 'خداحافظ',
            'example': 'Bye, see you later!',
            'pronunciation': '/baɪ/',
        },
        {
            'word': 'clock',
            'meaning': 'ساعت',
            'example': 'The clock on the wall is broken.',
            'pronunciation': '/klɒk/',
        },
        {
            'word': 'door',
            'meaning': 'در',
            'example': 'Please close the door.',
            'pronunciation': '/dɔːr/',
        },
        {
            'word': 'eraser',
            'meaning': 'پاک کن',
            'example': 'I need an eraser for my pencil.',
            'pronunciation': '/ɪˈreɪ.sər/',
        },
        {
            'word': 'fine',
            'meaning': 'خوب',
            'example': 'I am feeling fine today.',
            'pronunciation': '/faɪn/',
        },
        {
            'word': 'folder',
            'meaning': 'پوشه',
            'example': 'I put the documents in a folder.',
            'pronunciation': '/ˈfoʊl.dər/',
        },
        {
            'word': 'goodbye',
            'meaning': 'خداحافظی',
            'example': 'She waved goodbye at the station.',
            'pronunciation': '/ɡʊdˈbaɪ/',
        },
        {
            'word': 'guitar',
            'meaning': 'گیتار',
            'example': 'He plays the guitar beautifully.',
            'pronunciation': '/ɡɪˈtɑːr/',
        },
        {
            'word': 'hammer',
            'meaning': 'چکش',
            'example': 'He used a hammer to drive the nails.',
            'pronunciation': '/ˈhæm.ər/',
        },
        {
            'word': 'hello',
            'meaning': 'سلام',
            'example': 'Hello! How are you?',
            'pronunciation': '/həˈloʊ/',
        },
        {
            'word': 'hi',
            'meaning': 'سلام',
            'example': "Hi! It's nice to meet you.",
            'pronunciation': '/haɪ/',
        },
        {
            'word': 'How are you?',
            'meaning': 'چطوری؟',
            'example': 'How are you doing today?',
            'pronunciation': '/haʊ ɑːr juː/',
        }
    ]

    # Create trainings for each vocabulary part
    for part in vocab_parts:
        print(f"📝 Processing part {part.id}: {part.title}")

        # Delete existing trainings to avoid duplicates
        TrainingsModel.objects.filter(part=part).delete()

        # Create training for each vocabulary item
        for i, vocab_item in enumerate(vocabulary_list):
            training_content = {
                'word': vocab_item['word'],
                'meaning': vocab_item['meaning'],
                'example': vocab_item['example'],
                'pronunciation_guide': vocab_item['pronunciation']
            }

            training = TrainingsModel.objects.create(
                part=part,
                title=f"{vocab_item['word']}: {vocab_item['meaning']}",
                content=training_content,
                order=i
            )

            print(f"  ✅ Created training: {training.title}")

    print("\n🎉 Vocabulary data created successfully!")
    print(f"📖 Vocabulary items added: {len(vocabulary_list)}")
    print("🎤 Each word can now be practiced with AI pronunciation evaluation")

    return True

if __name__ == '__main__':
    try:
        success = create_vocabulary_data()
        if success:
            print("\n✅ Vocabulary data creation completed!")
        else:
            print("\n❌ Vocabulary data creation failed!")
    except Exception as e:
        print(f"\n❌ Error creating vocabulary data: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

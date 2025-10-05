#!/usr/bin/env python
import os
import sys
import django
import json

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import PartsModel, TrainingsModel, QuestionsModel

def check_grammar_data():
    print("🔍 CHECKING GRAMMAR DATA IN DATABASE")
    print("=" * 50)

    # Check for Grammar parts
    grammar_parts = PartsModel.objects.filter(type_part='Grammar')

    if grammar_parts.exists():
        print(f"✅ Found {grammar_parts.count()} Grammar part(s)")
        print()

        for i, part in enumerate(grammar_parts):
            print(f"📚 Part {i+1}: ID={part.id}, Title='{part.title}'")
            print(f"   Lesson: {part.lesson.title if hasattr(part, 'lesson') and part.lesson else 'None'}")

            # Check part.content (direct data)
            if hasattr(part, 'content') and part.content:
                print("   ✅ Has part.content:")
                if isinstance(part.content, dict):
                    print("   " + "\n   ".join([f"- {k}: {len(str(v))} chars" for k,v in part.content.items()]))
                else:
                    print(f"   - {type(part.content)}: {str(part.content)[:100]}...")
            else:
                print("   ❌ No part.content")
                print(f"   Content value: {getattr(part, 'content', 'None')}")

            # Check trainings
            trainings = part.trainings.all()
            print(f"   📝 Trainings count: {trainings.count()}")

            for j, training in enumerate(trainings):
                print(f"     ▶️ Training {j+1}: ID={training.id}, Title='{training.title}'")
                if hasattr(training, 'content') and training.content:
                    print("       ✅ Has training content:")
                    print(f"       - Type: {type(training.content)}")
                    print(f"       - Length: {len(str(training.content))}")
                    if isinstance(training.content, str):
                        print(f"       - Preview: '{training.content[:150]}...'")
                else:
                    print("       ❌ No training content")
                    print(f"       Content value: {getattr(training, 'content', 'None')}")

            # Check questions
            questions = QuestionsModel.objects.filter(part=part)
            print(f"   ❓ Questions count: {questions.count()}")

            for k, question in enumerate(questions):
                print(f"     ❓ Question {k+1}: '{question.question_text[:50]}...'")
                if hasattr(question, 'answer') and question.answer:
                    print(f"       Answer: '{question.answer[:30]}...'")

            print()

    else:
        print("❌ No Grammar parts found in database")
        print("\n📋 Checking all part types available:")
        all_types = PartsModel.objects.values_list('type_part', flat=True).distinct()
        for part_type in all_types:
            count = PartsModel.objects.filter(type_part=part_type).count()
            print(f"   - {part_type}: {count} parts")

    print("\n🎯 SUMMARY:")
    print("- Grammar parts:", grammar_parts.count())
    if grammar_parts:
        print("- Trainings total:", sum([p.trainings.count() for p in grammar_parts]))
        print("- Questions total:", sum([QuestionsModel.objects.filter(part=p).count() for p in grammar_parts]))

    print("\n✅ Database check complete!")

if __name__ == '__main__':
    check_grammar_data()

#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import PartsModel
from config.aiapi import analyze_grammar_content

print("Checking Grammar Data in Database...")
print("=" * 50)

# Check for Grammar parts
grammar_parts = PartsModel.objects.filter(type_part='Grammar')
print(f"Found {grammar_parts.count()} Grammar parts\n")

for i, part in enumerate(grammar_parts[:5]):  # Limit to first 5
    print(f"Part {i+1}: ID={part.id}, Title='{part.title}', Content keys={list(part.content.keys()) if isinstance(part.content, dict) else 'Not dict'}")

    # Check trainings
    trainings = part.trainings.all()
    print(f"  Trainings: {trainings.count()}")

    for training in trainings[:3]:  # Show first 3 trainings
        content_sample = str(training.content)[:200] + "..." if len(str(training.content)) > 200 else str(training.content)
        print(f"    Training {training.id}: title='{training.title}', content='{content_sample}'")
        print(f"    Files: image={bool(training.image)}, voice={bool(training.voice)}")

    print()

print("-" * 30)
print("Testing AI Grammar Function...")

# Test the AI function
test_content = """Grammar Rule: Present Continuous Tense

Structure: Subject + am/are/is + verb-ing

Examples:
I am studying English now.
She is writing a letter.
They are playing football.

Common Mistakes:
- Forgetting auxiliary verbs (I eating instead of I am eating)
- Wrong verb forms (I am eat instead of I am eating)
- Using present continuous for habits (I am liking instead of I like)"""

try:
    result = analyze_grammar_content(test_content)
    print("AI Function Result:")
    print(f"  Type: {type(result)}")
    if isinstance(result, dict):
        print(f"  Keys: {list(result.keys())}")

        trainings = result.get('trainings', [])
        questions = result.get('questions', [])

        print(f"  Trainings: {len(trainings)}")
        if trainings:
            print(f"    Sample training keys: {list(trainings[0].keys()) if isinstance(trainings[0], dict) else 'Not dict'}")

        print(f"  Questions: {len(questions)}")
        if questions:
            print(f"    Sample question keys: {list(questions[0].keys()) if isinstance(questions[0], dict) else 'Not dict'}")

except Exception as e:
    print(f"AI Function Error: {e}")
    import traceback
    traceback.print_exc()

print("\nScript completed.")

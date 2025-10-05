#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import PartsModel

print("=== DEBUG GRAMMAR DATA ===")

# Check for Grammar parts
grammar_parts = PartsModel.objects.filter(type_part='Grammar')
print(f"Found {grammar_parts.count()} Grammar parts")

for i, part in enumerate(grammar_parts[:3]):  # Limit to first 3
    print(f"\nPart {i+1}: ID={part.id}, Title='{part.title}'")

    if part.content:
        print(f"Content type: {type(part.content)}")
        print(f"Content preview: {str(part.content)[:500]}...")
        if isinstance(part.content, dict):
            print(f"Content keys: {list(part.content.keys())}")
    else:
        print("No content in part.content")
        continue

    # Check trainings
    trainings = part.trainings.all()
    print(f"Trainings count: {trainings.count()}")

    for j, training in enumerate(trainings[:2]):  # Show first 2 trainings
        print(f"  Training {j+1}: ID={training.id}, title='{training.title}'")
        if training.content:
            content_preview = str(training.content)[:200] + "..." if len(str(training.content)) > 200 else str(training.content)
        print(f"    Content: {content_preview}")
        print(f"    Files: image={bool(training.image)}, voice={bool(training.voice)}")

print("\n=== END DEBUG ===")

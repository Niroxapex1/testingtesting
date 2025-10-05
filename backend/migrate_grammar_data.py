#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import PartsModel, TrainingsModel
import json

print("=== MIGRATING GRAMMAR DATA FROM TRAININGS TO PART.CONTENT ===")

# Find Grammar parts
grammar_parts = PartsModel.objects.filter(type_part='Grammar')

if not grammar_parts.exists():
    print("No Grammar parts found")
    sys.exit(0)

for part in grammar_parts:
    print(f"\nProcessing Part ID {part.id}: {part.title}")

    # Get all trainings for this part
    trainings = part.trainings.all().order_by('order')

    if not trainings.exists():
        print(f"No trainings found for part {part.id}")
        continue

    # Transform training data to the expected grammar structure
    grammar_rules = []

    for training in trainings:
        if training.content:
            try:
                # Parse the training content (it's stored as JSON strings)
                training_content = json.loads(training.content)
                print(f"  Converting training {training.id}: {training_content.get('concept', 'Unknown')}")

                # Transform to grammar lesson format
                grammar_lesson = {
                    'id': f"rule_{training.id}",
                    'concept': training_content.get('concept', training_content.get('title', 'درس گرامر')),
                    'explanation': training_content.get('explanation', training_content.get('content', '')),
                    'examples': training_content.get('examples', []),
                    'common_mistakes': training_content.get('common_mistakes', []),
                    'questions': [],  # Will be populated by AI Content Maker
                    'completed': False
                }

                grammar_rules.append(grammar_lesson)

            except json.JSONDecodeError as e:
                print(f"  Error parsing training {training.id}: {e}")
                continue
            except Exception as e:
                print(f"  Unexpected error with training {training.id}: {e}")
                continue

    # Store in part.content
    part.content = {
        'rules': grammar_rules
    }
    part.save()

    print(f"  ✓ Migrated {len(grammar_rules)} grammar rules to part.content")

print("\n=== MIGRATION COMPLETE ===")

# Show sample of migrated data
for part in grammar_parts:
    print(f"\nFinal Part {part.id} content structure:")
    if part.content and isinstance(part.content, dict):
        rules = part.content.get('rules', [])
        print(f"  Rules count: {len(rules)}")
        if rules and len(rules) > 0:
            print(f"  Sample rule: {rules[0].get('concept', 'Unknown')}")

print("\nMigration script completed successfully!")

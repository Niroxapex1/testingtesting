#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.views import GrammarPracticeView
from apps.course.models import PartsModel
import json

print("=== TESTING GRAMMAR VIEW ===")

# Get a grammar part
grammar_part = PartsModel.objects.filter(type_part='Grammar').first()
if not grammar_part:
    print("No Grammar part found!")
    sys.exit(1)

print(f"Testing part {grammar_part.id}: {grammar_part.title}")

# Test the _analyze_grammar_materials_with_ai method
view = GrammarPracticeView()
view.part_id = grammar_part.id

# Check if part.content already has trainings format
if hasattr(grammar_part, 'content') and isinstance(grammar_part.content, dict):
    content_keys = list(grammar_part.content.keys())
    print(f"Part content keys: {content_keys}")

    if 'rules' in grammar_part.content:
        print("❌ Still using old 'rules' format - transformation needed")
        print(f"Rules count: {len(grammar_part.content['rules'])}")
    elif 'trainings' in grammar_part.content:
        print("✅ Already transformed to 'trainings' format")
        print(f"Trainings count: {len(grammar_part.content['trainings'])}")

        trainings = grammar_part.content['trainings']
        if trainings:
            print("Sample training 0:")
            sample = trainings[0]
            print(f"  Keys: {list(sample.keys())}")
            print(f"  Concept: {sample.get('concept', 'MISSING')[:50]}...")
            print(f"  Has explanation: {bool(sample.get('explanation'))}")
            print(f"  Examples count: {len(sample.get('examples', []))}")
            print(f"  Files keys: {list(sample.get('files', {}).keys()) if sample.get('files') else 'MISSING'}")
            print(f"  Metadata keys: {list(sample.get('metadata', {}).keys()) if sample.get('metadata') else 'MISSING'}")
    else:
        print("❌ Unknown format")

# Test view data processing
try:
    grammar_data = view._analyze_grammar_materials_with_ai(grammar_part)
    print(f"\nView data processing: {len(grammar_data)} lessons returned")
    if grammar_data:
        print(f"Sample lesson keys: {list(grammar_data[0].keys()) if isinstance(grammar_data[0], dict) else 'Not dict'}")
except Exception as e:
    print(f"View processing error: {e}")

print("\n=== VIEW METHOD COMPLETE ===")

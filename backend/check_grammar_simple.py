#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import PartsModel

print("Checking Grammar Data in Database...")
print("=" * 30)

# Check for Grammar parts
grammar_parts = PartsModel.objects.filter(type_part='Grammar')

if grammar_parts.exists():
    print(f"Found {grammar_parts.count()} Grammar part(s)")
    for i, part in enumerate(grammar_parts):
        print(f"\nPart {i+1}: ID={part.id}, Title='{part.title}'")
        if part.content:
            print(f"Content keys: {list(part.content.keys()) if isinstance(part.content, dict) else 'Not dict'}")
            print("Content preview:")
            import json
            print(json.dumps(part.content, indent=2, ensure_ascii=False)[:1000] + "...")
        else:
            print("No content in part.content")
else:
    print("No Grammar parts found in database")

print("\nDone.")

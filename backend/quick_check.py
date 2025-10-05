#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from apps.course.models import *

# Quick check to see if we have the core data
courses = CoursesModel.objects.filter(status='published')
parts = PartsModel.objects.filter(type_part='Vocabulary')
trainings = TrainingsModel.objects.all()

print('Courses:', courses.count())
print('Vocabulary parts:', parts.count())
print('Total trainings:', trainings.count())

if parts.exists():
    part = parts.first()
    part_trainings = TrainingsModel.objects.filter(part=part)
    print(f'Vocab part {part.id} has {part_trainings.count()} trainings')
    if part_trainings.exists():
        training = part_trainings.first()
        print(f'First training: {training.title}')
        content = training.content
        if isinstance(content, dict):
            print(f'Content keys: {list(content.keys())}')
            if 'word' in content:
                print(f'Word: {content["word"]} -> {content.get("meaning", "?")}')
                print('✅ Real vocabulary data found!')

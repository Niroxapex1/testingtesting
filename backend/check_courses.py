#!/usr/bin/env python
"""
Script to check course status in database
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import CoursesModel

def check_courses():
    """Check all courses and their status"""
    print("🔍 Checking Courses in Database")
    print("=" * 50)

    total_courses = CoursesModel.objects.count()
    print(f"Total courses: {total_courses}")

    published_courses = CoursesModel.objects.filter(status='published').count()
    print(f"Published courses: {published_courses}")

    draft_courses = CoursesModel.objects.filter(status='draft').count()
    print(f"Draft courses: {draft_courses}")

    print("\n📋 Course Details:")
    print("-" * 30)

    for course in CoursesModel.objects.all():
        print(f"📖 Title: {course.title}")
        print(f"   Status: {course.status}")
        print(f"   Level: {course.level}")
        print(f"   Is Free: {course.is_free}")
        print(f"   Created: {course.created_at}")
        print()

    if total_courses == 0:
        print("❌ No courses found! You need to create some courses first.")
        print("💡 Go to Django admin (/admin/) and create a course with status='published'")
    elif published_courses == 0:
        print("❌ No published courses found!")
        print("💡 Update your courses to status='published' in Django admin")
    else:
        print(f"✅ Found {published_courses} published courses")

if __name__ == '__main__':
    check_courses()

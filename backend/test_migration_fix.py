#!/usr/bin/env python
"""
Test script to verify the database migration fix
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

def test_database_schema():
    """Test that the database schema is correct"""
    print("🔍 Testing Database Schema")
    print("=" * 50)

    try:
        from apps.course.models import CoursesModel

        # Check that user field is removed
        if hasattr(CoursesModel, 'user'):
            print("❌ 'user' field still exists in CoursesModel")
            return False
        else:
            print("✅ 'user' field successfully removed from CoursesModel")

        # Check that new fields exist
        required_fields = ['level', 'age_group', 'title', 'description', 'status']
        for field_name in required_fields:
            if hasattr(CoursesModel, field_name):
                field = CoursesModel._meta.get_field(field_name)
                print(f"✅ Field '{field_name}' exists: {field}")
            else:
                print(f"❌ Field '{field_name}' does NOT exist")
                return False

        print("\n✅ All database schema tests PASSED!")
        return True

    except Exception as e:
        print(f"❌ Error testing database schema: {e}")
        return False

def test_course_creation():
    """Test that courses can be created without user field"""
    print("\n🔍 Testing Course Creation")
    print("=" * 50)

    try:
        from apps.course.models import CoursesModel

        # Try to create a course without user field
        course = CoursesModel.objects.create(
            title="Test Course",
            description="Test Description",
            level="beginner",
            age_group="adults",
            status="draft",
            is_free=True,
            price=0.00,
            currency="USD"
        )

        print("✅ Course created successfully without user field")

        # Verify the course was saved correctly
        course.refresh_from_db()
        if course.title == "Test Course":
            print("✅ Course data saved correctly")
        else:
            print("❌ Course data not saved correctly")
            return False

        # Clean up
        course.delete()
        print("✅ Test course cleaned up")

        return True

    except Exception as e:
        print(f"❌ Error creating course: {e}")
        return False

def test_admin_configuration():
    """Test that admin configuration works"""
    print("\n🔍 Testing Admin Configuration")
    print("=" * 50)

    try:
        from apps.course.admin import CoursesAdmin
        from apps.course.models import CoursesModel

        # Check list_display fields
        list_display = CoursesAdmin.list_display
        print(f"✅ Admin list_display: {list_display}")

        # Verify all fields exist
        for field_name in list_display:
            if hasattr(CoursesModel, field_name):
                print(f"✅ Admin field '{field_name}' exists in model")
            else:
                print(f"❌ Admin field '{field_name}' does NOT exist in model")
                return False

        # Check list_filter fields
        list_filter = CoursesAdmin.list_filter
        print(f"✅ Admin list_filter: {list_filter}")

        for field_name in list_filter:
            if hasattr(CoursesModel, field_name):
                print(f"✅ Admin filter '{field_name}' exists in model")
            else:
                print(f"❌ Admin filter '{field_name}' does NOT exist in model")
                return False

        return True

    except Exception as e:
        print(f"❌ Error testing admin configuration: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Database Migration Fix")
    print("=" * 50)

    results = []

    # Test 1: Database schema
    results.append(test_database_schema())

    # Test 2: Course creation
    results.append(test_course_creation())

    # Test 3: Admin configuration
    results.append(test_admin_configuration())

    print("\n" + "=" * 50)
    print("📊 Test Results:")

    if all(results):
        print("🎉 All tests PASSED! Database migration is fixed.")
        print("\n✅ You can now:")
        print("   - Create courses in Django admin")
        print("   - Run Django server without errors")
        print("   - Use the admin panel normally")
        return True
    else:
        print("❌ Some tests FAILED. Please check the issues above.")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

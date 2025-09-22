#!/usr/bin/env python
"""
Test script to verify the admin configuration fix
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

def test_admin_configuration():
    """Test that admin configuration works without errors"""
    print("🔍 Testing Admin Configuration Fix")
    print("=" * 50)

    try:
        from apps.course.admin import CoursesAdmin
        from apps.course.models import CoursesModel

        print("✅ CoursesAdmin imported successfully")

        # Check if list_display fields exist
        list_display_fields = CoursesAdmin.list_display
        print(f"✅ list_display fields: {list_display_fields}")

        # Verify each field exists in the model
        for field_name in list_display_fields:
            if hasattr(CoursesModel, field_name):
                print(f"✅ Field '{field_name}' exists in CoursesModel")
            else:
                print(f"❌ Field '{field_name}' does NOT exist in CoursesModel")
                return False

        # Check list_filter fields
        list_filter_fields = CoursesAdmin.list_filter
        print(f"✅ list_filter fields: {list_filter_fields}")

        for field_name in list_filter_fields:
            if hasattr(CoursesModel, field_name):
                print(f"✅ Filter field '{field_name}' exists in CoursesModel")
            else:
                print(f"❌ Filter field '{field_name}' does NOT exist in CoursesModel")
                return False

        print("\n✅ All admin configuration tests PASSED!")
        return True

    except Exception as e:
        print(f"❌ Error testing admin configuration: {e}")
        return False

def test_model_fields():
    """Test that CoursesModel has the correct fields"""
    print("\n🔍 Testing CoursesModel Fields")
    print("=" * 50)

    try:
        from apps.course.models import CoursesModel

        # Fields that should exist
        required_fields = [
            'title', 'description', 'poster', 'level', 'age_group',
            'is_free', 'price', 'currency', 'status', 'created_at', 'updated_at'
        ]

        # Fields that should NOT exist (removed)
        removed_fields = ['user']

        print("✅ Testing required fields:")
        for field_name in required_fields:
            if hasattr(CoursesModel, field_name):
                field = CoursesModel._meta.get_field(field_name)
                print(f"✅ Field '{field_name}' exists: {field}")
            else:
                print(f"❌ Field '{field_name}' does NOT exist")
                return False

        print("\n✅ Testing removed fields:")
        for field_name in removed_fields:
            if hasattr(CoursesModel, field_name):
                print(f"❌ Field '{field_name}' should NOT exist but does")
                return False
            else:
                print(f"✅ Field '{field_name}' correctly removed")

        print("\n✅ All model field tests PASSED!")
        return True

    except Exception as e:
        print(f"❌ Error testing model fields: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Admin Configuration Fix")
    print("=" * 50)

    results = []

    # Test 1: Admin configuration
    results.append(test_admin_configuration())

    # Test 2: Model fields
    results.append(test_model_fields())

    print("\n" + "=" * 50)
    print("📊 Test Results:")

    if all(results):
        print("🎉 All tests PASSED! Admin configuration is fixed.")
        return True
    else:
        print("❌ Some tests FAILED. Please check the issues above.")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

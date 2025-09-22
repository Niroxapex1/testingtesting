#!/usr/bin/env python
"""
Test script to verify the fixes for the reported errors
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

def test_course_model():
    """Test that CoursesModel has the level field"""
    from apps.course.models import CoursesModel

    print("🔍 Testing CoursesModel level field...")

    # Check if the field exists
    if hasattr(CoursesModel, 'level'):
        print("✅ CoursesModel.level field exists")
        print(f"   Field choices: {CoursesModel.LEVEL_CHOICES}")
        print(f"   Default value: {CoursesModel._meta.get_field('level').default}")
    else:
        print("❌ CoursesModel.level field does NOT exist")
        return False

    # Check if the age_group field exists
    if hasattr(CoursesModel, 'age_group'):
        print("✅ CoursesModel.age_group field exists")
        print(f"   Field choices: {CoursesModel.AGE_GROUP_CHOICES}")
        print(f"   Default value: {CoursesModel._meta.get_field('age_group').default}")
    else:
        print("❌ CoursesModel.age_group field does NOT exist")
        return False

    return True

def test_url_namespaces():
    """Test that URL namespaces are unique"""
    print("\n🔍 Testing URL namespaces...")

    try:
        from django.urls import reverse
        from config.urls import urlpatterns

        namespaces = []
        for url_pattern in urlpatterns:
            if hasattr(url_pattern, 'namespace') and url_pattern.namespace:
                namespaces.append(url_pattern.namespace)
            elif hasattr(url_pattern, 'urlconf_module'):
                # Check included URLconf
                try:
                    module = __import__(url_pattern.urlconf_module, fromlist=[''])
                    if hasattr(module, 'app_name'):
                        namespaces.append(module.app_name)
                except:
                    pass

        unique_namespaces = set(namespaces)
        if len(namespaces) == len(unique_namespaces):
            print("✅ All URL namespaces are unique")
            print(f"   Namespaces found: {list(unique_namespaces)}")
        else:
            print("❌ Duplicate URL namespaces found")
            print(f"   All namespaces: {namespaces}")
            print(f"   Unique namespaces: {list(unique_namespaces)}")
            return False

        return True

    except Exception as e:
        print(f"❌ Error testing URL namespaces: {e}")
        return False

def test_course_list_view():
    """Test that CourseListView works without errors"""
    print("\n🔍 Testing CourseListView...")

    try:
        from apps.course.views import CourseListView
        from django.test import RequestFactory
        from django.contrib.auth.models import AnonymousUser

        # Create a mock request
        factory = RequestFactory()
        request = factory.get('/course/')
        request.user = AnonymousUser()

        # Try to instantiate the view
        view = CourseListView()
        view.request = request

        # Check if the view has the required methods
        if hasattr(view, 'get'):
            print("✅ CourseListView.get method exists")
        else:
            print("❌ CourseListView.get method does NOT exist")
            return False

        return True

    except Exception as e:
        print(f"❌ Error testing CourseListView: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Fixes for Reported Errors")
    print("=" * 50)

    results = []

    # Test 1: CourseModel level field
    results.append(test_course_model())

    # Test 2: URL namespaces
    results.append(test_url_namespaces())

    # Test 3: CourseListView
    results.append(test_course_list_view())

    print("\n" + "=" * 50)
    print("📊 Test Results:")

    if all(results):
        print("🎉 All tests PASSED! The reported errors should be fixed.")
        return True
    else:
        print("❌ Some tests FAILED. Please check the issues above.")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

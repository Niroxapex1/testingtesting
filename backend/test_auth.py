# Test script for authentication system

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import authenticate
from apps.account.models import CustomUser

def test_authentication():
    """Test the authentication system"""

    print("🔍 Testing Authentication System")
    print("=" * 50)

    # Test 1: Check if we can create a user
    print("\n1. Testing user creation...")
    try:
        # Create a test user
        test_user = CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            phone_number='09123456789',
            age=25
        )
        print("✅ User created successfully")

        # Test 2: Test authentication with different identifiers
        print("\n2. Testing authentication...")

        # Test with username
        user = authenticate(username='testuser', password='testpass123')
        if user:
            print("✅ Authentication with username: SUCCESS")
        else:
            print("❌ Authentication with username: FAILED")

        # Test with email
        user = authenticate(username='test@example.com', password='testpass123')
        if user:
            print("✅ Authentication with email: SUCCESS")
        else:
            print("❌ Authentication with email: FAILED")

        # Test with phone
        user = authenticate(username='09123456789', password='testpass123')
        if user:
            print("✅ Authentication with phone: SUCCESS")
        else:
            print("❌ Authentication with phone: FAILED")

        # Test 3: Test form validation
        print("\n3. Testing form validation...")
        from apps.account.forms import SignUpForm, SignInForm

        # Test signup form
        signup_form_data = {
            'username': 'newuser',
            'first_name': 'New',
            'last_name': 'User',
            'email': 'new@example.com',
            'phone_number': '09987654321',
            'age': 30,
            'password1': 'newpass123',
            'password2': 'newpass123'
        }

        signup_form = SignUpForm(data=signup_form_data)
        if signup_form.is_valid():
            print("✅ Signup form validation: SUCCESS")
        else:
            print("❌ Signup form validation: FAILED")
            print(f"   Errors: {signup_form.errors}")

        # Test signin form
        signin_form_data = {
            'identifier': 'testuser',
            'password': 'testpass123'
        }

        signin_form = SignInForm(data=signin_form_data)
        if signin_form.is_valid():
            print("✅ Signin form validation: SUCCESS")
        else:
            print("❌ Signin form validation: FAILED")
            print(f"   Errors: {signin_form.errors}")

        # Cleanup
        print("\n4. Cleaning up test data...")
        test_user.delete()
        print("✅ Test data cleaned up")

    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        return False

    print("\n" + "=" * 50)
    print("🎉 Authentication system test completed!")
    return True

if __name__ == '__main__':
    test_authentication()

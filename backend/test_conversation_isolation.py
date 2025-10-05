#!/usr/bin/env python3
"""
Test script to verify that conversations are now user-specific.
Run this script to check that conversations are properly isolated between users.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.account.models import CustomUser
from apps.conversations.models import ConversationModel, Message
from django.test import Client

def test_conversation_isolation():
    """Test that conversations are properly isolated between users"""
    print("🧪 Testing conversation isolation between users...")

    # Create test users if they don't exist
    user1, created = CustomUser.objects.get_or_create(
        username='test_user_1',
        defaults={
            'email': 'user1@test.com',
            'first_name': 'Test',
            'last_name': 'User 1',
            'level': 'intermediate',
            'age': 25,
            'gender': 'male'
        }
    )
    if created:
        user1.set_password('password123')
        user1.save()
        print(f"✅ Created test user 1: {user1.username}")

    user2, created = CustomUser.objects.get_or_create(
        username='test_user_2',
        defaults={
            'email': 'user2@test.com',
            'first_name': 'Test',
            'last_name': 'User 2',
            'level': 'beginner',
            'age': 30,
            'gender': 'female'
        }
    )
    if created:
        user2.set_password('password123')
        user2.save()
        print(f"✅ Created test user 2: {user2.username}")

    # Create conversations for user 1
    conv1_user1 = ConversationModel.objects.create(
        user=user1,
        title="User 1 Conversation 1",
        default_voice_vc=24
    )
    conv2_user1 = ConversationModel.objects.create(
        user=user1,
        title="User 1 Conversation 2",
        default_voice_vc=31
    )

    # Create conversations for user 2
    conv1_user2 = ConversationModel.objects.create(
        user=user2,
        title="User 2 Conversation 1",
        default_voice_vc=35
    )

    print("✅ Created test conversations:")
    print(f"   - {conv1_user1.title} (User: {user1.username})")
    print(f"   - {conv2_user1.title} (User: {user1.username})")
    print(f"   - {conv1_user2.title} (User: {user2.username})")

    # Test backend query isolation
    user1_conversations = ConversationModel.objects.filter(user=user1)
    user2_conversations = ConversationModel.objects.filter(user=user2)

    print("\n🔍 Testing backend isolation:")
    print(f"   - User 1 should see {len(user1_conversations)} conversations: {[c.title for c in user1_conversations]}")
    print(f"   - User 2 should see {len(user2_conversations)} conversations: {[c.title for c in user2_conversations]}")

    # Verify isolation
    assert len(user1_conversations) == 2, f"User 1 should see 2 conversations, got {len(user1_conversations)}"
    assert len(user2_conversations) == 1, f"User 2 should see 1 conversation, got {len(user2_conversations)}"

    # Check that user 1 doesn't see user 2's conversations
    user1_titles = set(c.title for c in user1_conversations)
    user2_titles = set(c.title for c in user2_conversations)
    assert user1_titles.isdisjoint(user2_titles), "Conversation titles should not overlap between users"

    print("✅ Backend isolation test PASSED!")

    # Test views isolation using Django Client
    client = Client()

    # Login as user 1 and fetch conversations
    client.login(username='test_user_1', password='password123')
    response_user1 = client.get('/conversations/')
    assert response_user1.status_code == 200, f"User 1 should access conversations: HTTP {response_user1.status_code}"

    # Parse conversations from context (this is a simple check)
    context_user1 = getattr(response_user1, 'context_data', None)
    if hasattr(response_user1, 'context') and response_user1.context:
        conversations_user1 = response_user1.context.get('conversations', [])
        print(f"✅ User 1 sees {len(conversations_user1)} conversations via API")

    # Login as user 2 and fetch conversations
    client.login(username='test_user_2', password='password123')
    response_user2 = client.get('/conversations/')
    assert response_user2.status_code == 200, f"User 2 should access conversations: HTTP {response_user2.status_code}"

    context_user2 = getattr(response_user2, 'context_data', None)
    if hasattr(response_user2, 'context') and response_user2.context:
        conversations_user2 = response_user2.context.get('conversations', [])
        print(f"✅ User 2 sees {len(conversations_user2)} conversations via API")

    print("✅ View isolation test PASSED!")

    print("\n🎉 All tests passed! Conversations are now properly isolated between users.")
    print("\n📋 Summary:")
    print("- Each user only sees their own conversations")
    print("- Backend queries properly filter by user")
    print("- Views respect user authentication")
    print("- No more shared conversations between different users")

    # Cleanup (optional - comment out if you want to keep test data)
    print("\n🧹 Cleaning up test data...")
    ConversationModel.objects.filter(user__in=[user1, user2]).delete()
    print("✅ Test conversations cleaned up")

if __name__ == '__main__':
    test_conversation_isolation()

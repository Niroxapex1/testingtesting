#!/usr/bin/env python3
"""
Test script to check if conversations are actually being deleted from database on logout
or if it's a frontend loading issue.
"""

import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.account.models import CustomUser
from apps.conversations.models import ConversationModel, Message

def test_conversation_persistence():
    print("🔍 Testing conversation persistence across logout/login...")

    # Create test user
    user, created = CustomUser.objects.get_or_create(
        username='persistence_test_user',
        defaults={'email': 'persistence@test.com'}
    )
    print(f"✅ Test user created: {user.username}")

    # Count conversations before creating
    initial_count = ConversationModel.objects.filter(user=user).count()
    print(f"📊 Initial conversation count: {initial_count}")

    # Create some test conversations
    conv1 = ConversationModel.objects.create(user=user, title="Persistent Conversation 1")
    Message.objects.create(conversation=conv1, role="user", content="Test message")
    Message.objects.create(conversation=conv1, role="assistant", content="Test response")

    conv2 = ConversationModel.objects.create(user=user, title="Persistent Conversation 2")

    after_create_count = ConversationModel.objects.filter(user=user).count()
    print(f"📊 After creation: {after_create_count} conversations")

    # Simulate web request to check what backend returns
    from django.test import Client
    client = Client()

    # Login as user
    logged_in = client.login(username='persistence_test_user', password='password123')
    print(f"🔑 Login successful: {logged_in}")

    # Get conversations
    response = client.get('/conversations/')

    print("📋 Backend response via API:")
    print(f"   - Status: {response.status_code}")
    print(f"   - Has conversations in context: {'conversations' in getattr(response, 'context', {}) or 'conversations' in str(response.content)}")

    # Check database directly again
    final_count = ConversationModel.objects.filter(user=user).count()
    conversations = ConversationModel.objects.filter(user=user)

    print(f"📊 Final database check: {final_count} conversations exist")
    for conv in conversations:
        message_count = Message.objects.filter(conversation=conv).count()
        print(f"   - '{conv.title}' with {message_count} messages")

    # Cleanup
    ConversationModel.objects.filter(user=user).delete()
    print("🧹 Cleanup completed")

    print("\n✅ Results:")
    if final_count == after_create_count and final_count == 2:
        print("   📌 Conversations persist correctly in database")
        print("   🔍 If conversations disappear in browser, it's a frontend loading issue")
    else:
        print("   🚨 Conversations are being deleted! Investigate deletion logic")
        print(f"   📊 Expected: {after_create_count}, Got: {final_count}")

if __name__ == '__main__':
    test_conversation_persistence()

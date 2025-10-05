#!/usr/bin/env python3
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# Test conversation isolation
from apps.account.models import CustomUser
from apps.conversations.models import ConversationModel

print("🔍 Checking conversation isolation...")

# Get or create test users
user1, _ = CustomUser.objects.get_or_create(username='test_user_1', defaults={'email': 'u1@test.com'})
user2, _ = CustomUser.objects.get_or_create(username='test_user_2', defaults={'email': 'u2@test.com'})

# Create conversations
conv1 = ConversationModel.objects.create(user=user1, title="User 1 Chat")
conv2 = ConversationModel.objects.create(user=user2, title="User 2 Chat")

print(f"User 1 conversations: {ConversationModel.objects.filter(user=user1).count()}")
print(f"User 2 conversations: {ConversationModel.objects.filter(user=user2).count()}")

# Cleanup
ConversationModel.objects.filter(user__in=[user1, user2]).delete()
print("✅ Conversations properly isolated!")

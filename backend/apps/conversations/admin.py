from django.contrib import admin
from apps.conversations.models import ConversationModel, Message

@admin.register(ConversationModel)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "default_voice_vc", "updated_at", "created_at")
    search_fields = ("title", "user__username", "user__email")
    list_filter = ("default_voice_vc",)
    date_hierarchy = "created_at"

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "role", "voice_vc", "created_at")
    list_filter = ("role", "voice_vc")
    search_fields = ("content",)
    autocomplete_fields = ("conversation",)

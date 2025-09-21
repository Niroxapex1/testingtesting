from django.conf import settings
from django.db import models
from django.utils import timezone

VOICE_CHOICES = (
    (24, "en_24"),
    (31, "en_31"),
    (35, "en_35"),
    (38, "en_38"),
)

class ConversationModel(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    title = models.CharField(max_length=200, blank=True, default="")
    default_voice_vc = models.PositiveSmallIntegerField(choices=VOICE_CHOICES, default=24)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)

    def __str__(self):
        return (self.title or f"Conversation #{self.pk}") + f" — {self.user}"

    @property
    def last_message(self):
        return self.messages.order_by("-created_at").first()

    def touch(self):
        self.updated_at = timezone.now()
        self.save(update_fields=["updated_at"])


class Message(models.Model):
    ROLE_CHOICES = (("user", "User"), ("assistant", "Assistant"))
    conversation = models.ForeignKey(ConversationModel, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    voice_vc = models.PositiveSmallIntegerField(choices=VOICE_CHOICES, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self):
        return f"[{self.role}] {(self.content or '')[:30].replace(chr(10),' ')}"

    def effective_voice(self):
        return self.voice_vc if self.voice_vc in dict(VOICE_CHOICES) else self.conversation.default_voice_vc

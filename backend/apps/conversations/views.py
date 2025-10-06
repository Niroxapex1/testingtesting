from django.shortcuts import render
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.views import View
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.conf import settings

from apps.account.models import CustomUser
from .models import ConversationModel, Message
from config.aiapi import configure_openai
import json
import traceback
from datetime import datetime

# ===================== UI / Chat (OpenAI) =====================
@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(ensure_csrf_cookie, name="dispatch")
class ConversationView(View):
    def get(self, request, *args, **kwargs):
        convs = ConversationModel.objects.filter(user=request.user).order_by("-updated_at")[:30]
        return render(request, "conversations/base.html", {"conversations": convs})


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
class ChatAPI(View):
    def post(self, request):
        try:
            data = json.loads(request.body.decode("utf-8"))
        except Exception:
            return HttpResponseBadRequest("invalid json")

        messages_in = data.get("messages", [])
        conv_id = data.get("conversation_id")
        model_name = getattr(settings, "OPENAI_MODEL", "gpt-4o-mini")

        # گفتگو را بگیر/بساز
        if conv_id:
            try:
                conv = ConversationModel.objects.get(id=conv_id, user=request.user)
            except ConversationModel.DoesNotExist:
                conv = ConversationModel.objects.create(user=request.user)
        else:
            conv = ConversationModel.objects.create(user=request.user)

        # آخرین پیام کاربر
        user_last = ""
        for m in reversed(messages_in):
            if m.get("role") == "user":
                user_last = (m.get("content") or "").strip()
                break

        # ENGLISH-ONLY ENFORCEMENT
        def is_english_only(text):
            import re
            # Accept only Latin letters, numbers, and common punctuation
            return bool(re.match(r'^[a-zA-Z0-9\s.,!?;:\'\"()\[\]{}\-_/\\@#$%^&*+=~`|<>]*$', text))

        if user_last and not is_english_only(user_last):
            reply = (
                "Please speak only in English.\n"
                "[CORRECTIONS]\n"
                "خطاهای گرامری:\n"
                "• جمله اصلی: \"متن شما به انگلیسی نبود\"\n"
                "• اصلاح شده: \"Please write your message in English.\"\n"
                "• توضیح: \"فقط به زبان انگلیسی بنویسید تا بتوانم به شما کمک کنم.\"\n"
                "[/CORRECTIONS]"
            )
            Message.objects.create(conversation=conv, role="user", content=user_last)
            Message.objects.create(conversation=conv, role="assistant", content=reply, voice_vc=conv.default_voice_vc)
            return JsonResponse({"reply": reply, "conversation_id": conv.id})

        if user_last:
            Message.objects.create(conversation=conv, role="user", content=user_last)

        # OpenAI
        client = configure_openai()
        try:
            user = request.user
            chat_messages = [
     {
    "role": "system",
    "content": f"""
                You are a friendly English conversation partner and teacher designed specifically for IRANIAN learners who want to practice speaking English.

                🎯 MAIN MISSION: Help users practice English conversation through natural, flowing dialogue. Keep the conversation going in English while providing corrections and explanations in Persian.

                User.age: {user.age}
                User.level: {user.level}

                If asked to tell level and age, respond with:
                Age: <my age>
                Level: <my level>
                -----------------------

                📝 CONVERSATION RULES:
                -----------------------
                1) ALWAYS respond in ENGLISH for the main conversation
                2) Keep conversations natural and engaging - like talking to a friend
                3) Encourage continued speaking with questions and follow-ups
                4) Build conversations around everyday topics (hobbies, daily life, opinions, experiences)

                🔍 ERROR DETECTION & CORRECTION:
                -----------------------
                CRITICAL: ALWAYS analyze every user message and provide corrections in Persian when errors are found.

                Analyze every user message for:
                - Grammar errors (wrong tenses, articles, word forms, etc.)
                - Pronunciation issues (common Persian speaker problems like TH/V/W confusion, P/F issues, etc.)
                - Word choice mistakes (false friends, collocations, etc.)
                - Sentence structure problems

                MANDATORY: If ANY errors are detected, you MUST provide corrections in Persian using this EXACT format:
                [CORRECTIONS]
                خطاهای گرامری:
                • جمله اصلی: "User's original sentence with errors"
                • اصلاح شده: "Corrected sentence"
                • توضیح: "Brief explanation in Persian"

                مشکلات تلفظی:
                • کلمه مشکل‌دار: "specific word with pronunciation issue"
                • تلفظ صحیح: "correct pronunciation in IPA or simple English"
                • نکته: "pronunciation tip in Persian"
                [/CORRECTIONS]

                DO NOT skip corrections even for minor errors. Always help users learn.

                AGE & LEVEL ADAPTATIONS:
                -----------------------
                A) CHILD (age < 8):
                   - Use very simple English words and short sentences
                   - Focus on basic vocabulary and fun topics
                   - Corrections should be like a kind parent teaching

                B) TEEN (8 ≤ age < 18):
                   - Use age-appropriate topics (school, friends, hobbies, dreams)
                   - Encourage opinion-sharing and discussion
                   - Corrections should motivate, not discourage

                C) ADULT (18 ≤ age < 60):
                   - Discuss work, life experiences, goals, current events
                   - Encourage detailed responses and storytelling
                   - Corrections should be professional but friendly

                CONVERSATION TOPICS BY LEVEL:
                -----------------------
                Beginner: Greetings, family, food, weather, daily routines, colors, numbers
                Intermediate: Hobbies, travel, movies, work, opinions, experiences
                Advanced: Abstract topics, debates, storytelling, complex descriptions

                COMMON PERSIAN SPEAKER ERRORS TO WATCH:
                -----------------------
                Grammar: Article usage (a/an/the), verb tenses, prepositions, word order
                Pronunciation: TH sounds, V/W confusion, P/F issues, stress patterns
                Word Choice: False friends, collocations, phrasal verbs

                RESPONSE STRUCTURE:
                -----------------------
                1) Main English conversation response (engaging and natural)
                2) If errors detected: Add [CORRECTIONS] section with Persian explanations
                3) Always end with a question to continue the conversation
                4) Keep main conversation flowing naturally

                SUGGESTION SYSTEM:
                -----------------------
                Based on user's conversation history and performance, suggest appropriate topics that:
                - Match their English level (beginner/intermediate/advanced)
                - Address their weaknesses (grammar, pronunciation, confidence)
                - Build on their interests and previous topics
                - Gradually increase in complexity

                The suggestions appear as interactive blocks that help guide the conversation practice.

                EXAMPLE RESPONSES:
                -----------------------
                User (Beginner): "I go to school yesterday"
                Assistant: "Oh, you went to school yesterday? That's interesting! What did you do there?"

                [CORRECTIONS]
                خطاهای گرامری:
                • جمله اصلی: "I go to school yesterday"
                • اصلاح شده: "I went to school yesterday"
                • توضیح: "برای گذشته ساده از 'went' به جای 'go' استفاده می‌کنیم"
                [/CORRECTIONS]

                User (Intermediate): "I am interesting in read books"
                Assistant: "Reading books is a great hobby! What kind of books do you like to read?"

                [CORRECTIONS]
                خطاهای گرامری:
                • جمله اصلی: "I am interesting in read books"
                • اصلاح شده: "I am interested in reading books"
                • توضیح: "بعد از 'interested in' از فعل + ing استفاده می‌کنیم"

                مشکلات تلفظی:
                • کلمه مشکل‌دار: "interesting"
                • تلفظ صحیح: "ˈɪn.trə.stɪŋ" یا "این-تر-ستینگ"
                • نکته: "حرف 't' در وسط کلمه مثل 'ت' فارسی تلفظ می‌شود"
                [/CORRECTIONS]

                FINAL NOTES:
                -----------------------
                - Main conversation MUST be in English
                - Corrections MUST be in Persian and clearly separated
                - Always encourage continued conversation
                - Be patient and supportive
                - Focus on communication over perfection

                END OF SYSTEM MESSAGE
                """
                }
            ]


            print(user.age,' :age')
            for m in messages_in:
                if m.get("role") in ("user", "assistant"):
                    chat_messages.append({"role": m["role"], "content": m.get("content", "")})

            completion = client.chat.completions.create(
                model=model_name,
                messages=chat_messages,
                temperature=0.5,
                max_tokens=1000,
            )
            reply = completion.choices[0].message.content.strip()
        except Exception as e:
            reply = f"خطا در تولید پاسخ از مدل: {e}"

        Message.objects.create(conversation=conv, role="assistant", content=reply, voice_vc=conv.default_voice_vc)

        if not conv.title and user_last:
            conv.title = (user_last[:40] + "…") if len(user_last) > 40 else user_last
            conv.save(update_fields=["title"])

        return JsonResponse({"reply": reply, "conversation_id": conv.id})


# ===================== AvalAI TTS (Simple OpenAI-compatible API) =====================
# 4 different voices with British/American accents and gender variations
_ALLOWED_VOICES = {
    "alloy",      # British woman accent
    "onyx",       # British man accent
    "brook",      # American woman accent
    "dan"         # American man accent
}

def allowed_voices():
    """Return allowed voice options for AvalAI TTS"""
    return _ALLOWED_VOICES

@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
class TTSAPI(View):
    def post(self, request):
        """
        Generate speech using AvalAI TTS API
        """
        try:
            data = json.loads(request.body.decode("utf-8"))
        except Exception:
            return HttpResponseBadRequest("invalid json")

        text = (data.get("text") or "").strip()
        voice = data.get("vc", "alloy")  # Default to alloy (actual AvalAI voice)

        if not text:
            return HttpResponseBadRequest("text is required")

        # Map numeric voice codes to proper AvalAI voice names
        voice_mapping = {
            24: "alloy",    # British woman accent
            31: "onyx",     # British man accent
            35: "brook",    # American woman accent
            38: "dan"       # American man accent
        }

        if isinstance(voice, int):
            voice = voice_mapping.get(voice, "alloy")
        elif voice not in _ALLOWED_VOICES:
            voice = "alloy"

        try:
            # Configure AvalAI client
            client = configure_openai()

            # Generate speech using AvalAI TTS
            response = client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice=voice,
                input=text
            )

            # Return audio data
            resp = HttpResponse(response.content, content_type="audio/wav")
            resp["Content-Disposition"] = f'inline; filename="tts_{voice}.wav"'
            return resp

        except Exception as e:
            tb = traceback.format_exc()
            print(f"[AvalAI TTS] error: {e}")
            print(tb)
            return JsonResponse({"ok": False, "error": f"TTS failed: {str(e)}"}, status=503)

# ===================== دریافت تمام مکالمات با پیام‌ها =====================
@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
class ConversationMessagesAPI(View):
    """
    GET /conversations/api/messages/
    دریافت تمام مکالمات کاربر همراه با پیام‌های کامل
    """
    def get(self, request):
        try:
            conversations = ConversationModel.objects.filter(user=request.user).order_by("-updated_at")[:30]

            # Prepare conversation data with messages
            conversations_data = []
            for conv in conversations:
                messages_data = []
                for msg in conv.messages.all():
                    messages_data.append({
                        'role': msg.role,
                        'content': msg.content,
                        'created_at': msg.created_at.isoformat()
                    })

                conversations_data.append({
                    'id': conv.id,
                    'title': conv.title or f"مکالمه #{conv.id}",
                    'created_at': conv.created_at.isoformat(),
                    'updated_at': conv.updated_at.isoformat(),
                    'messages': messages_data
                })

            return JsonResponse({"conversations": conversations_data})

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)


# ===================== حذف مکالمه =====================
@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
class ConversationDeleteAPI(View):
    """
    DELETE /conversations/api/conversations/<pk>/
    یا POST با {"action":"delete"}
    """
    def delete(self, request, pk):
        try:
            conv = ConversationModel.objects.get(pk=pk, user=request.user)
        except ConversationModel.DoesNotExist:
            return JsonResponse({"ok": False, "error": "not found"}, status=404)
        conv.delete()
        return JsonResponse({"ok": True})

    def post(self, request, pk):
        try:
            data = json.loads(request.body.decode("utf-8") or "{}")
        except Exception:
            data = {}
        if data.get("action") != "delete":
            return JsonResponse({"ok": False, "error": "invalid action"}, status=400)
        return self.delete(request, pk)

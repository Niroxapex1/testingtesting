from django.shortcuts import render
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.views import View
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.conf import settings
from .models import ConversationModel, Message
from .tts import synth_wav_bytes, allowed_voices  
from config.aiapi import configure_openai
import json
import traceback
import os
import io
import wave
import torch
import numpy as np
import tempfile
import threading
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
        if user_last:
            Message.objects.create(conversation=conv, role="user", content=user_last)

        # OpenAI
        client = configure_openai()
        try:
            chat_messages = [{"role": "system", "content": "You are a helpful assistant. Answer in Persian if user speaks Persian."}]
            for m in messages_in:
                if m.get("role") in ("user", "assistant"):
                    chat_messages.append({"role": m["role"], "content": m.get("content", "")})

            completion = client.chat.completions.create(
                model=model_name,
                messages=chat_messages,
                temperature=0.6,
                max_tokens=800,
            )
            reply = completion.choices[0].message.content.strip()
        except Exception as e:
            reply = f"خطا در تولید پاسخ از مدل: {e}"

        Message.objects.create(conversation=conv, role="assistant", content=reply, voice_vc=conv.default_voice_vc)

        if not conv.title and user_last:
            conv.title = (user_last[:40] + "…") if len(user_last) > 40 else user_last
            conv.save(update_fields=["title"])

        return JsonResponse({"reply": reply, "conversation_id": conv.id})


# ===================== Silero TTS (لود امن و robust) =====================
_TTS_LOCK = threading.Lock()
_TTS_MODEL = None
_TTS_HAS_SAVE = False
# برای سازگاری حداکثری، روی ویندوز بهتر است پیش‌فرض را CPU بگذاریم
_TTS_DEVICE = "cuda" if (torch.cuda.is_available() and os.environ.get("FORCE_CPU", "0") != "1") else "cpu"
_ALLOWED_VOICES = {24, 31, 35, 38}


def _move_to_device(m):
    """انتقال ایمن مدل به دیوایس. اگر CUDA خطا داد، به CPU برگرد."""
    try:
        return m.to(_TTS_DEVICE)
    except Exception:
        try:
            return m.to("cpu")
        except Exception:
            return m  # آخرین تلاش: بدون انتقال


def _extract_model(loaded):
    """
    خروجی‌های ممکن torch.hub.load برای silero_tts را استخراج می‌کند:
    - خود مدل (script module یا wrapper) با متدهای apply_tts/save_wav
    - tuple مانند (model, example_text, languages, speakers)
    - dict با کلید 'model' (نادر، ولی برای سازگاری گذاشتیم)
    """
    if loaded is None:
        return None
    # tuple / list
    if isinstance(loaded, (list, tuple)) and len(loaded) > 0:
        cand = loaded[0]
        return cand
    # dict-like
    if isinstance(loaded, dict):
        if "model" in loaded:
            return loaded["model"]
    # object
    return loaded


def _load_silero_tts():
    """
    تلاش امن برای لود مدل Silero از کش/اینترنت.
    از trust_repo=True استفاده می‌کنیم (ورژن‌های جدید Torch).
    اگر پارامتر ناشناخته بود، بدون آن تکرار می‌کنیم.
    """
    loaded = None
    # تلاش 1: با trust_repo
    try:
        loaded = torch.hub.load(
            repo_or_dir='snakers4/silero-models',
            model='silero_tts',
            language='en',
            speaker='v3_en',
            trust_repo=True
        )
    except TypeError:
        # بعضی ورژن‌ها trust_repo ندارند
        loaded = torch.hub.load(
            repo_or_dir='snakers4/silero-models',
            model='silero_tts',
            language='en',
            speaker='v3_en',
        )
    except Exception as e:
        print("[TTS] hub.load failed:", e)
        return None, False, str(e)

    model = _extract_model(loaded)
    if model is None:
        return None, False, f"unexpected hub output type: {type(loaded)!r}"

    # انتقال به دیوایس مناسب (با fallback)
    model = _move_to_device(model)
    torch.set_num_threads(1)

    has_save = hasattr(model, "save_wav")
    has_apply = hasattr(model, "apply_tts")
    if not (has_save or has_apply):
        return None, False, f"model lacks save_wav/apply_tts; type={type(model)!r}, dir={dir(model)[:10]}"
    return model, has_save, ""


def _get_tts_model():
    """مدل را اگر لود نشده باشد، لود می‌کند. نتیجه: (model, has_save, err_text)"""
    global _TTS_MODEL, _TTS_HAS_SAVE
    if _TTS_MODEL is not None:
        return _TTS_MODEL, _TTS_HAS_SAVE, ""

    with _TTS_LOCK:
        if _TTS_MODEL is None:
            m, has_save, err = _load_silero_tts()
            if m is not None:
                _TTS_MODEL, _TTS_HAS_SAVE = m, has_save
                return _TTS_MODEL, _TTS_HAS_SAVE, ""
            else:
                return None, False, err or "unknown load error"
    # اگر در فاصله‌ی لاک، مدل لود شد:
    return _TTS_MODEL, _TTS_HAS_SAVE, ""


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
class TTSAPI(View):
    def post(self, request):
        import json
        from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest

        try:
            data = json.loads(request.body.decode("utf-8"))
        except Exception:
            return HttpResponseBadRequest("invalid json")

        text = (data.get("text") or "").strip()
        vc = data.get("vc", 24)
        sr = int(data.get("sr", 48000))
        if not text:
            return HttpResponseBadRequest("text is required")
        try:
            vc = int(vc)
        except Exception:
            return HttpResponseBadRequest("vc must be integer")
        if vc not in allowed_voices():
            return HttpResponseBadRequest(f"vc must be one of {sorted(allowed_voices())}")

        speaker = f"en_{vc}"
        try:
            audio_bytes = synth_wav_bytes(text, speaker, sr)
        except Exception as e:
            # لاگ کنسول کمک می‌کند
            print("[TTS] error:", e)
            return JsonResponse({"ok": False, "error": f"TTS failed: {e}"}, status=503)
        try:
            audio_bytes = synth_wav_bytes(text, speaker, sr)
        except Exception as e:
            tb = traceback.format_exc()
            print("[TTS] error:", e)
            print(tb)
            return JsonResponse({"ok": False, "error": f"{e.__class__.__name__}: {e}"}, status=503)


        resp = HttpResponse(audio_bytes, content_type="audio/wav")
        resp["Content-Disposition"] = f'inline; filename="tts_{speaker}.wav"'
        return resp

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

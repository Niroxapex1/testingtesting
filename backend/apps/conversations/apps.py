# conversations/apps.py
from django.apps import AppConfig
import os, sys

# class ConversationsConfig(AppConfig):
#     default_auto_field = 'django.db.models.BigAutoField'
#     name = 'apps.conversations'

#     def ready(self):
#         # اگر داریم دستور preload_silero را اجرا می‌کنیم، اینجا کاری نکن (جلوگیری از دانلود همزمان)
#         if any(arg.endswith("preload_silero") for arg in sys.argv):
#             return
#         # در حالت توسعه، فقط در فرآیند اصلی اتورلودر
#         if os.environ.get("RUN_MAIN") not in ("true", "True", "1"):
#             return
#         try:
#             from .tts import preload_tts, get_tts_model
#             from django.conf import settings
#             model, _, _ = get_tts_model()
#             if model is None:
#                 # بعد از اینکه یکبار دانلود شد، این گزینه را در settings به False تغییر بده
#                 preload_tts(block=True, force_reload=getattr(settings, "SILERO_FORCE_RELOAD_ON_START", False))
#             else:
#                 print("[TTS] already loaded, skipping preload.")
#         except Exception as e:
#             print(f"[TTS] preload error in ready(): {e}")

# conversations/tts.py
import os
import io
import wave
import sys
import torch
import numpy as np
import tempfile
import threading
from pathlib import Path
from django.conf import settings
from torch.package import PackageImporter

# --- وضعیت سراسری ---
_TTS_LOCK = threading.Lock()
_TTS_MODEL = None
_TTS_HAS_SAVE = False
_PRELOAD_DONE = False  # جلوگیری از preload دوباره

# دیوایس
_DEVICE = getattr(settings, "SILERO_DEVICE", None)
if _DEVICE not in ("cpu", "cuda"):
    _DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ویس‌هایی که در UI اجازه می‌دهی (طبق درخواست تو)
_ALLOWED_VOICES = {24, 31, 35, 38}
def allowed_voices():
    return _ALLOWED_VOICES

# -------- ابزارها: مسیر کش و فایل محلی مدل --------
def _likely_cache_roots():
    roots = []
    th = os.environ.get("TORCH_HOME")
    if th:
        roots.append(Path(th))
    roots.append(Path.home() / ".cache" / "torch")
    return roots

def _find_local_v3_en():
    """
    مسیر مرسوم:
    ~/.cache/torch/hub/snakers4_silero-models_master/src/silero/model/v3_en.pt
    """
    for root in _likely_cache_roots():
        p = root / "hub" / "snakers4_silero-models_master" / "src" / "silero" / "model" / "v3_en.pt"
        if p.exists():
            return str(p)
    return None

# -------- جابجایی امن روی دیوایس (in-place .to) --------
def _move_to_device(m):
    """
    برخی کلاس‌ها (مثل TTSModelMultiAcc_v3) متد .to(...) را in-place انجام می‌دهند و None برمی‌گردانند.
    این تابع تضمین می‌کند شیء معتبر برگردد.
    """
    device = _DEVICE
    to_fn = getattr(m, "to", None)

    if callable(to_fn):
        try:
            out = to_fn(device)
            return m if (out is None) else out
        except Exception as e:
            print(f"[TTS] .to({device}) failed: {e}")

    if device != "cpu" and callable(to_fn):
        try:
            out = to_fn("cpu")
            return m if (out is None) else out
        except Exception as e:
            print(f"[TTS] .to(cpu) fallback failed: {e}")

    return m

# -------- استخراج مدل از خروجی hub.load --------
def _extract_model(loaded):
    if loaded is None:
        return None
    if hasattr(loaded, "save_wav") or hasattr(loaded, "apply_tts"):
        return loaded
    if isinstance(loaded, (list, tuple)):
        for item in loaded:
            if hasattr(item, "save_wav") or hasattr(item, "apply_tts"):
                return item
        for item in loaded:
            if item is not None:
                return item
        return None
    if isinstance(loaded, dict):
        for v in loaded.values():
            if hasattr(v, "save_wav") or hasattr(v, "apply_tts"):
                return v
        if "model" in loaded:
            return loaded["model"]
        for v in loaded.values():
            if v is not None:
                return v
        return None
    return loaded

# -------- لود از فایل محلی .pt (بدون اینترنت) --------
def _load_from_local_pt():
    path = _find_local_v3_en()
    if not path:
        return None, False, "local v3_en.pt not found"
    try:
        importer = PackageImporter(path)
        model = importer.load_pickle("tts_model", "model")
        model = _move_to_device(model)
        torch.set_num_threads(1)
        has_save = hasattr(model, "save_wav")
        has_apply = hasattr(model, "apply_tts")
        if not (has_save or has_apply):
            return None, False, f"local pt lacks methods; type={type(model)}"
        return model, has_save, ""
    except Exception as e:
        return None, False, f"PackageImporter error: {e}"

# -------- hub.load (فقط اگر فایل محلی نبود) --------
def _hub_load(force_reload=False):
    try:
        return torch.hub.load(
            repo_or_dir='snakers4/silero-models',
            model='silero_tts',
            language='en',
            speaker='v3_en',
            trust_repo=True,
            force_reload=force_reload
        )
    except TypeError:
        return torch.hub.load(
            repo_or_dir='snakers4/silero-models',
            model='silero_tts',
            language='en',
            speaker='v3_en',
            force_reload=force_reload
        )

def _load_silero_tts(force_reload=False):
    """
    سیاست لود:
    1) اگر فایل محلی v3_en.pt هست، همون را لود کن (بدون دانلود)
    2) وگرنه یکبار از hub دانلود/لود کن
    """
    # 1) اول از فایل محلی (تا هر بار دانلود نکنه)
    model, has_save, err = _load_from_local_pt()
    if model is not None:
        return model, has_save, ""

    # 2) اگر فایل محلی نبود → hub
    try:
        loaded = _hub_load(force_reload=force_reload)
        # برای لاگ دیباگ (اختیاری)
        try:
            print("loaded: ", loaded)
        except Exception:
            pass

        model = _extract_model(loaded)
        if model is None:
            print(f"[TTS] hub returned type={type(loaded)!r}, could not extract model.")
            return None, False, "could not extract TTS model from hub output"

        model = _move_to_device(model)
        torch.set_num_threads(1)

        has_save = hasattr(model, "save_wav")
        has_apply = hasattr(model, "apply_tts")
        if not (has_save or has_apply):
            print(f"[TTS] extracted type={type(model)!r} but no save_wav/apply_tts.")
            return None, False, f"model lacks save_wav/apply_tts; type={type(model)}"

        return model, has_save, ""
    except Exception as e:
        return None, False, f"{type(e).__name__}: {e}"

# -------- API های عمومی --------
def get_tts_model():
    """اگر لود شده باشد برمی‌گرداند، وگرنه None."""
    global _TTS_MODEL, _TTS_HAS_SAVE
    if _TTS_MODEL is not None:
        return _TTS_MODEL, _TTS_HAS_SAVE, ""
    return None, False, "not loaded yet"

def preload_tts(block=True, force_reload=None):
    """
    فقط یکبار در هر پروسه اجرا می‌شود.
    - اگر v3_en.pt موجود باشد، بدون دانلود از همان لود می‌کند.
    - اگر موجود نباشد، اولین بار دانلود می‌کند (فقط همان بار).
    """
    if force_reload is None:
        force_reload = bool(getattr(settings, "SILERO_FORCE_RELOAD_ON_START", False))

    def _do():
        global _TTS_MODEL, _TTS_HAS_SAVE, _PRELOAD_DONE
        with _TTS_LOCK:
            if _PRELOAD_DONE:
                return
            if _TTS_MODEL is not None:
                _PRELOAD_DONE = True
                return
            # اگر فایل محلی موجود است، force_reload بی‌معنی است
            local_exists = _find_local_v3_en() is not None
            m, has, err = _load_silero_tts(force_reload=(False if local_exists else force_reload))
            if m is None:
                print(f"[TTS] preload failed: {err}")
            else:
                _TTS_MODEL, _TTS_HAS_SAVE = m, has
                _PRELOAD_DONE = True
                print(f"[TTS] ready on {('cuda' if _DEVICE=='cuda' else 'cpu')} (save_wav={has})")

    if block:
        _do()
    else:
        th = threading.Thread(target=_do, daemon=True)
        th.start()

def synth_wav_bytes(text: str, speaker: str, sr: int = 48000) -> bytes:
    """
    تولید WAV از متن با Silero (فقط Silero).
    - چانک‌کردن متن‌های بلند (برای جلوگیری از سکوت)
    - فال‌بک: save_wav -> apply_tts
    - اگر اسپیکر نامعتبر بود: fallback به en_0
    - اگر خروجی خالی شد: خطای شفاف
    """
    import re

    # 0) اطمینان از لود بودن مدل
    global _TTS_MODEL, _TTS_HAS_SAVE
    if _TTS_MODEL is None:
        with _TTS_LOCK:
            if _TTS_MODEL is None:
                m, has, err = _load_silero_tts(force_reload=False)
                if m is None:
                    raise RuntimeError(
                        f"Silero not loaded. {err}. "
                        f"If first run, use internet once or run `python manage.py preload_silero --force`."
                    )
                _TTS_MODEL, _TTS_HAS_SAVE = m, has
    model, has_save = _TTS_MODEL, _TTS_HAS_SAVE

    # 1) پاکسازی خیلی سادهٔ متن (اختیاری: حذف مارک‌داون‌های رایج)
    def _sanitize(s: str) -> str:
        s = s.replace("```", " ").replace("**", "").replace("__", "")
        s = re.sub(r'\s+', ' ', s).strip()
        return s

    text = _sanitize(text)

    # هشدار نرم: اگر متن تقریباً کاملاً غیرلاتینه، ممکنه v3_en سکوت بده
    def _is_mostly_non_latin(s: str) -> bool:
        latin = sum(1 for ch in s if 'a' <= ch.lower() <= 'z')
        return latin < max(5, len(s) * 0.2)  # کمتر از 20% لاتین
    if _is_mostly_non_latin(text):
        print("[TTS] note: v3_en is English-only; non-Latin text may sound wrong or be silent.")

    # 2) تقسیم متن به تکه‌های کوتاه‌تر
    MAX_CHARS = 220
    def _chunk(s: str, n: int):
        out, cur = [], []
        cnt = 0
        for tok in re.split(r'(\s+)', s):  # فاصله را نگه می‌داریم
            if cnt + len(tok) > n and cur:
                out.append(''.join(cur).strip())
                cur, cnt = [tok], len(tok)
            else:
                cur.append(tok); cnt += len(tok)
        if cur:
            out.append(''.join(cur).strip())
        return [c for c in out if c]

    chunks = _chunk(text, MAX_CHARS)

    # 3) رندر یک تکه
    def _render_chunk(spk: str, s: str) -> bytes:
        with torch.no_grad():
            # ابتدا save_wav
            if has_save and hasattr(model, "save_wav"):
                try:
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                        tmp_name = tmp.name
                    model.save_wav(text=s, speaker=spk, sample_rate=sr, audio_path=tmp_name)
                    with open(tmp_name, "rb") as f:
                        data = f.read()
                    try: os.unlink(tmp_name)
                    except: pass
                    if data and len(data) > 44:  # حداقل هدر WAV
                        return data
                    else:
                        print("[TTS] save_wav produced empty/too-short data; falling back to apply_tts.")
                except Exception as e:
                    print(f"[TTS] save_wav failed: {e}; falling back to apply_tts.")

            # سپس apply_tts
            if not hasattr(model, "apply_tts"):
                raise RuntimeError("Silero model missing both save_wav and apply_tts.")
            audio = model.apply_tts(text=s, speaker=spk, sample_rate=sr)
            if isinstance(audio, torch.Tensor):
                audio = audio.detach().cpu().numpy()
            else:
                audio = np.array(audio, dtype=np.float32)
            audio_int16 = np.int16(np.clip(audio, -1.0, 1.0) * 32767)
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(audio_int16.tobytes())
            data = buf.getvalue()
            if not data or len(data) <= 44:
                raise RuntimeError("apply_tts produced empty audio")
            return data

    # 4) تلاش با اسپیکر درخواستی؛ اگر خطای اسپیکر، به en_0
    def _safe_render(spk: str, s: str) -> bytes:
        try:
            return _render_chunk(spk, s)
        except (KeyError, AssertionError) as e:
            print(f"[TTS] speaker '{spk}' invalid ({e}); falling back to 'en_0'.")
            return _render_chunk("en_0", s)

    # 5) اگر فقط یک تکه باشد، مستقیم
    if len(chunks) == 1:
        data = _safe_render(speaker, chunks[0])
        if not data or len(data) <= 44:
            raise RuntimeError("empty audio output")
        return data

    # 6) اگر چند تکه: همه را بساز و PCM را بچسبان
    #    - هدر اولین WAV را نگه می‌داریم، بقیه را فقط فریم‌ها
    frames_all = []
    params_ref = None
    total_frames = 0

    for i, ch in enumerate(chunks):
        wav_bytes = _safe_render(speaker, ch)
        with wave.open(io.BytesIO(wav_bytes), "rb") as w:
            params = (w.getnchannels(), w.getsampwidth(), w.getframerate())
            if params_ref is None:
                params_ref = params
            elif params != params_ref:
                raise RuntimeError(f"WAV params mismatch between chunks: {params_ref} vs {params}")
            frm = w.readframes(w.getnframes())
            frames_all.append(frm)
            total_frames += len(frm)

    # ساختن یک WAV نهایی
    out = io.BytesIO()
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        for frm in frames_all:
            wf.writeframes(frm)
    final = out.getvalue()
    if not final or len(final) <= 44:
        raise RuntimeError("merged WAV is empty")
    return final

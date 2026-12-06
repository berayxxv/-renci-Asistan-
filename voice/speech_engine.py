# Azra - Sesli Komut Modulu
"""Mikrofon kaydi ve Turkce Speech-to-Text (STT) motoru."""

import io
import threading
from typing import Callable, Optional
import wave

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    import sounddevice as sd
except Exception:
    sd = None


class VoiceError(Exception):
    """Ses kaydi veya tanima sirasinda olusan kullanici dostu hata."""


class VoiceListener:
    """Arka planda bloklamadan Turkce sesli komut dinleyen sinif."""

    def is_available(self) -> tuple[bool, str]:
        if sr is None:
            return False, "SpeechRecognition paketi yüklü değil."
        if sd is None:
            return False, "sounddevice ses sürücüsü bulunamadı (metin girişini kullanabilirsiniz)."
        try:
            devices = sd.query_devices()
            has_input = any(d.get("max_input_channels", 0) > 0 for d in devices)
            if not has_input:
                return False, "Aktif mikrofon cihazı algılanmadı."
        except Exception:
            return False, "Mikrofon cihazları sorgulanamadı."
        return True, "Mikrofon hazır."

    def _record_wav_bytes_sd(self, duration_sec: float, sample_rate: int) -> bytes:
        frames = int(duration_sec * sample_rate)
        chunks: list[bytes] = []

        def _callback(indata, frame_count, time_info, status):
            chunks.append(bytes(indata))

        try:
            with sd.RawInputStream(
                samplerate=sample_rate,
                channels=1,
                dtype="int16",
                blocksize=1024,
                callback=_callback,
            ):
                sd.sleep(int(duration_sec * 1000))
        except Exception as exc:
            raise VoiceError(f"Mikrofon kaydı başlatılamadı: {exc}") from exc

        pcm_bytes = b"".join(chunks)[: frames * 2]
        if not pcm_bytes:
            raise VoiceError("Mikrofondan ses verisi alınamadı.")

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_bytes)
        return buf.getvalue()

    def listen_once(self, duration_sec: float = 5.0, sample_rate: int = 16000) -> str:
        """Belirtilen sure boyunca mikrofonu dinler ve Turkce metne cevirir."""
        if sr is None:
            raise VoiceError("SpeechRecognition kütüphanesi yüklü değil.")

        recognizer = sr.Recognizer()
        if sd is not None:
            wav_bytes = self._record_wav_bytes_sd(duration_sec, sample_rate)
            with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
                audio = recognizer.record(source)
        else:
            try:
                with sr.Microphone() as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.4)
                    audio = recognizer.listen(source, timeout=duration_sec, phrase_time_limit=duration_sec)
            except Exception as exc:
                raise VoiceError(f"Mikrofon erişimi başarısız: {exc}") from exc

        try:
            text = recognizer.recognize_google(audio, language="tr-TR")
            return text.strip()
        except sr.UnknownValueError as exc:
            raise VoiceError("Ses anlaşılamadı, lütfen daha net tekrar edin.") from exc
        except sr.RequestError as exc:
            raise VoiceError("Ses tanıma servisine bağlanılamadı (internet bağlantısını kontrol edin).") from exc

    def listen_async(
        self,
        on_success: Callable[[str], None],
        on_error: Callable[[str], None],
        on_status: Optional[Callable[[str], None]] = None,
        duration_sec: float = 5.0,
    ) -> None:
        """Arayuzu dondurmadan ayri thread uzerinde ses dinler."""
        def _worker() -> None:
            try:
                if on_status:
                    on_status(f"Dinleniyor ({int(duration_sec)} sn)... Konuşabilirsiniz.")
                text = self.listen_once(duration_sec=duration_sec)
                on_success(text)
            except VoiceError as err:
                on_error(str(err))
            except Exception as exc:
                on_error(f"Beklenmeyen ses hatası: {exc}")

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

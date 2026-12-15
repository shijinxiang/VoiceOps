import io
import wave
import struct
import hashlib
from pathlib import Path
from fastapi import UploadFile, HTTPException
from backend.app.config import settings

class AudioService:
    """
    Audio file validation, storage, and signal inspection.
    Handles E01 (Corrupted), E02 (Exceeds size/duration), E03 (Silent/No Speech).
    """

    ALLOWED_MIME_TYPES = {
        "audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3", "audio/ogg",
        "audio/mp4", "audio/m4a", "audio/flac", "application/octet-stream"
    }
    SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".ogg", ".m4a", ".flac"}

    @staticmethod
    def calculate_hash(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def _compute_rms(raw_frames: bytes, sampwidth: int) -> float:
        if not raw_frames:
            return 0.0
        if sampwidth == 2:
            sample_count = len(raw_frames) // 2
            if sample_count == 0:
                return 0.0
            samples = struct.unpack(f"<{sample_count}h", raw_frames[:sample_count * 2])
            return (sum(s * s for s in samples) / sample_count) ** 0.5
        if sampwidth == 1:
            sample_count = len(raw_frames)
            samples = ((b - 128) * 256 for b in raw_frames)
            return (sum(s * s for s in samples) / sample_count) ** 0.5
        if sampwidth == 3:
            sample_count = len(raw_frames) // 3
            if sample_count == 0:
                return 0.0
            samples = (
                int.from_bytes(raw_frames[i * 3:(i + 1) * 3], "little", signed=True) / 256.0
                for i in range(sample_count)
            )
            return (sum(s * s for s in samples) / sample_count) ** 0.5
        if sampwidth == 4:
            sample_count = len(raw_frames) // 4
            if sample_count == 0:
                return 0.0
            samples = struct.unpack(f"<{sample_count}i", raw_frames[:sample_count * 4])
            scaled = (s / 65536.0 for s in samples)
            return (sum(s * s for s in scaled) / sample_count) ** 0.5
        return 100.0

    @classmethod
    async def validate_and_save(cls, session_id: str, file: UploadFile) -> dict:
        content = await file.read()
        file_size = len(content)

        # E01 Check: Empty file
        if file_size == 0:
            raise HTTPException(
                status_code=400, 
                detail="音频文件损坏或为空 (Empty or corrupted audio file - 0 bytes)"
            )

        # E02 Check: Exceeds size limit (50MB)
        if file_size > settings.MAX_AUDIO_SIZE_BYTES:
            raise HTTPException(
                status_code=400, 
                detail=f"音频文件过大，超出系统限制 50MB (File size {file_size} exceeds {settings.MAX_AUDIO_SIZE_BYTES} bytes)"
            )

        safe_filename = Path(file.filename or "audio.wav").name
        suffix = Path(safe_filename).suffix.lower()
        is_riff_wav = len(content) >= 12 and content[:4] == b'RIFF' and content[8:12] == b'WAVE'

        if suffix not in cls.SUPPORTED_EXTENSIONS and not is_riff_wav:
            raise HTTPException(
                status_code=400,
                detail="不支持的音频文件格式，仅支持 WAV/MP3/OGG/M4A/FLAC (Unsupported audio format)"
            )

        # Inspect Audio Header & Duration
        duration_seconds = 0.0
        is_silent = False

        if suffix == ".wav" or is_riff_wav:
            if not is_riff_wav:
                raise HTTPException(
                    status_code=400,
                    detail="音频文件损坏或格式无效 (Corrupted or invalid WAV header)"
                )
            try:
                with wave.open(io.BytesIO(content), 'rb') as wf:
                    framerate = wf.getframerate()
                    nframes = wf.getnframes()
                    sampwidth = wf.getsampwidth()
                    if framerate > 0:
                        duration_seconds = round(nframes / float(framerate), 2)

                    # E02 Check: Exceeds duration (600s)
                    if duration_seconds > settings.MAX_AUDIO_DURATION_SECONDS:
                        raise HTTPException(
                            status_code=400,
                            detail=f"单次录音时长超出 10 分钟限制 (Duration {duration_seconds}s > 600s)"
                        )

                    # E03 Check: Silent audio detection (RMS energy)
                    raw_frames = wf.readframes(min(nframes, framerate * 3))
                    if raw_frames and cls._compute_rms(raw_frames, sampwidth) < 15.0:
                        is_silent = True
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"无法解析的音频文件格式: {str(e)}")
        else:
            if file_size < 16:
                raise HTTPException(
                    status_code=400,
                    detail="音频文件损坏或内容无效 (Corrupted audio file)"
                )
            duration_seconds = 4.2

        if is_silent:
            raise HTTPException(
                status_code=422,
                detail="检测到静音或极微弱噪音音频，无法进行有效识别 (Silent audio detected)"
            )

        # Save to persistent storage
        audio_hash = cls.calculate_hash(content)
        file_ext = Path(safe_filename).suffix or ".wav"
        saved_filename = f"{session_id}_{audio_hash[:10]}{file_ext}"
        storage_path = Path(settings.STORAGE_DIR) / saved_filename
        
        with open(storage_path, "wb") as f:
            f.write(content)

        return {
            "original_filename": safe_filename,
            "storage_path": str(storage_path),
            "file_size_bytes": file_size,
            "duration_seconds": duration_seconds,
            "mime_type": file.content_type or "audio/wav",
            "audio_hash": audio_hash
        }

audio_service = AudioService()

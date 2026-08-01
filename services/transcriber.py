import os
import subprocess
import logging
from faster_whisper import WhisperModel
from .utils import get_ffmpeg_path

logger = logging.getLogger('Transcriber')


class Transcriber:
    def __init__(self, model_size="base"):
        self.model_size = model_size
        self.model = None

    def _extract_audio(self, video_path: str, audio_path: str) -> bool:
        """Extract audio from video using ffmpeg."""
        ffmpeg = get_ffmpeg_path()
        cmd = [
            ffmpeg, "-y", "-i", video_path,
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            audio_path
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg audio extraction failed: {e}")
            return False
        except FileNotFoundError:
            logger.error(f"FFmpeg not found at: {ffmpeg}")
            return False

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds to SRT timestamp format HH:MM:SS,mmm."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def transcribe(self, video_path: str, source_lang="auto", progress_callback=None) -> dict:
        """Transcribe a video file to SRT format."""
        if not os.path.exists(video_path):
            return {"status": "error", "message": f"Video file not found: {video_path}"}

        if self.model is None:
            if progress_callback:
                progress_callback({"status": "loading_model", "progress": 5})
            logger.info(f"Loading Whisper model: {self.model_size}")
            try:
                self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                return {"status": "error", "message": f"Failed to load model: {e}"}

        audio_path = video_path + ".wav"
        srt_path = video_path.rsplit('.', 1)[0] + ".srt"

        if progress_callback:
            progress_callback({"status": "extracting_audio", "progress": 10})
        
        if not self._extract_audio(video_path, audio_path):
            return {"status": "error", "message": "Failed to extract audio from video"}

        try:
            if progress_callback:
                progress_callback({"status": "transcribing", "progress": 20})
            
            # Set language if specified
            lang_param = None if source_lang == "auto" else source_lang
            
            segments, info = self.model.transcribe(
                audio_path, 
                beam_size=5,
                language=lang_param
            )
            
            logger.info(f"Detected language: {info.language} (prob: {info.language_probability:.2f})")

            srt_content = []
            for i, segment in enumerate(segments, start=1):
                start = self._format_timestamp(segment.start)
                end = self._format_timestamp(segment.end)
                text = segment.text.strip()
                srt_content.append(f"{i}\n{start} --> {end}\n{text}\n")
                
                if progress_callback and i % 5 == 0:
                    progress_callback({"status": "transcribing", "progress": min(20 + i * 2, 90)})

            with open(srt_path, "w", encoding="utf-8") as f:
                f.write("\n".join(srt_content))

            # Clean up temp audio
            if os.path.exists(audio_path):
                os.remove(audio_path)
            
            if progress_callback:
                progress_callback({"status": "completed", "progress": 100})

            # Read back the SRT content for return
            with open(srt_path, 'r', encoding='utf-8') as f:
                full_srt = f.read()

            return {
                "status": "success",
                "srt_path": srt_path,
                "srt_content": full_srt,
                "language": info.language,
                "language_probability": round(info.language_probability, 2)
            }
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            if os.path.exists(audio_path):
                os.remove(audio_path)
            return {"status": "error", "message": str(e)}

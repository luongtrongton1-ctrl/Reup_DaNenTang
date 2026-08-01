import os
import re
import asyncio
import subprocess
import logging
import edge_tts
from .utils import get_ffmpeg_path, get_ffprobe_path

logger = logging.getLogger('Dubber')


class Dubber:
    def __init__(self):
        self.voices = {
            'vi': 'vi-VN-HoaiMyNeural',
            'en': 'en-US-JennyNeural',
            'zh': 'zh-CN-XiaoxiaoNeural'
        }
        self.ffmpeg = get_ffmpeg_path()
        # ffprobe: try system first, then use ffmpeg binary as fallback
        ffprobe = get_ffprobe_path()
        if ffprobe == 'ffprobe':
            # System ffprobe not found, create a path based on ffmpeg
            import os as _os
            ffmpeg_dir = _os.path.dirname(self.ffmpeg)
            candidate = _os.path.join(ffmpeg_dir, 'ffprobe')
            if _os.path.exists(candidate):
                self.ffprobe = candidate
            else:
                self.ffprobe = self.ffmpeg  # Use ffmpeg as fallback
        else:
            self.ffprobe = ffprobe

    def _parse_timestamp(self, ts: str) -> float:
        """Parse SRT timestamp to seconds."""
        parts = re.split(r'[:,]', ts.strip())
        if len(parts) == 4:
            h, m, s, ms = parts
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0
        return 0.0

    async def _generate_audio_segment(self, text: str, voice: str, output_path: str):
        """Generate TTS audio for a text segment."""
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)

    def _parse_srt(self, srt_path: str) -> list:
        """Parse SRT file into list of segments."""
        segments = []
        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
            blocks = content.strip().split('\n\n')
            for block in blocks:
                lines = block.strip().split('\n')
                if len(lines) >= 3:
                    times = lines[1].split(' --> ')
                    if len(times) == 2:
                        start = self._parse_timestamp(times[0])
                        end = self._parse_timestamp(times[1])
                        text = ' '.join(lines[2:])
                        if text.strip():
                            segments.append({"start": start, "end": end, "text": text})
        return segments

    def _get_video_duration(self, video_path: str) -> float:
        """Get video duration in seconds."""
        cmd = [
            self.ffprobe, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ]
        try:
            result = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode('utf-8').strip()
            return float(result)
        except Exception as e:
            logger.error(f"Failed to get video duration: {e}")
            return 60.0  # Default fallback

    def dub_video(self, video_path: str, srt_path: str, target_lang: str, progress_callback=None) -> dict:
        """
        Create a dubbed video with TTS audio overlay and burned subtitles.
        
        Pipeline:
        1. Parse SRT segments
        2. Generate TTS audio for each segment
        3. Create silence track matching video duration
        4. Overlay TTS segments at correct timestamps
        5. Mix original audio (lowered) + TTS audio + burn subtitles
        """
        if not os.path.exists(video_path):
            return {"status": "error", "message": f"Video file not found: {video_path}"}
        if not os.path.exists(srt_path):
            return {"status": "error", "message": f"SRT file not found: {srt_path}"}

        voice = self.voices.get(target_lang, self.voices['en'])
        base_dir = os.path.dirname(video_path)
        temp_dir = os.path.join(base_dir, "dub_temp")
        os.makedirs(temp_dir, exist_ok=True)

        base_name = os.path.splitext(os.path.basename(video_path))[0]
        output_video = os.path.join(base_dir, f"{base_name}_dubbed_{target_lang}.mp4")
        
        try:
            segments = self._parse_srt(srt_path)
            if not segments:
                return {"status": "error", "message": "No subtitle segments found in SRT"}

            if progress_callback:
                progress_callback({"status": "generating_tts", "progress": 10})

            # Get video duration
            duration = self._get_video_duration(video_path)

            # Generate TTS for each segment
            tts_files = []
            for i, seg in enumerate(segments):
                seg_path = os.path.join(temp_dir, f"seg_{i}.mp3")
                try:
                    asyncio.run(self._generate_audio_segment(seg["text"], voice, seg_path))
                    tts_files.append({"path": seg_path, "start": seg["start"]})
                except Exception as e:
                    logger.warning(f"TTS generation failed for segment {i}: {e}")
                
                if progress_callback:
                    progress = 10 + int((i + 1) / len(segments) * 50)
                    progress_callback({"status": "generating_tts", "progress": progress})

            if not tts_files:
                return {"status": "error", "message": "Failed to generate any TTS audio"}

            if progress_callback:
                progress_callback({"status": "mixing_audio", "progress": 65})

            # Build ffmpeg filter complex for mixing
            # Strategy: Create individual delayed TTS streams and mix them all together with the original audio
            
            inputs = ["-i", video_path]
            for tf in tts_files:
                inputs.extend(["-i", tf["path"]])
            
            # Build filter complex
            n_tts = len(tts_files)
            filter_parts = []
            
            # Lower original audio volume
            filter_parts.append(f"[0:a]volume=0.15[orig]")
            
            # Delay each TTS segment
            mix_inputs = ["[orig]"]
            for i, tf in enumerate(tts_files):
                delay_ms = int(tf["start"] * 1000)
                filter_parts.append(f"[{i+1}:a]adelay={delay_ms}|{delay_ms},volume=1.0[tts{i}]")
                mix_inputs.append(f"[tts{i}]")
            
            # Mix all audio streams
            all_inputs = "".join(mix_inputs)
            filter_parts.append(f"{all_inputs}amix=inputs={n_tts + 1}:duration=first:dropout_transition=2[mixed]")
            
            filter_complex = ";".join(filter_parts)
            
            # Build final command
            cmd = [self.ffmpeg, "-y"]
            cmd.extend(inputs)
            cmd.extend([
                "-filter_complex", filter_complex,
                "-map", "0:v",
                "-map", "[mixed]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                output_video
            ])
            
            logger.info(f"Running ffmpeg dub command...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"FFmpeg error: {result.stderr[-500:]}")
                # Try simpler approach without subtitle burn
                return {"status": "error", "message": f"FFmpeg mixing failed: {result.stderr[-200:]}"}

            if progress_callback:
                progress_callback({"status": "finalizing", "progress": 90})

            # Now burn subtitles onto the video (separate pass for reliability)
            subtitled_output = os.path.join(base_dir, f"{base_name}_final_{target_lang}.mp4")
            
            # Escape SRT path for ffmpeg subtitles filter
            escaped_srt = srt_path.replace("'", "'\\''")
            
            sub_cmd = [
                self.ffmpeg, "-y",
                "-i", output_video,
                "-vf", f"subtitles='{escaped_srt}':force_style='FontSize=20,PrimaryColour=&H00FFFFFF&,OutlineColour=&H00000000&,BorderStyle=3,Outline=2'",
                "-c:v", "libx264",
                "-preset", "fast",
                "-c:a", "copy",
                subtitled_output
            ]
            
            sub_result = subprocess.run(sub_cmd, capture_output=True, text=True)
            
            if sub_result.returncode == 0:
                # Remove intermediate file
                os.remove(output_video)
                output_video = subtitled_output
            else:
                logger.warning(f"Subtitle burn failed, using audio-only dub: {sub_result.stderr[-200:]}")
                # Keep the audio-dubbed version without burned subtitles

            # Cleanup temp directory
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

            if progress_callback:
                progress_callback({"status": "completed", "progress": 100})

            return {"status": "success", "file_path": output_video}
            
        except Exception as e:
            logger.error(f"Dubbing error: {e}")
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
            return {"status": "error", "message": str(e)}

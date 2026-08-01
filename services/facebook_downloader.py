import yt_dlp
import os
import logging
import subprocess
import tempfile
from .base_downloader import BaseDownloader
from .cookie_manager import CookieManager
from .utils import get_ffmpeg_path


logger = logging.getLogger(__name__)

class FacebookDownloader(BaseDownloader):
    COMPATIBLE_FORMAT = (
        'bestvideo[ext=mp4][vcodec^=avc1]+'
        'bestaudio[ext=m4a][acodec^=mp4a]/'
        'best[ext=mp4][vcodec^=avc1][acodec^=mp4a]/'
        'bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/'
        'best[ext=mp4][vcodec^=avc1]/'
        'bestvideo[ext=mp4]+bestaudio[ext=m4a]/'
        'best[ext=mp4]/best'
    )

    def __init__(self):
        self.platform = 'facebook'
        
    def _get_ydl_opts(self, output_dir=None, progress_callback=None):
        opts = {
            # MP4 is only a container. QuickTime and Windows' built-in player
            # also need compatible codecs inside it, preferably H.264 + AAC.
            'format': self.COMPATIBLE_FORMAT,
            'merge_output_format': 'mp4',
            'quiet': True,
            'no_warnings': True,
        }
        
        ffmpeg_loc = self.get_ffmpeg_location()
        if ffmpeg_loc:
            opts['ffmpeg_location'] = ffmpeg_loc
            
        cookie_file = CookieManager.get_netscape_cookie_file(self.platform)
        if cookie_file:
            opts['cookiefile'] = cookie_file
            
        if output_dir:
            opts['outtmpl'] = os.path.join(output_dir, '%(id)s_%(title).100s.%(ext)s')
            
        if progress_callback:
            def hook(d):
                if d['status'] == 'downloading':
                    try:
                        total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                        downloaded = d.get('downloaded_bytes', 0)
                        if total_bytes > 0:
                            percent = (downloaded / total_bytes) * 100
                            progress_callback({'status': 'downloading', 'progress': percent})
                    except:
                        pass
            opts['progress_hooks'] = [hook]
            
        return opts

    @staticmethod
    def _downloaded_file_path(ydl, info):
        """Return the final file produced by yt-dlp, including merged outputs."""
        candidates = [
            info.get('filepath'),
            info.get('_filename'),
            ydl.prepare_filename(info),
        ]
        prepared = ydl.prepare_filename(info)
        if prepared:
            candidates.append(os.path.splitext(prepared)[0] + '.mp4')

        for candidate in candidates:
            if candidate and os.path.isfile(candidate):
                return candidate
        return prepared

    @staticmethod
    def _selected_codecs(info):
        """Read the selected audio/video codecs from yt-dlp's result."""
        formats = info.get('requested_formats') or [info]
        video_codec = None
        audio_codec = None
        video_codec_declared = False
        audio_codec_declared = False
        for selected_format in formats:
            vcodec = selected_format.get('vcodec')
            acodec = selected_format.get('acodec')
            if 'vcodec' in selected_format:
                video_codec_declared = True
            if 'acodec' in selected_format:
                audio_codec_declared = True
            if vcodec and vcodec != 'none':
                video_codec = vcodec.lower()
            if acodec and acodec != 'none':
                audio_codec = acodec.lower()
        if video_codec is None and video_codec_declared:
            video_codec = 'none'
        if audio_codec is None and audio_codec_declared:
            audio_codec = 'none'
        return video_codec, audio_codec

    @classmethod
    def _is_player_compatible(cls, file_path, info):
        video_codec, audio_codec = cls._selected_codecs(info)
        has_compatible_video = bool(
            video_codec
            and (video_codec.startswith('avc1') or video_codec.startswith('h264'))
        )
        has_compatible_audio = (
            audio_codec == 'none'
            or audio_codec.startswith('mp4a')
            or audio_codec.startswith('aac')
        ) if audio_codec else False
        return (
            os.path.splitext(file_path)[1].lower() == '.mp4'
            and has_compatible_video
            and has_compatible_audio
        )

    @staticmethod
    def _compatible_output_path(source_path):
        stem, extension = os.path.splitext(source_path)
        if extension.lower() == '.mp4':
            return source_path

        output_path = stem + '.mp4'
        if not os.path.exists(output_path):
            return output_path
        return stem + '_compatible.mp4'

    def _ensure_player_compatible(self, source_path, info, progress_callback=None):
        """Convert fallback Facebook formats to H.264/AAC MP4 when necessary."""
        if not source_path or not os.path.isfile(source_path):
            raise FileNotFoundError('Không tìm thấy tệp Facebook sau khi tải.')
        if self._is_player_compatible(source_path, info):
            return source_path

        if progress_callback:
            progress_callback({
                'status': 'Đang tối ưu để xem trên macOS/Windows...',
                'progress': 99,
            })

        output_path = self._compatible_output_path(source_path)
        output_dir = os.path.dirname(output_path) or '.'
        temp_handle, temp_path = tempfile.mkstemp(
            prefix='.facebook_compatible_',
            suffix='.mp4',
            dir=output_dir,
        )
        os.close(temp_handle)

        command = [
            get_ffmpeg_path(), '-y', '-i', source_path,
            '-map', '0:v:0', '-map', '0:a?',
            '-map_metadata', '0',
            '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p',
            '-c:v', 'libx264', '-tag:v', 'avc1',
            '-profile:v', 'high',
            '-c:a', 'aac', '-b:a', '192k',
            '-movflags', '+faststart',
            temp_path,
        ]

        try:
            completed = subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if completed.returncode != 0:
                logger.error(
                    'FFmpeg could not create a compatible Facebook video '
                    '(exit code %s).',
                    completed.returncode,
                )
                raise RuntimeError(
                    'Không thể chuyển video Facebook sang H.264/AAC. '
                    'Vui lòng kiểm tra FFmpeg rồi thử lại.'
                )

            os.replace(temp_path, output_path)
            if os.path.abspath(source_path) != os.path.abspath(output_path):
                os.remove(source_path)
            return output_path
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def get_info(self, url: str) -> dict:
        try:
            with yt_dlp.YoutubeDL(self._get_ydl_opts()) as ydl:
                info = ydl.extract_info(url, download=False)
                return {
                    "status": "success",
                    "data": {
                        "id": info.get("id"),
                        "title": info.get("title"),
                        "uploader": info.get("uploader"),
                        "like_count": info.get("like_count"),
                        "comment_count": info.get("comment_count"),
                        "repost_count": info.get("repost_count"),
                        "view_count": info.get("view_count"),
                        "thumbnail": info.get("thumbnail"),
                        "duration": info.get("duration")
                    }
                }
        except Exception as e:
            return {"status": "error", "message": str(e)}
            
    def download(self, url: str, output_dir: str, progress_callback=None) -> dict:
        try:
            os.makedirs(output_dir, exist_ok=True)
            with yt_dlp.YoutubeDL(self._get_ydl_opts(output_dir, progress_callback)) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = self._downloaded_file_path(ydl, info)
                filename = self._ensure_player_compatible(
                    filename,
                    info,
                    progress_callback,
                )
                return {"status": "success", "file_path": filename}
        except Exception as e:
            return {"status": "error", "message": str(e)}
            
    def crawl_profile(self, url: str, limit: int = 20, progress_callback=None) -> list:
        opts = self._get_ydl_opts()
        opts['extract_flat'] = True
        opts['playlistend'] = limit
        
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if 'entries' in info:
                    return list(info['entries'])
                return []
        except:
            return []

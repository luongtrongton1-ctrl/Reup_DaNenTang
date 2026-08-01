import os
import sys
import json
import time
import threading
import subprocess
import logging

from services.utils import detect_url_type, detect_platform, is_profile_url, ensure_dir
from services.tiktok_downloader import TiktokDownloader
from services.douyin_downloader import DouyinDownloader
from services.rednote_downloader import RednoteDownloader
from services.instagram_downloader import InstagramDownloader
from services.facebook_downloader import FacebookDownloader
from services.profile_crawler import ProfileCrawler
from services.transcriber import Transcriber
from services.translator import Translator
from services.dubber import Dubber
from services.cookie_manager import CookieManager

logger = logging.getLogger('StudioAPI')


class StudioAPI:
    def __init__(self):
        self.window = None
        self.download_dir = os.path.expanduser("~/Downloads/StudioDownloader")
        ensure_dir(self.download_dir)
        
        self.downloaders = {
            'tiktok': TiktokDownloader(),
            'douyin': DouyinDownloader(),
            'rednote': RednoteDownloader(),
            'instagram': InstagramDownloader(),
            'facebook': FacebookDownloader()
        }
        self.crawler = ProfileCrawler()
        self.transcriber = Transcriber()
        self.translator = Translator()
        self.dubber = Dubber()
        
        # Download history (persist to disk)
        self._history = []
        self._history_path = os.path.join(self.download_dir, 'history.json')
        self._load_history()
        
        # Settings
        self._settings_path = os.path.join(self.download_dir, 'settings.json')

    def set_window(self, window):
        self.window = window

    def _emit_event(self, event_name: str, payload: dict):
        """Send event to JavaScript frontend."""
        if self.window:
            try:
                payload_json = json.dumps(payload, ensure_ascii=False, default=str)
                js = f"window.dispatchEvent(new CustomEvent('{event_name}', {{detail: {payload_json}}}));"
                self.window.evaluate_js(js)
            except Exception as e:
                logger.error(f"Error emitting event {event_name}: {e}")

    def _run_in_thread(self, target, *args):
        """Run a function in a background thread."""
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()
        return thread

    def _load_history(self):
        """Load download history from disk."""
        try:
            if os.path.exists(self._history_path):
                with open(self._history_path, 'r', encoding='utf-8') as f:
                    self._history = json.load(f)
        except Exception:
            self._history = []

    def _save_history(self):
        """Save download history to disk."""
        try:
            with open(self._history_path, 'w', encoding='utf-8') as f:
                json.dump(self._history[-100:], f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving history: {e}")

    # --- Video Operations ---

    def detect_url(self, url: str) -> dict:
        """Detect platform and URL type from a URL."""
        platform = detect_url_type(url)
        is_prof = is_profile_url(url)
        return {
            "platform": platform,
            "is_profile": is_prof,
            "supported": platform != 'unknown'
        }

    def get_video_info(self, url: str) -> dict:
        """Get video metadata without downloading."""
        platform = detect_url_type(url)
        downloader = self.downloaders.get(platform)
        if not downloader:
            return {"status": "error", "message": f"Nền tảng không được hỗ trợ: {url}"}
        
        try:
            result = downloader.get_info(url)
            if result.get('status') == 'success' and result.get('data'):
                result['data']['platform'] = platform
                # Ensure all fields have defaults
                data = result['data']
                data.setdefault('id', '')
                data.setdefault('title', 'Untitled')
                data.setdefault('uploader', 'Unknown')
                data.setdefault('like_count', 0)
                data.setdefault('comment_count', 0)
                data.setdefault('repost_count', 0)
                data.setdefault('view_count', 0)
                data.setdefault('thumbnail', '')
                data.setdefault('duration', 0)
                data.setdefault('description', '')
                # Convert None values to defaults
                for key in ['like_count', 'comment_count', 'repost_count', 'view_count', 'duration']:
                    if data[key] is None:
                        data[key] = 0
                for key in ['title', 'uploader', 'thumbnail', 'description']:
                    if data[key] is None:
                        data[key] = ''
            return result
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return {"status": "error", "message": str(e)}

    def download_video(self, url: str) -> dict:
        """Start downloading a video in the background."""
        task_id = f"dl_{int(time.time() * 1000)}"
        
        def task():
            platform = detect_url_type(url)
            downloader = self.downloaders.get(platform)
            if not downloader:
                self._emit_event('download-error', {
                    "taskId": task_id, 
                    "url": url, 
                    "error": "Nền tảng không được hỗ trợ"
                })
                return
            
            self._emit_event('download-progress', {
                "taskId": task_id,
                "url": url,
                "progress": 0,
                "status": "Đang lấy thông tin...",
                "platform": platform
            })
            
            # Download
            def progress_cb(info):
                payload = {
                    "taskId": task_id,
                    "url": url,
                    "platform": platform
                }
                payload.update(info)
                self._emit_event('download-progress', payload)
            
            # Create platform-specific subfolder
            platform_dir = os.path.join(self.download_dir, platform)
            ensure_dir(platform_dir)
            
            result = downloader.download(url, platform_dir, progress_cb)
            
            if result.get('status') == 'success':
                # Add to history
                history_entry = {
                    "taskId": task_id,
                    "url": url,
                    "platform": platform,
                    "file_path": result.get('file_path', ''),
                    "timestamp": time.time(),
                    "title": result.get('data', {}).get('title', 'Video'),
                }
                self._history.append(history_entry)
                self._save_history()
                
                self._emit_event('download-complete', {
                    "taskId": task_id,
                    "url": url,
                    "platform": platform,
                    "filepath": result.get('file_path', ''),
                })
            else:
                self._emit_event('download-error', {
                    "taskId": task_id,
                    "url": url,
                    "error": result.get('message', 'Unknown error')
                })
        
        self._run_in_thread(task)
        return {"status": "started", "taskId": task_id}

    def crawl_profile(self, url: str, limit: int = 20) -> dict:
        """Start crawling a user profile in the background."""
        task_id = f"crawl_{int(time.time() * 1000)}"
        
        def task():
            platform = detect_url_type(url)
            
            self._emit_event('crawl-progress', {
                "taskId": task_id,
                "url": url,
                "platform": platform,
                "status": "starting",
                "found": 0,
                "total": limit
            })
            
            result = self.crawler.crawl(url, limit)
            
            if result.get('status') == 'success':
                videos = result.get('data', [])
                self._emit_event('crawl-complete', {
                    "taskId": task_id,
                    "url": url,
                    "platform": platform,
                    "status": "completed",
                    "found": len(videos),
                    "total": limit,
                    "videos": videos
                })
            else:
                self._emit_event('crawl-error', {
                    "taskId": task_id,
                    "url": url,
                    "platform": platform,
                    "error": result.get('message', 'Unknown error')
                })
        
        self._run_in_thread(task)
        return {"status": "started", "taskId": task_id}

    def batch_download(self, urls: list) -> dict:
        """Download multiple videos."""
        task_id = f"batch_{int(time.time() * 1000)}"
        
        def task():
            total = len(urls)
            completed = 0
            failed = 0
            
            for i, url in enumerate(urls):
                platform = detect_url_type(url)
                downloader = self.downloaders.get(platform)
                if not downloader:
                    failed += 1
                    continue
                
                self._emit_event('batch-progress', {
                    "taskId": task_id,
                    "current": i + 1,
                    "total": total,
                    "url": url,
                    "status": "downloading"
                })
                
                platform_dir = os.path.join(self.download_dir, platform)
                ensure_dir(platform_dir)
                result = downloader.download(url, platform_dir)
                
                if result.get('status') == 'success':
                    completed += 1
                else:
                    failed += 1
            
            self._emit_event('batch-complete', {
                "taskId": task_id,
                "total": total,
                "completed": completed,
                "failed": failed
            })
        
        self._run_in_thread(task)
        return {"status": "started", "taskId": task_id}

    # --- Transcribe/Dub Operations ---

    def transcribe_video(self, video_path: str, source_lang: str = "auto") -> dict:
        """Start transcribing a video in the background."""
        task_id = f"tr_{int(time.time() * 1000)}"
        
        def task():
            def progress_cb(info):
                payload = {"taskId": task_id, "video_path": video_path}
                payload.update(info)
                self._emit_event('transcribe-progress', payload)
            
            result = self.transcriber.transcribe(video_path, source_lang, progress_cb)
            
            payload = {"taskId": task_id, "video_path": video_path}
            payload.update(result)
            
            if result.get('status') == 'success':
                self._emit_event('transcribe-complete', payload)
            else:
                self._emit_event('transcribe-error', payload)
        
        self._run_in_thread(task)
        return {"status": "started", "taskId": task_id}

    def translate_srt(self, srt_content: str, source_lang: str, target_lang: str) -> dict:
        """Translate SRT content synchronously."""
        return self.translator.translate_srt(srt_content, source_lang, target_lang)

    def translate_srt_file(self, srt_path: str, source_lang: str, target_lang: str) -> dict:
        """Translate an SRT file."""
        return self.translator.translate_file(srt_path, source_lang, target_lang)

    def dub_video(self, video_path: str, target_lang: str) -> dict:
        """Start the full dub pipeline: transcribe → translate → TTS → mix."""
        task_id = f"dub_{int(time.time() * 1000)}"
        
        def task():
            def progress_cb(info):
                payload = {"taskId": task_id, "video_path": video_path}
                payload.update(info)
                self._emit_event('dub-progress', payload)
            
            # Step 1: Check if SRT exists
            srt_path = video_path.rsplit('.', 1)[0] + ".srt"
            target_srt = video_path.rsplit('.', 1)[0] + f"_{target_lang}.srt"
            
            if os.path.exists(target_srt):
                srt_path = target_srt
            elif not os.path.exists(srt_path):
                # Step 1a: Transcribe
                progress_cb({"status": "Đang phiên dịch...", "progress": 5})
                tr_result = self.transcriber.transcribe(video_path, "auto", progress_cb)
                if tr_result.get('status') != 'success':
                    self._emit_event('dub-error', {
                        "taskId": task_id,
                        "error": tr_result.get('message', 'Phiên dịch thất bại')
                    })
                    return
                srt_path = tr_result.get('srt_path', srt_path)
                
                # Step 1b: Translate
                progress_cb({"status": "Đang dịch thuật...", "progress": 50})
                tl_result = self.translator.translate_file(srt_path, "auto", target_lang)
                if tl_result.get('status') == 'success' and tl_result.get('srt_path'):
                    srt_path = tl_result['srt_path']
            
            # Step 2: Dub
            progress_cb({"status": "Đang lồng tiếng...", "progress": 60})
            result = self.dubber.dub_video(video_path, srt_path, target_lang, progress_cb)
            
            payload = {"taskId": task_id, "video_path": video_path}
            payload.update(result)
            
            if result.get('status') == 'success':
                self._emit_event('dub-complete', payload)
            else:
                self._emit_event('dub-error', payload)
        
        self._run_in_thread(task)
        return {"status": "started", "taskId": task_id}

    # --- Settings ---

    def get_settings(self) -> dict:
        """Get application settings."""
        defaults = {
            "download_dir": self.download_dir,
            "whisper_model": "base",
            "theme": "dark",
            "language": "vi",
            "max_concurrent": 3,
        }
        try:
            if os.path.exists(self._settings_path):
                with open(self._settings_path, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    defaults.update(saved)
        except Exception:
            pass
        return defaults

    def save_settings(self, settings: dict) -> dict:
        """Save application settings."""
        try:
            if 'download_dir' in settings:
                self.download_dir = settings['download_dir']
                ensure_dir(self.download_dir)
            
            with open(self._settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def get_download_history(self) -> list:
        """Get download history."""
        return self._history

    def get_stats(self) -> dict:
        """Get dashboard statistics."""
        total = len(self._history)
        # Calculate storage used
        total_size = 0
        for entry in self._history:
            fp = entry.get('file_path', '')
            if fp and os.path.exists(fp):
                total_size += os.path.getsize(fp)
        
        return {
            "total_downloads": total,
            "success_rate": "100%" if total > 0 else "0%",
            "storage_used": self._format_size(total_size),
            "platforms": {
                "tiktok": sum(1 for h in self._history if h.get('platform') == 'tiktok'),
                "douyin": sum(1 for h in self._history if h.get('platform') == 'douyin'),
                "rednote": sum(1 for h in self._history if h.get('platform') == 'rednote'),
                "instagram": sum(1 for h in self._history if h.get('platform') == 'instagram'),
                "facebook": sum(1 for h in self._history if h.get('platform') == 'facebook'),
            }
        }

    def _format_size(self, size_bytes):
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024**2:
            return f"{size_bytes/1024:.1f} KB"
        elif size_bytes < 1024**3:
            return f"{size_bytes/1024**2:.1f} MB"
        else:
            return f"{size_bytes/1024**3:.2f} GB"

    # --- File Operations ---

    def get_cookie_statuses(self) -> dict:
        """Return safe local cookie health information for every platform."""
        return {
            platform: CookieManager.inspect_platform(platform)
            for platform in self.downloaders
        }

    def select_cookie_file(self, platform: str) -> dict:
        """Select, validate, and import a cookie file for one platform."""
        if platform not in self.downloaders:
            return {"status": "error", "message": "Nền tảng không hợp lệ"}
        try:
            if not self.window:
                return {"status": "error", "message": "Không có cửa sổ chọn file"}

            import webview
            result = self.window.create_file_dialog(
                webview.OPEN_DIALOG,
                allow_multiple=False,
                file_types=(
                    'Cookie Files (*.json;*.txt)',
                    'JSON Files (*.json)',
                    'Text Files (*.txt)',
                ),
            )
            if not result:
                return {"status": "cancelled"}

            imported = CookieManager.import_cookie_file(platform, result[0])
            if imported.get('status') == 'success':
                # TikTok keeps a requests session; refresh every downloader so
                # newly imported cookies take effect without restarting the app.
                downloader_class = type(self.downloaders[platform])
                self.downloaders[platform] = downloader_class()
                self.crawler.downloaders[platform] = downloader_class()
            return imported
        except Exception as e:
            logger.error("Cookie import failed for %s: %s", platform, e)
            return {"status": "error", "message": "Không thể nhập file cookie"}

    def open_folder(self, path: str = None) -> dict:
        """Open a folder in the system file manager."""
        try:
            target = path or self.download_dir
            if not os.path.exists(target):
                target = self.download_dir
            if sys.platform == 'darwin':
                subprocess.Popen(['open', target])
            elif sys.platform == 'win32':
                os.startfile(target)
            else:
                subprocess.Popen(['xdg-open', target])
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def select_video_file(self) -> dict:
        """Open a file dialog to select a video file."""
        try:
            if self.window:
                import webview
                result = self.window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=('Video Files (*.mp4;*.mov;*.avi;*.mkv;*.webm)', 'All Files (*.*)'),
                )
                if result and len(result) > 0:
                    return {"status": "success", "file_path": result[0]}
            return {"status": "cancelled"}
        except Exception as e:
            logger.error(f"File dialog error: {e}")
            return {"status": "error", "message": str(e)}

    def select_folder(self) -> dict:
        """Open a folder selection dialog."""
        try:
            if self.window:
                import webview
                result = self.window.create_file_dialog(
                    webview.FOLDER_DIALOG,
                    allow_multiple=False,
                )
                if result and len(result) > 0:
                    return {"status": "success", "folder_path": result[0]}
            return {"status": "cancelled"}
        except Exception as e:
            logger.error(f"Folder dialog error: {e}")
            return {"status": "error", "message": str(e)}

    def get_download_dir(self) -> str:
        """Get current download directory."""
        return self.download_dir

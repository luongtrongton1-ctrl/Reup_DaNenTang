import yt_dlp
import os
import requests
from .base_downloader import BaseDownloader
from .cookie_manager import CookieManager

class DouyinDownloader(BaseDownloader):
    def __init__(self):
        self.platform = 'douyin'
        
    def _resolve_share_url(self, url: str) -> str:
        if 'v.douyin.com' in url:
            try:
                response = requests.get(url, allow_redirects=False)
                if 'Location' in response.headers:
                    return response.headers['Location']
            except:
                pass
        return url
        
    def _get_ydl_opts(self, output_dir=None, progress_callback=None):
        opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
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

    def get_info(self, url: str) -> dict:
        url = self._resolve_share_url(url)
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
        url = self._resolve_share_url(url)
        try:
            os.makedirs(output_dir, exist_ok=True)
            with yt_dlp.YoutubeDL(self._get_ydl_opts(output_dir, progress_callback)) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                return {"status": "success", "file_path": filename}
        except Exception as e:
            return {"status": "error", "message": str(e)}
            
    def crawl_profile(self, url: str, limit: int = 20, progress_callback=None) -> list:
        url = self._resolve_share_url(url)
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

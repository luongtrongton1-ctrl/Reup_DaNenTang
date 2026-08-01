import yt_dlp
import os
import re
import json
import logging
import requests
from .base_downloader import BaseDownloader
from .cookie_manager import CookieManager
from .utils import sanitize_filename

logger = logging.getLogger('TikTokDownloader')


class TiktokDownloader(BaseDownloader):
    def __init__(self):
        self.platform = 'tiktok'
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://www.tiktok.com/',
        })
        # Load cookies into session
        json_path = CookieManager.get_cookie_file(self.platform)
        cookies_list = CookieManager.load_json_cookies(json_path)
        for c in cookies_list:
            self.session.cookies.set(c['name'], c['value'], domain=c.get('domain', '.tiktok.com'))

    def _extract_video_id(self, url: str) -> str:
        """Extract video ID from TikTok URL."""
        match = re.search(r'/video/(\d+)', url)
        if match:
            return match.group(1)
        # Handle short URLs
        try:
            resp = self.session.get(url, allow_redirects=True, timeout=10)
            match = re.search(r'/video/(\d+)', resp.url)
            if match:
                return match.group(1)
        except:
            pass
        return ""

    def _get_info_via_api(self, url: str) -> dict:
        """Try to get video info via TikTok web page scraping."""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                return None
            
            # Try the oembed API first (most reliable, no auth needed)
            oembed_url = f"https://www.tiktok.com/oembed?url={url}"
            resp = self.session.get(oembed_url, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "id": video_id,
                    "title": data.get("title", ""),
                    "uploader": data.get("author_name", ""),
                    "thumbnail": data.get("thumbnail_url", ""),
                    "like_count": 0,
                    "comment_count": 0,
                    "repost_count": 0,
                    "view_count": 0,
                    "duration": 0,
                    "description": data.get("title", ""),
                }
        except Exception as e:
            logger.warning(f"TikTok oembed API failed: {e}")
        
        # Try scraping the page for SIGI_STATE
        try:
            resp = self.session.get(url, timeout=15)
            
            # Try to extract from __UNIVERSAL_DATA_FOR_REHYDRATION__
            match = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', resp.text)
            if match:
                json_data = json.loads(match.group(1))
                default_scope = json_data.get('__DEFAULT_SCOPE__', {})
                video_detail = default_scope.get('webapp.video-detail', {})
                item_info = video_detail.get('itemInfo', {}).get('itemStruct', {})
                
                if item_info:
                    stats = item_info.get('stats', {})
                    author = item_info.get('author', {})
                    video = item_info.get('video', {})
                    
                    return {
                        "id": item_info.get("id", video_id),
                        "title": item_info.get("desc", ""),
                        "uploader": author.get("uniqueId", author.get("nickname", "")),
                        "like_count": stats.get("diggCount", 0),
                        "comment_count": stats.get("commentCount", 0),
                        "repost_count": stats.get("shareCount", 0),
                        "view_count": stats.get("playCount", 0),
                        "thumbnail": video.get("cover", video.get("dynamicCover", "")),
                        "duration": video.get("duration", 0),
                        "description": item_info.get("desc", ""),
                        "download_url": video.get("downloadAddr", video.get("playAddr", "")),
                    }

            # Try SIGI_STATE
            match = re.search(r'<script id="SIGI_STATE"[^>]*>(.*?)</script>', resp.text)
            if match:
                sigi = json.loads(match.group(1))
                items = sigi.get('ItemModule', {})
                if items:
                    item = list(items.values())[0]
                    stats = item.get('stats', {})
                    author_data = item.get('author', "")
                    video_data = item.get('video', {})
                    
                    return {
                        "id": item.get("id", video_id),
                        "title": item.get("desc", ""),
                        "uploader": author_data if isinstance(author_data, str) else author_data.get("uniqueId", ""),
                        "like_count": stats.get("diggCount", 0),
                        "comment_count": stats.get("commentCount", 0),
                        "repost_count": stats.get("shareCount", 0),
                        "view_count": stats.get("playCount", 0),
                        "thumbnail": video_data.get("cover", ""),
                        "duration": video_data.get("duration", 0),
                        "description": item.get("desc", ""),
                    }
        except Exception as e:
            logger.warning(f"TikTok page scraping failed: {e}")
        
        return None
        
    def _get_ydl_opts(self, output_dir=None, progress_callback=None):
        opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'quiet': True,
            'no_warnings': True,
            'extractor_retries': 3,
            'socket_timeout': 30,
        }
        
        ffmpeg_loc = self.get_ffmpeg_location()
        if ffmpeg_loc:
            opts['ffmpeg_location'] = ffmpeg_loc
            
        cookie_file = CookieManager.get_netscape_cookie_file(self.platform)
        if cookie_file:
            opts['cookiefile'] = cookie_file
            
        if output_dir:
            opts['outtmpl'] = os.path.join(output_dir, '%(id)s_%(title).80s.%(ext)s')
            
        if progress_callback:
            def hook(d):
                if d['status'] == 'downloading':
                    try:
                        total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                        downloaded = d.get('downloaded_bytes', 0)
                        speed = d.get('speed', 0)
                        if total_bytes > 0:
                            percent = (downloaded / total_bytes) * 100
                            speed_str = f"{speed / 1024 / 1024:.1f} MB/s" if speed else ""
                            progress_callback({
                                'status': 'downloading', 
                                'progress': round(percent, 1),
                                'speed': speed_str
                            })
                    except:
                        pass
                elif d['status'] == 'finished':
                    progress_callback({'status': 'processing', 'progress': 95})
            opts['progress_hooks'] = [hook]
            
        return opts

    def get_info(self, url: str) -> dict:
        """Get video metadata - tries custom API first, then yt-dlp."""
        # Method 1: Custom API/scraping (more reliable)
        api_data = self._get_info_via_api(url)
        if api_data:
            return {"status": "success", "data": api_data}
        
        # Method 2: yt-dlp fallback
        try:
            opts = self._get_ydl_opts()
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return {
                    "status": "success",
                    "data": {
                        "id": info.get("id"),
                        "title": info.get("title", ""),
                        "uploader": info.get("uploader", info.get("creator", "")),
                        "like_count": info.get("like_count", 0),
                        "comment_count": info.get("comment_count", 0),
                        "repost_count": info.get("repost_count", 0),
                        "view_count": info.get("view_count", 0),
                        "thumbnail": info.get("thumbnail", ""),
                        "duration": info.get("duration", 0),
                        "description": info.get("description", ""),
                    }
                }
        except Exception as e:
            logger.error(f"TikTok get_info all methods failed: {e}")
            return {"status": "error", "message": str(e)}
            
    def download(self, url: str, output_dir: str, progress_callback=None) -> dict:
        """Download video - tries yt-dlp first, then direct download."""
        os.makedirs(output_dir, exist_ok=True)
        
        # Method 1: yt-dlp
        try:
            opts = self._get_ydl_opts(output_dir, progress_callback)
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                if progress_callback:
                    progress_callback({'status': 'completed', 'progress': 100})
                return {"status": "success", "file_path": filename}
        except Exception as e:
            logger.warning(f"yt-dlp download failed, trying direct: {e}")
        
        # Method 2: Direct download from API data
        api_data = self._get_info_via_api(url)
        if api_data and api_data.get('download_url'):
            try:
                download_url = api_data['download_url']
                video_id = api_data.get('id', 'unknown')
                title = sanitize_filename(api_data.get('title', 'video'))[:50]
                filename = os.path.join(output_dir, f"{video_id}_{title}.mp4")
                
                resp = self.session.get(download_url, stream=True, timeout=60)
                resp.raise_for_status()
                
                total = int(resp.headers.get('content-length', 0))
                downloaded = 0
                
                with open(filename, 'wb') as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total > 0 and progress_callback:
                                pct = (downloaded / total) * 100
                                progress_callback({'status': 'downloading', 'progress': round(pct, 1)})
                
                if progress_callback:
                    progress_callback({'status': 'completed', 'progress': 100})
                return {"status": "success", "file_path": filename}
            except Exception as e:
                logger.error(f"Direct download also failed: {e}")
                return {"status": "error", "message": str(e)}
        
        return {"status": "error", "message": "All download methods failed for TikTok"}
            
    def crawl_profile(self, url: str, limit: int = 20, progress_callback=None) -> list:
        """Crawl user profile to get video list."""
        opts = self._get_ydl_opts()
        opts['extract_flat'] = True
        opts['playlistend'] = limit
        
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                entries = info.get('entries', []) if info else []
                videos = []
                for entry in entries:
                    if entry:
                        videos.append({
                            "id": entry.get("id"),
                            "title": entry.get("title", ""),
                            "url": entry.get("url", entry.get("webpage_url", "")),
                            "duration": entry.get("duration"),
                            "view_count": entry.get("view_count"),
                        })
                return videos
        except Exception as e:
            logger.error(f"TikTok crawl_profile failed: {e}")
            return []

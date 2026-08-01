import os
import re
import requests
import urllib.parse
from .base_downloader import BaseDownloader
from .cookie_manager import CookieManager
from .utils import sanitize_filename

class RednoteDownloader(BaseDownloader):
    def __init__(self):
        self.platform = 'rednote'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Content-Type': 'application/json;charset=UTF-8'
        }

    def _extract_note_id(self, url: str) -> tuple:
        """Returns (note_id, xsec_token)"""
        # Handle share urls
        if 'xhslink.com' in url:
            try:
                res = requests.get(url, allow_redirects=False)
                if 'Location' in res.headers:
                    url = res.headers['Location']
            except:
                pass
                
        note_id = ""
        xsec_token = ""
        
        match = re.search(r'/explore/([a-zA-Z0-9]+)', url)
        if not match:
            match = re.search(r'/discovery/item/([a-zA-Z0-9]+)', url)
            
        if match:
            note_id = match.group(1)
            
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        if 'xsec_token' in params:
            xsec_token = params['xsec_token'][0]
            
        return note_id, xsec_token

    def _get_api_cookies(self):
        json_path = CookieManager.get_cookie_file(self.platform)
        cookies_list = CookieManager.load_json_cookies(json_path)
        return CookieManager.get_requests_cookies(cookies_list)

    def get_info(self, url: str) -> dict:
        note_id, xsec_token = self._extract_note_id(url)
        if not note_id:
            return {"status": "error", "message": "Could not extract note ID"}
            
        api_url = "https://edith.xiaohongshu.com/api/sns/web/v1/feed"
        payload = {"source_note_id": note_id, "xsec_token": xsec_token}
        
        try:
            res = requests.post(
                api_url, 
                json=payload, 
                headers=self.headers, 
                cookies=self._get_api_cookies(),
                timeout=10
            )
            data = res.json()
            
            if data.get('code') != 0:
                return {"status": "error", "message": f"API Error: {data.get('msg', 'Unknown')}"}
                
            item = data.get('data', {}).get('items', [])[0]
            if not item:
                return {"status": "error", "message": "No item found"}
                
            note_card = item.get('note_card', {})
            user = note_card.get('user', {})
            interact = note_card.get('interact_info', {})
            
            return {
                "status": "success",
                "data": {
                    "id": note_id,
                    "title": note_card.get('title') or note_card.get('desc'),
                    "uploader": user.get('nickname'),
                    "like_count": interact.get('liked_count'),
                    "comment_count": interact.get('comment_count'),
                    "repost_count": interact.get('share_count'),
                    "view_count": 0,
                    "thumbnail": note_card.get('cover', {}).get('urlDefault'),
                    "video_url": note_card.get('video', {}).get('media', {}).get('stream', {}).get('h264', [{}])[0].get('master_url')
                }
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def download(self, url: str, output_dir: str, progress_callback=None) -> dict:
        info_res = self.get_info(url)
        if info_res['status'] != 'success':
            return info_res
            
        video_url = info_res['data'].get('video_url')
        if not video_url:
            return {"status": "error", "message": "Not a video post"}
            
        title = info_res['data'].get('title', 'video')
        note_id = info_res['data']['id']
        filename = f"{note_id}_{sanitize_filename(title)[:50]}.mp4"
        filepath = os.path.join(output_dir, filename)
        
        try:
            os.makedirs(output_dir, exist_ok=True)
            res = requests.get(video_url, stream=True, timeout=30)
            res.raise_for_status()
            
            total_size = int(res.headers.get('content-length', 0))
            downloaded = 0
            
            with open(filepath, 'wb') as f:
                for chunk in res.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0 and progress_callback:
                            percent = (downloaded / total_size) * 100
                            progress_callback({'status': 'downloading', 'progress': percent})
                            
            return {"status": "success", "file_path": filepath}
        except Exception as e:
            return {"status": "error", "message": str(e)}
            
    def crawl_profile(self, url: str, limit: int = 20, progress_callback=None) -> list:
        # Complex API requiring signatures, returning empty for simplicity
        return []

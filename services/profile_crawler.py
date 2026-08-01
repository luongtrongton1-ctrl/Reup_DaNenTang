from .utils import detect_url_type
from .tiktok_downloader import TiktokDownloader
from .douyin_downloader import DouyinDownloader
from .rednote_downloader import RednoteDownloader
from .instagram_downloader import InstagramDownloader
from .facebook_downloader import FacebookDownloader

class ProfileCrawler:
    def __init__(self):
        self.downloaders = {
            'tiktok': TiktokDownloader(),
            'douyin': DouyinDownloader(),
            'rednote': RednoteDownloader(),
            'instagram': InstagramDownloader(),
            'facebook': FacebookDownloader()
        }

    def crawl(self, url: str, limit: int = 20, progress_callback=None) -> dict:
        platform = detect_url_type(url)
        if platform == 'unknown':
            return {"status": "error", "message": "Unsupported platform"}

        downloader = self.downloaders.get(platform)
        if not downloader:
            return {"status": "error", "message": f"Crawler not implemented for {platform}"}

        try:
            videos = downloader.crawl_profile(url, limit, progress_callback)
            return {
                "status": "success",
                "data": videos
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

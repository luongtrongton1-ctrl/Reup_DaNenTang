from abc import ABC, abstractmethod
from .utils import get_ffmpeg_path
import os


class BaseDownloader(ABC):
    @abstractmethod
    def get_info(self, url: str) -> dict:
        """Returns video metadata"""
        pass
    
    @abstractmethod  
    def download(self, url: str, output_dir: str, progress_callback=None) -> dict:
        """Downloads the video to output_dir"""
        pass
    
    @abstractmethod
    def crawl_profile(self, url: str, limit: int = 20, progress_callback=None) -> list:
        """Crawls a user profile for videos"""
        pass
    
    @staticmethod
    def get_ffmpeg_location():
        """Get ffmpeg directory for yt-dlp."""
        ffmpeg = get_ffmpeg_path()
        if ffmpeg and ffmpeg != 'ffmpeg':
            return os.path.dirname(ffmpeg)
        return None

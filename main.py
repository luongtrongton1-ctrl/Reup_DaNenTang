#!/usr/bin/env python3
"""
Tonne Studio - Multi-platform Video Downloader Desktop App
Built with Python + pywebview
"""

import webview
import os
import sys
import json
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('StudioDownloader')

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from api.bridge import StudioAPI
from services.cookie_manager import CookieManager
from services.utils import get_cookie_dir, is_compiled


def get_web_dir():
    """Get the absolute path to the web/ directory."""
    return os.path.join(PROJECT_ROOT, 'web')


def ensure_directories():
    """Create necessary directories if they don't exist."""
    dirs = [
        get_cookie_dir(),
        os.path.expanduser('~/Downloads/StudioDownloader'),
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
        logger.info(f"Directory ready: {d}")


def ensure_ffmpeg_symlinks():
    """Create ffmpeg/ffprobe symlinks from imageio-ffmpeg for yt-dlp compatibility."""
    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        if is_compiled():
            logger.info(f"Bundled FFmpeg ready: {os.path.basename(ffmpeg_exe)}")
            return

        binaries_dir = os.path.dirname(ffmpeg_exe)
        
        for name in ['ffmpeg', 'ffprobe']:
            symlink_path = os.path.join(binaries_dir, name)
            if not os.path.exists(symlink_path):
                os.symlink(ffmpeg_exe, symlink_path)
                logger.info(f"Created symlink: {name} -> {os.path.basename(ffmpeg_exe)}")
            else:
                logger.info(f"FFmpeg binary ready: {name}")
    except ImportError:
        logger.warning("imageio-ffmpeg not installed, ffmpeg symlinks not created")
    except Exception as e:
        logger.warning(f"Could not create ffmpeg symlinks: {e}")


def setup_cookies():
    """
    Copy/convert cookie files from project root to cookies/ directory
    if they exist in the old format.
    """
    if is_compiled():
        return

    cookie_mapping = {
        'tiktok_cookies.JSON': 'tiktok',
        'cookie douyin.txt': 'douyin',
        'cookie instagram.txt': 'instagram',
    }
    
    for src_name, platform in cookie_mapping.items():
        src_path = os.path.join(PROJECT_ROOT, src_name)
        dst_path = CookieManager.get_cookie_file(platform)
        
        if os.path.exists(src_path) and not os.path.exists(dst_path):
            try:
                import shutil
                shutil.copy2(src_path, dst_path)
                logger.info(f"Cookie copied: {src_name} → {os.path.basename(dst_path)}")
            except Exception as e:
                logger.warning(f"Failed to copy cookie {src_name}: {e}")


def main():
    """Main entry point for the Tonne Studio application."""
    logger.info("=" * 60)
    logger.info("  Tonne Studio v1.0")
    logger.info("  Multi-platform Video Downloader")
    logger.info("=" * 60)
    
    # Ensure directories exist
    ensure_directories()
    
    # Ensure ffmpeg is available for yt-dlp
    ensure_ffmpeg_symlinks()
    
    # Setup cookie files
    setup_cookies()
    
    # Initialize the API bridge
    api = StudioAPI()
    
    # Get web directory
    web_dir = get_web_dir()
    index_path = os.path.join(web_dir, 'index.html')
    
    if not os.path.exists(index_path):
        logger.error(f"Frontend not found at: {index_path}")
        logger.error("Please ensure the web/ directory exists with index.html")
        sys.exit(1)
    
    logger.info(f"Loading frontend from: {index_path}")
    
    # Create the main window
    window = webview.create_window(
        title='Tonne Studio',
        url=index_path,
        js_api=api,
        width=1400,
        height=900,
        min_size=(1024, 600),
        text_select=True,
    )
    
    # Pass window reference to API
    api.set_window(window)
    
    logger.info("Starting pywebview application...")
    
    # Start the application
    # debug=True enables developer tools (right-click → Inspect)
    webview.start(debug=not is_compiled())
    
    logger.info("Application closed. Goodbye!")


if __name__ == '__main__':
    main()

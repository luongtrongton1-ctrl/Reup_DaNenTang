import re
import os
import sys


APP_NAME = "Tonne Studio"


def is_compiled() -> bool:
    """Return True when running from a Nuitka-built binary."""
    return "__compiled__" in globals()


def get_app_data_dir() -> str:
    """Get a writable per-user directory for packaged application data."""
    override = os.environ.get("TONNE_STUDIO_DATA_DIR")
    if override:
        return os.path.abspath(os.path.expanduser(override))

    if sys.platform == "darwin":
        base_dir = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base_dir = (
            os.environ.get("APPDATA")
            or os.environ.get("LOCALAPPDATA")
            or os.path.expanduser("~/AppData/Roaming")
        )
    else:
        base_dir = os.environ.get(
            "XDG_DATA_HOME",
            os.path.expanduser("~/.local/share"),
        )
    return os.path.join(base_dir, APP_NAME)


def get_cookie_dir() -> str:
    """Keep development cookies local, but never write inside a packaged app."""
    if not is_compiled():
        return os.path.abspath(os.path.join(
            os.path.dirname(__file__), "..", "cookies"
        ))
    return os.path.join(get_app_data_dir(), "cookies")


def detect_platform(url: str) -> str:
    """Detects platform from URL. Alias for detect_url_type."""
    return detect_url_type(url)


def detect_url_type(url: str) -> str:
    """Detects platform and type from URL."""
    if 'tiktok.com' in url:
        return 'tiktok'
    elif 'douyin.com' in url:
        return 'douyin'
    elif 'xiaohongshu.com' in url or 'xhslink.com' in url:
        return 'rednote'
    elif 'instagram.com' in url:
        return 'instagram'
    elif 'facebook.com' in url or 'fb.watch' in url:
        return 'facebook'
    return 'unknown'


def is_profile_url(url: str) -> bool:
    """Check if URL is a profile/channel URL vs single video."""
    profile_patterns = [
        r'tiktok\.com/@[\w\.]+$',
        r'tiktok\.com/@[\w\.]+/?\?',
        r'douyin\.com/user/',
        r'xiaohongshu\.com/user/profile/',
        r'instagram\.com/[\w\.]+/reels',
        r'instagram\.com/[\w\.]+/?$',
        r'facebook\.com/[\w\.]+/reels',
        r'facebook\.com/[\w\.]+/videos',
    ]
    for pattern in profile_patterns:
        if re.search(pattern, url):
            return True
    return False


def sanitize_filename(filename: str) -> str:
    """Sanitizes a string to be used as a safe filename."""
    return re.sub(r'[\\/*?:"<>|]', "", str(filename)).strip()


def ensure_dir(path: str):
    """Ensures a directory exists."""
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def get_ffmpeg_path() -> str:
    """Get the path to ffmpeg binary, using imageio-ffmpeg if system ffmpeg is not available."""
    import shutil
    
    # Try system ffmpeg first
    ffmpeg_path = shutil.which('ffmpeg')
    if ffmpeg_path:
        return ffmpeg_path
    
    # Try imageio-ffmpeg
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        pass
    
    # Fallback
    return 'ffmpeg'


def get_ffprobe_path() -> str:
    """Get the path to ffprobe binary."""
    import shutil
    
    ffprobe_path = shutil.which('ffprobe')
    if ffprobe_path:
        return ffprobe_path
    
    # Try to derive from ffmpeg path
    ffmpeg_path = get_ffmpeg_path()
    if ffmpeg_path and ffmpeg_path != 'ffmpeg':
        ffprobe_candidate = ffmpeg_path.replace('ffmpeg', 'ffprobe')
        if os.path.exists(ffprobe_candidate):
            return ffprobe_candidate
    
    return 'ffprobe'


def format_filesize(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def format_duration(seconds: int) -> str:
    """Format duration in human-readable format."""
    if not seconds:
        return "0:00"
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_count(count) -> str:
    """Format large numbers (e.g., 1.2K, 3.4M)."""
    if count is None:
        return "0"
    count = int(count)
    if count < 1000:
        return str(count)
    elif count < 1000000:
        return f"{count / 1000:.1f}K"
    else:
        return f"{count / 1000000:.1f}M"

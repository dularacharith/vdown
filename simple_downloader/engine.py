"""Core engine orchestrating yt-dlp, webpage scraping, and direct HTTP downloading."""

import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import yt_dlp
from rich.console import Console
from rich.progress import (
    Progress,
    SpinnerColumn,
    BarColumn,
    TextColumn,
    DownloadColumn,
    TransferSpeedColumn,
    TimeRemainingColumn,
)

import shutil
from typing import Optional, Dict, Any, List, Tuple, Callable
from simple_downloader.browser_cookies import get_best_browser, detect_available_browsers
from simple_downloader.direct_downloader import DirectDownloader
from simple_downloader.facebook import FacebookDownloader, is_facebook_url
from simple_downloader.scraper import WebpageVideoScraper
from simple_downloader.tiktok import TikTokDownloader, is_tiktok_url
from simple_downloader.youtube import (
    is_youtube_url,
    is_youtube_shorts_url,
    normalize_youtube_url,
    to_watch_url,
    get_shorts_format_selector,
    YouTubeDownloader,
)
from simple_downloader.utils import (
    is_direct_media_url,
    format_bytes,
    format_duration,
    sanitize_filename,
)

# Ensure standard macOS and user paths are in PATH
for _extra_p in ("/opt/homebrew/bin", "/usr/local/bin", "/opt/local/bin", str(Path.home() / ".local/bin")):
    if os.path.isdir(_extra_p) and _extra_p not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = f"{_extra_p}{os.pathsep}{os.environ.get('PATH', '')}"

console = Console()

KNOWN_SOCIAL_DOMAINS = [
    "youtube.com", "youtu.be",
    "facebook.com", "fb.watch", "fb.com",
    "instagram.com",
    "tiktok.com",
    "twitter.com", "x.com",
    "reddit.com",
    "vimeo.com",
    "twitch.tv",
]


def _find_ffmpeg_location() -> Optional[str]:
    """Find ffmpeg binary location, checking imageio-ffmpeg, system PATH, executable directory, and app directory."""
    # 1. Check imageio-ffmpeg bundled standalone binary
    try:
        import imageio_ffmpeg
        ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
        if ffmpeg_bin and Path(ffmpeg_bin).is_file():
            p = Path(ffmpeg_bin).parent
            link_name = "ffmpeg.exe" if sys.platform.startswith("win") else "ffmpeg"
            link_path = p / link_name
            if not link_path.exists():
                try:
                    os.symlink(ffmpeg_bin, link_path)
                except Exception:
                    try:
                        shutil.copy2(ffmpeg_bin, link_path)
                    except Exception:
                        pass
            loc_str = str(p)
            if loc_str not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{loc_str}{os.pathsep}{os.environ.get('PATH', '')}"
            return loc_str
    except Exception:
        pass

    exe_dir = Path(sys.executable).parent
    for name in ("ffmpeg.exe", "ffmpeg"):
        if (exe_dir / name).is_file():
            loc_str = str(exe_dir)
            if loc_str not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{loc_str}{os.pathsep}{os.environ.get('PATH', '')}"
            return loc_str

    if hasattr(sys, "_MEIPASS"):
        meipass_dir = Path(sys._MEIPASS)
        for name in ("ffmpeg.exe", "ffmpeg"):
            if (meipass_dir / name).is_file():
                loc_str = str(meipass_dir)
                if loc_str not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = f"{loc_str}{os.pathsep}{os.environ.get('PATH', '')}"
                return loc_str

    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        loc_str = str(Path(sys_ffmpeg).parent)
        if loc_str not in os.environ.get("PATH", ""):
            os.environ["PATH"] = f"{loc_str}{os.pathsep}{os.environ.get('PATH', '')}"
        return loc_str

    # Common macOS / Homebrew / user locations if PATH doesn't include them
    common_paths = [
        Path("/opt/homebrew/bin"),
        Path("/usr/local/bin"),
        Path("/opt/local/bin"),
        Path.home() / ".local/bin",
    ]
    for p in common_paths:
        if (p / "ffmpeg").is_file():
            loc_str = str(p)
            if loc_str not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{loc_str}{os.pathsep}{os.environ.get('PATH', '')}"
            return loc_str

    return None


def _ensure_mp4_compatibility(file_path: str) -> str:
    """Ensure MP4 video and audio streams are compatible with standard native media players (QuickTime, Windows Media Player, iOS, etc.).

    QuickTime and native OS media players require H.264/HEVC video and AAC audio inside MP4 containers.
    If the file contains non-standard codecs like VP9/AV1 or Opus audio, this transcodes
    the incompatible tracks to H.264/AAC with faststart flags.
    """
    if not file_path or not os.path.isfile(file_path):
        return file_path
    if not file_path.lower().endswith(".mp4"):
        return file_path

    _find_ffmpeg_location()
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return file_path

    try:
        proc = subprocess.run(
            ["ffmpeg", "-i", file_path],
            stderr=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            timeout=10,
        )
        err = proc.stderr
        import re
        video_codecs = [c.lower() for c in re.findall(r"Stream #\d+:\d+.*?: Video: ([a-zA-Z0-9_-]+)", err)]
        audio_codecs = [c.lower() for c in re.findall(r"Stream #\d+:\d+.*?: Audio: ([a-zA-Z0-9_-]+)", err)]

        needs_video = any(c in ("vp9", "vp8", "av1", "av01") for c in video_codecs)
        needs_audio = any(c in ("opus", "vorbis", "flac") for c in audio_codecs)

        if not needs_video and not needs_audio:
            return file_path

        tmp_out = f"{file_path}.compat.mp4"
        cmd = ["ffmpeg", "-y", "-i", file_path]
        if needs_video:
            cmd.extend(["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"])
        else:
            cmd.extend(["-c:v", "copy"])

        if needs_audio:
            cmd.extend(["-c:a", "aac", "-b:a", "192k"])
        else:
            cmd.extend(["-c:a", "copy"])

        cmd.extend(["-movflags", "+faststart", tmp_out])
        sub_proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if sub_proc.returncode == 0 and os.path.isfile(tmp_out) and os.path.getsize(tmp_out) > 0:
            shutil.move(tmp_out, file_path)
        elif os.path.isfile(tmp_out):
            os.remove(tmp_out)
    except Exception:
        pass

    return file_path


def _build_base_ydl_opts(
    browser: Optional[str] = None,
    cookie_file: Optional[str] = None,
    proxy: Optional[str] = None,
    user_agent: Optional[str] = None,
    referer: Optional[str] = None,
) -> Dict[str, Any]:
    """Construct common yt-dlp options with JS runtimes and cookie handling."""
    opts: Dict[str, Any] = {
        "remote_components": {"ejs:github": True},
        "format_sort": ["res", "ext:mp4:m4a", "vcodec:h264", "vcodec:vp9", "acodec:m4a", "acodec:aac"],
        "retries": 5,
        "fragment_retries": 5,
        "http_chunk_size": 10485760,
    }

    # Discover and configure supported JS runtimes (Node.js, Deno, Bun)
    if shutil.which("node"):
        opts["js_runtimes"] = {"node": {}}
    elif shutil.which("deno"):
        opts["js_runtimes"] = {"deno": {}}
    elif shutil.which("bun"):
        opts["js_runtimes"] = {"bun": {}}

    # Configure ffmpeg location if detected
    ffmpeg_loc = _find_ffmpeg_location()
    if ffmpeg_loc:
        opts["ffmpeg_location"] = ffmpeg_loc

    # Handle browser cookies (including auto-detection)
    target_browser = browser
    if browser == "auto":
        target_browser = get_best_browser()

    if target_browser:
        opts["cookiesfrombrowser"] = (target_browser,)
    if cookie_file:
        opts["cookiefile"] = cookie_file
    if proxy is not None:
        opts["proxy"] = proxy

    if user_agent or referer:
        headers = {}
        if user_agent:
            headers["User-Agent"] = user_agent
        if referer:
            headers["Referer"] = referer
        opts["http_headers"] = headers

    return opts


def _is_dead_local_proxy_error(err_str: str) -> bool:
    """Return True when the error indicates a stopped/unreachable local loopback proxy."""
    low = err_str.lower()
    is_proxy = ("unable to connect to proxy" in low) or ("proxyerror" in low)
    is_refused = "connection refused" in low
    is_local = any(h in low for h in ("127.0.0.1", "localhost", "::1"))
    return is_proxy and is_refused and is_local


class DownloadEngine:
    """Unified engine for media extraction and downloading across any platform or link."""

    def __init__(self, console_instance: Optional[Console] = None):
        self.console = console_instance or console

    def get_media_info(
        self,
        url: str,
        browser: Optional[str] = None,
        cookie_file: Optional[str] = None,
        proxy: Optional[str] = None,
        user_agent: Optional[str] = None,
        referer: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Extract metadata and formats for any given URL.

        Falls back to webpage scraping and direct HTTP probing if yt-dlp does not support the URL.
        """
        # Specialized TikTok handler (watermark-free videos & photo posts)
        if is_tiktok_url(url):
            try:
                tt = TikTokDownloader()
                tt_info = tt.get_info(url)
                if tt_info:
                    return tt_info
            except Exception:
                pass

        # Specialized Facebook handler (videos, reels, and mobile share links)
        if is_facebook_url(url):
            try:
                fb = FacebookDownloader()
                fb_info = fb.get_info(url, browser=browser, cookie_file=cookie_file)
                if fb_info:
                    return fb_info
            except Exception:
                pass

        # Specialized YouTube handler (Shorts, vertical videos, and client fallback)
        if is_youtube_url(url):
            try:
                yt = YouTubeDownloader()
                yt_info = yt.get_info(
                    url,
                    browser=browser,
                    cookie_file=cookie_file,
                    proxy=proxy,
                    user_agent=user_agent,
                    referer=referer,
                )
                if yt_info:
                    return yt_info
            except Exception:
                pass

        target_info_url = normalize_youtube_url(url) if is_youtube_url(url) else url
        ydl_opts = _build_base_ydl_opts(
            browser=browser,
            cookie_file=cookie_file,
            proxy=proxy,
            user_agent=user_agent,
            referer=referer,
        )
        if is_youtube_url(url):
            has_cookies = bool(ydl_opts.get("cookiesfrombrowser") or ydl_opts.get("cookiefile"))
            ext_args = ydl_opts.setdefault("extractor_args", {})
            if not has_cookies:
                ext_args["youtube"] = {
                    "player_client": ["android_vr", "web"],
                }
            ext_args["youtubetab"] = {
                "skip": ["authcheck"],
            }
        ydl_opts.update({
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "skip_download": True,
        })

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(target_info_url, download=False)
                if info:
                    if is_youtube_shorts_url(url):
                        info["is_youtube_shorts"] = True
                        info["is_short"] = True
                    elif is_youtube_url(url):
                        w = info.get("width") or 0
                        h = info.get("height") or 0
                        dur = info.get("duration") or 0
                        if h > w and 0 < dur <= 180:
                            info["is_youtube_shorts"] = True
                            info["is_short"] = True
                    entries = info.get("entries")
                    if entries is not None:
                        if not isinstance(entries, list):
                            entries = list(entries)
                            info["entries"] = entries
                        info["is_playlist"] = True
                        info["playlist_count"] = len(entries)
                    elif info.get("_type") == "playlist":
                        info["is_playlist"] = True
                    else:
                        info["is_playlist"] = False
                    return info
        except Exception as e:
            err_str = str(e).lower()
            if proxy is None and _is_dead_local_proxy_error(err_str):
                self.console.print("\n[yellow]⚠ Local system proxy is unreachable (connection refused). Retrying with direct connection...[/yellow]")
                direct_info = self.get_media_info(
                    url=url,
                    browser=browser,
                    cookie_file=cookie_file,
                    proxy="",
                    user_agent=user_agent,
                    referer=referer,
                )
                if isinstance(direct_info, dict):
                    direct_info["_proxy_bypassed"] = True
                return direct_info

            if any(k in err_str for k in ["login required", "bot", "confirm you're not a bot", "private video", "sign in", "401", "403", "forbidden"]):
                # Try auto-detecting browser cookies if not already specified
                if not browser or browser == "auto":
                    best_b = get_best_browser()
                    if best_b:
                        self.console.print(f"\n[cyan]Detected {best_b.capitalize()} session cookies. Retrying with {best_b}...[/cyan]")
                        return self.get_media_info(
                            url=url,
                            browser=best_b,
                            cookie_file=cookie_file,
                            proxy=proxy,
                            user_agent=user_agent,
                            referer=referer,
                        )
                self.console.print("\n[bold yellow]⚠ Authentication or anti-bot verification required.[/bold yellow]")
                self.console.print("[dim]Tip: Pass cookies from your browser, e.g. --browser firefox (or chrome, brave)[/dim]")

            # Isolate known social platforms from falling back to arbitrary scrapers
            if any(domain in url.lower() for domain in KNOWN_SOCIAL_DOMAINS):
                raise RuntimeError(f"Could not extract info from URL: {e}")

        # 2. Try scraping embedded videos from arbitrary webpage
        try:
            scraper = WebpageVideoScraper(headers={"User-Agent": user_agent} if user_agent else None)
            candidates = scraper.find_videos(url)
            if candidates:
                for candidate in candidates:
                    cand_url = candidate["url"]
                    try:
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            cand_info = ydl.extract_info(cand_url, download=False)
                            if cand_info:
                                cand_info["is_scraped"] = True
                                cand_info["scraped_source"] = candidate["source"]
                                return cand_info
                    except Exception:
                        continue

                # If yt-dlp didn't parse candidate, return first candidate as direct stream
                first_cand = candidates[0]
                return {
                    "id": "embedded_media",
                    "title": f"Embedded Video ({first_cand['source']})",
                    "url": first_cand["url"],
                    "is_direct": True,
                    "is_playlist": False,
                    "formats": [],
                }
        except Exception:
            pass

        # 3. Fallback inspection for direct HTTP/HTTPS media files
        try:
            import requests

            req_headers = {"User-Agent": user_agent or "Mozilla/5.0"}
            if referer:
                req_headers["Referer"] = referer

            head = requests.head(
                url,
                allow_redirects=True,
                timeout=15,
                headers=req_headers,
            )
            size = int(head.headers.get("content-length", 0)) or None
            content_type = head.headers.get("content-type", "application/octet-stream")
            from simple_downloader.utils import get_filename_from_headers_or_url

            filename = get_filename_from_headers_or_url(url, head.headers)

            return {
                "id": "direct_stream",
                "title": filename,
                "url": url,
                "filesize": size,
                "content_type": content_type,
                "is_direct": True,
                "is_playlist": False,
                "formats": [],
            }
        except Exception as e:
            raise RuntimeError(f"Could not extract info from URL: {e}")

    def list_formats(self, info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse formats list into clean, deduplicated video and audio options."""
        formats = info.get("formats") or []
        parsed = []
        for f in formats:
            vcodec = f.get("vcodec", "none")
            acodec = f.get("acodec", "none")
            is_video = vcodec != "none"
            is_audio = acodec != "none"
            height = f.get("height")
            filesize = f.get("filesize") or f.get("filesize_approx")

            note = f.get("format_note", "")
            ext = f.get("ext", "")
            fid = f.get("format_id", "")
            tbr = f.get("tbr")
            fps = f.get("fps")

            parsed.append(
                {
                    "format_id": fid,
                    "ext": ext,
                    "resolution": f"{f.get('width', '?')}x{height}" if height else note or "audio only",
                    "height": height or 0,
                    "is_video": is_video,
                    "is_audio": is_audio,
                    "fps": fps,
                    "vcodec": vcodec if is_video else None,
                    "acodec": acodec if is_audio else None,
                    "filesize": filesize,
                    "tbr": tbr,
                    "format_str": f.get("format", ""),
                }
            )
        return parsed

    def download(
        self,
        url: str,
        output_path: Optional[str] = None,
        output_dir: Optional[str] = "downloads",
        quality: Optional[str] = "best",
        format_id: Optional[str] = None,
        audio_only: bool = False,
        audio_format: str = "mp3",
        audio_quality: str = "320",
        video_format: Optional[str] = None,
        rate_limit: Optional[int] = None,
        subtitles: bool = False,
        sub_lang: str = "en",
        embed_subs: bool = False,
        embed_thumbnail: bool = False,
        embed_metadata: bool = False,
        playlist: bool = False,
        playlist_items: Optional[str] = None,
        browser: Optional[str] = None,
        cookie_file: Optional[str] = None,
        proxy: Optional[str] = None,
        user_agent: Optional[str] = None,
        referer: Optional[str] = None,
        show_progress: bool = True,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Optional[str]:
        """Execute the download using the most appropriate engine."""
        # 1. Inspect URL info
        info = None
        try:
            info = self.get_media_info(
                url,
                browser=browser,
                cookie_file=cookie_file,
                proxy=proxy,
                user_agent=user_agent,
                referer=referer,
            )
        except Exception:
            pass

        # Specialized TikTok handler (watermark-free videos & photo posts)
        if info and info.get("is_tiktok"):
            try:
                tt = TikTokDownloader()
                return tt.download(
                    info=info,
                    output_path=output_path,
                    output_dir=output_dir or "downloads",
                    audio_only=audio_only,
                    audio_format=audio_format,
                    audio_quality=audio_quality,
                    rate_limit=rate_limit,
                    show_progress=show_progress,
                )
            except Exception as e:
                self.console.print(f"[yellow]TikTok watermark-free download failed: {e}. Trying fallback...[/yellow]")

        # If info indicated direct stream or scraper extracted an embedded stream URL
        if info and info.get("is_direct"):
            target_download_url = info.get("url") or url
            if format_id and info.get("formats"):
                for fmt in info["formats"]:
                    if fmt.get("format_id") == format_id:
                        target_download_url = fmt.get("url") or target_download_url
                        break
            elif quality and info.get("formats"):
                if str(quality).lower() in ("sd", "worst", "low", "360p", "480p"):
                    for fmt in info["formats"]:
                        if fmt.get("format_id") == "sd":
                            target_download_url = fmt.get("url") or target_download_url
                            break

            if not output_path and info.get("title") and info.get("title") not in ("direct_stream", "embedded_media"):
                safe_title = sanitize_filename(info.get("title"))[:120].strip(" ._-")
                if safe_title:
                    output_path = f"{safe_title}.mp4"

            downloader = DirectDownloader(rate_limit=rate_limit)
            if audio_only:
                import tempfile
                import subprocess
                import shutil

                temp_dir = tempfile.mkdtemp(prefix="vdown_audio_")
                try:
                    temp_file = downloader.download(
                        url=target_download_url,
                        output_dir=temp_dir,
                        show_progress=show_progress,
                    )
                    dest_dir = Path(output_dir or "downloads").expanduser().resolve()
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    if output_path:
                        final_name = Path(output_path).name
                    else:
                        stem = Path(temp_file).stem
                        final_name = f"{stem}.{audio_format}"
                    final_path = dest_dir / final_name

                    if shutil.which("ffmpeg"):
                        cmd = ["ffmpeg", "-y", "-i", temp_file, "-vn"]
                        if audio_format.lower() == "flac":
                            cmd += ["-c:a", "flac"]
                        elif audio_format.lower() == "wav":
                            cmd += ["-c:a", "pcm_s16le"]
                        elif audio_format.lower() == "mp3":
                            q = audio_quality.rstrip("kK") if audio_quality else "320"
                            cmd += ["-c:a", "libmp3lame", "-b:a", f"{q}k"]
                        elif audio_format.lower() in ("m4a", "aac"):
                            q = audio_quality.rstrip("kK") if audio_quality else "320"
                            cmd += ["-c:a", "aac", "-b:a", f"{q}k"]
                        elif audio_format.lower() == "opus":
                            q = audio_quality.rstrip("kK") if audio_quality else "320"
                            cmd += ["-c:a", "libopus", "-b:a", f"{q}k"]
                        else:
                            cmd += ["-c:a", "copy"]
                        cmd.append(str(final_path))
                        proc = subprocess.run(cmd, capture_output=True, text=True)
                        if proc.returncode == 0:
                            return str(final_path)

                    # Fallback if ffmpeg is unavailable or failed
                    shutil.move(temp_file, str(final_path))
                    return str(final_path)
                finally:
                    shutil.rmtree(temp_dir, ignore_errors=True)
            else:
                return downloader.download(
                    url=target_download_url,
                    output_path=output_path,
                    output_dir=output_dir or "downloads",
                    show_progress=show_progress,
                )

        # 2. Build yt-dlp options
        target_dl_url = (info.get("normalized_url") if info else None) or (normalize_youtube_url(url) if is_youtube_url(url) else url)
        dest_dir = Path(output_dir or "downloads").expanduser().resolve()
        dest_dir.mkdir(parents=True, exist_ok=True)

        if output_path:
            p = Path(output_path).expanduser()
            if p.is_absolute() or len(p.parts) > 1:
                base_target = p.parent
                stem_name = p.stem
                full_name = p.name
            else:
                base_target = dest_dir
                stem_name = p.stem
                full_name = p.name

            if audio_only and p.suffix.lower().lstrip(".") == audio_format.lower():
                out_template = str(base_target / stem_name)
            elif video_format and p.suffix.lower().lstrip(".") == video_format.lower():
                out_template = str(base_target / stem_name)
            else:
                out_template = str(base_target / full_name)
        elif playlist:
            if audio_only:
                out_template = str(dest_dir / "%(playlist_title,playlist|Playlist)s/%(playlist_index|0)02d - %(title).200B.%(ext)s")
            else:
                out_template = str(dest_dir / "%(playlist_title,playlist|Playlist)s/%(playlist_index|0)02d - %(title).200B [%(id)s].%(ext)s")
        else:
            out_template = str(dest_dir / "%(title).200B [%(id)s].%(ext)s")

        effective_proxy = "" if (proxy is None and info and info.get("_proxy_bypassed")) else proxy
        ydl_opts = _build_base_ydl_opts(
            browser=browser,
            cookie_file=cookie_file,
            proxy=effective_proxy,
            user_agent=user_agent,
            referer=referer,
        )
        if is_youtube_url(url) or (info and is_youtube_url(info.get("webpage_url", ""))):
            # android / android_vr clients do not support cookies in yt-dlp; when cookies are
            # active, forcing them causes yt-dlp to skip them and fall back to "web"-only 360p.
            # Let yt-dlp use its cookie-capable default clients (web_creator, tv, web) when
            # authenticated, and keep android/android_vr for unauthenticated requests.
            has_cookies = bool(ydl_opts.get("cookiesfrombrowser") or ydl_opts.get("cookiefile"))
            ext_args = ydl_opts.setdefault("extractor_args", {})
            if not has_cookies:
                if audio_only:
                    ext_args["youtube"] = {
                        "player_client": ["android", "web"],
                    }
                else:
                    ext_args["youtube"] = {
                        "player_client": ["android_vr", "web"],
                    }
            ext_args["youtubetab"] = {
                "skip": ["authcheck"],
            }
        ydl_opts.update({
            "outtmpl": out_template,
            "quiet": True,
            "noprogress": True,
            "no_warnings": True,
            "noplaylist": not playlist,
        })

        if playlist_items:
            ydl_opts["playlist_items"] = playlist_items

        if rate_limit:
            ydl_opts["ratelimit"] = rate_limit

        # Format / Quality selection string
        if format_id:
            ydl_opts["format"] = format_id
        elif audio_only:
            # For YouTube, fallback to format 18 if separate DASH audio streams are unavailable or 403-restricted
            if is_youtube_url(url) or (info and is_youtube_url(info.get("webpage_url", ""))):
                ydl_opts["format"] = "bestaudio/18/best"
            else:
                ydl_opts["format"] = "bestaudio/best"
            preferred_q = audio_quality.rstrip("kK") if audio_quality else "320"
            pp: Dict[str, Any] = {
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_format,
            }
            if audio_format.lower() not in ("flac", "wav"):
                pp["preferredquality"] = preferred_q
            ydl_opts["postprocessors"] = [pp]
        elif (info and info.get("is_youtube_shorts")) or is_youtube_shorts_url(url):
            # Format selection optimized for vertical YouTube Shorts
            ydl_opts["format"] = get_shorts_format_selector(quality)
        else:
            # Video quality logic
            quality_map = {
                "4k": "bestvideo[height<=2160]+bestaudio/bestvideo[width<=2160]+bestaudio/best[height<=2160]/best[width<=2160]/best",
                "2160p": "bestvideo[height<=2160]+bestaudio/bestvideo[width<=2160]+bestaudio/best[height<=2160]/best[width<=2160]/best",
                "1440p": "bestvideo[height<=1440]+bestaudio/bestvideo[width<=1440]+bestaudio/best[height<=1440]/best[width<=1440]/best",
                "1080p": "bestvideo[height<=1080]+bestaudio/bestvideo[width<=1080]+bestaudio/best[height<=1080]/best[width<=1080]/best",
                "720p": "bestvideo[height<=720]+bestaudio/bestvideo[width<=720]+bestaudio/best[height<=720]/best[width<=720]/best",
                "480p": "bestvideo[height<=480]+bestaudio/bestvideo[width<=480]+bestaudio/best[height<=480]/best[width<=480]/best",
                "360p": "bestvideo[height<=360]+bestaudio/bestvideo[width<=360]+bestaudio/best[height<=360]/best[width<=360]/best",
                "worst": "worstvideo+worstaudio/worst",
                "best": "bestvideo+bestaudio/best",
            }
            ydl_opts["format"] = quality_map.get(
                (quality or "best").lower(),
                "bestvideo+bestaudio/best"
            )

        # Merge container
        if video_format and not audio_only:
            ydl_opts["merge_output_format"] = video_format
        elif not audio_only:
            ydl_opts["merge_output_format"] = "mp4"

        # Subtitles
        if subtitles or embed_subs:
            ydl_opts["writesubtitles"] = True
            ydl_opts["subtitleslangs"] = [sub_lang]
            if embed_subs:
                if "postprocessors" not in ydl_opts:
                    ydl_opts["postprocessors"] = []
                ydl_opts["postprocessors"].append(
                    {"key": "FFmpegEmbedSubtitle"}
                )

        # Thumbnail embedding
        if embed_thumbnail:
            ydl_opts["writethumbnail"] = True
            if "postprocessors" not in ydl_opts:
                ydl_opts["postprocessors"] = []
            ydl_opts["postprocessors"].append({"key": "EmbedThumbnail"})
        # Metadata embedding
        if embed_metadata:
            if "postprocessors" not in ydl_opts:
                ydl_opts["postprocessors"] = []
            ydl_opts["postprocessors"].append({"key": "FFmpegMetadata"})

        # Rich progress bar setup
        last_file_downloaded = None
        downloaded_files: List[str] = []
        progress = None
        task_tracker: Dict[str, Any] = {}

        def ydl_progress_hook(d: Dict[str, Any]):
            nonlocal last_file_downloaded
            status = d.get("status")

            if status == "downloading":
                raw_fn = d.get("filename") or "Media"
                filename = Path(raw_fn).name
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes", 0)
                speed = d.get("speed")
                eta = d.get("eta")

                # Show [playlist_index/n_entries] prefix for playlists
                info_dict = d.get("info_dict") or {}
                p_idx = info_dict.get("playlist_index")
                p_count = info_dict.get("n_entries") or info_dict.get("playlist_count")
                prefix = f"[{p_idx}/{p_count}] " if p_idx and p_count else ""
                task_label = f"{prefix}{filename}"

                if progress is not None:
                    if "task_id" not in task_tracker:
                        task_tracker["task_id"] = progress.add_task(
                            task_label,
                            total=total,
                            completed=downloaded,
                            speed=speed,
                            eta=eta,
                        )
                        task_tracker["current_fn"] = filename
                    elif task_tracker.get("current_fn") != filename:
                        task_tracker["current_fn"] = filename
                        progress.reset(
                            task_tracker["task_id"],
                            description=task_label,
                            total=total,
                            completed=downloaded,
                        )
                    else:
                        progress.update(
                            task_tracker["task_id"],
                            description=task_label,
                            total=total,
                            completed=downloaded,
                            speed=speed,
                            eta=eta,
                        )

            if progress_callback:
                try:
                    progress_callback(d)
                except Exception:
                    pass

            if status == "finished":
                fn = d.get("filename")
                if fn:
                    last_file_downloaded = fn
                    if fn not in downloaded_files:
                        downloaded_files.append(fn)
                if progress is not None and "task_id" in task_tracker:
                    label = "Extracting Audio..." if audio_only else "Processing / Merging..."
                    progress.update(
                        task_tracker["task_id"],
                        description=label,
                    )

        def ydl_postprocessor_hook(d: Dict[str, Any]):
            nonlocal last_file_downloaded
            if d.get("status") == "finished":
                filepath = d.get("filepath") or d.get("info_dict", {}).get("filepath")
                if filepath:
                    last_file_downloaded = filepath
                    if filepath not in downloaded_files:
                        downloaded_files.append(filepath)
            if progress_callback:
                try:
                    progress_callback(d)
                except Exception:
                    pass

        ydl_opts["postprocessor_hooks"] = [ydl_postprocessor_hook]
        ydl_opts["progress_hooks"] = [ydl_progress_hook]

        try:
            if show_progress:
                from simple_downloader.progress import create_download_progress

                progress = create_download_progress(show_progress=True)

                with progress:
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ret_code = ydl.download([target_dl_url])
                        if isinstance(ret_code, int) and ret_code != 0:
                            raise RuntimeError(f"Download failed with exit code {ret_code}")
            else:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ret_code = ydl.download([target_dl_url])
                    if isinstance(ret_code, int) and ret_code != 0:
                        raise RuntimeError(f"Download failed with exit code {ret_code}")

            if playlist and downloaded_files:
                if len(downloaded_files) > 1:
                    common_dir = os.path.dirname(downloaded_files[0])
                    return common_dir if common_dir and os.path.isdir(common_dir) else last_file_downloaded
                return downloaded_files[0]

            final_file = None
            if last_file_downloaded and os.path.exists(last_file_downloaded):
                final_file = last_file_downloaded
            elif downloaded_files:
                for f in reversed(downloaded_files):
                    if os.path.exists(f):
                        final_file = f
                        break

            # Fallback: check for newest non-temporary file in dest_dir
            if not final_file:
                try:
                    candidates = [p for p in dest_dir.iterdir() if p.is_file() and not p.name.endswith(".part") and not p.name.endswith(".ytdl")]
                    if candidates:
                        newest = max(candidates, key=lambda p: p.stat().st_mtime)
                        final_file = str(newest)
                except Exception:
                    pass

            if final_file and not audio_only and str(final_file).lower().endswith(".mp4"):
                final_file = _ensure_mp4_compatibility(str(final_file))

            return final_file or last_file_downloaded

        except Exception as e:
            err_str = str(e).lower()
            if proxy is None and _is_dead_local_proxy_error(err_str):
                self.console.print("\n[yellow]⚠ Local system proxy is unreachable (connection refused). Retrying download with direct connection...[/yellow]")
                return self.download(
                    url=url,
                    output_path=output_path,
                    output_dir=output_dir,
                    quality=quality,
                    format_id=format_id,
                    audio_only=audio_only,
                    audio_format=audio_format,
                    audio_quality=audio_quality,
                    video_format=video_format,
                    rate_limit=rate_limit,
                    subtitles=subtitles,
                    sub_lang=sub_lang,
                    embed_subs=embed_subs,
                    embed_thumbnail=embed_thumbnail,
                    embed_metadata=embed_metadata,
                    playlist=playlist,
                    playlist_items=playlist_items,
                    browser=browser,
                    cookie_file=cookie_file,
                    proxy="",
                    user_agent=user_agent,
                    referer=referer,
                    show_progress=show_progress,
                    progress_callback=progress_callback,
                )

            is_yt = is_youtube_url(url) or (info and is_youtube_url(info.get("webpage_url", "")))
            is_forbidden = any(k in err_str for k in ["403", "forbidden"])

            # 1. Automatic fallback for YouTube 403 Forbidden errors (restricted DASH streams)
            if is_yt and is_forbidden and not getattr(self, "_in_youtube_403_fallback", False):
                self._in_youtube_403_fallback = True
                try:
                    self.console.print("\n[bold yellow]⚠ YouTube stream was restricted (HTTP 403 Forbidden). Retrying with progressive fallback stream...[/bold yellow]")
                    return self.download(
                        url=url,
                        output_path=output_path,
                        output_dir=output_dir,
                        quality="worst" if not audio_only else quality,
                        format_id="18" if not audio_only else None,
                        audio_only=audio_only,
                        audio_format=audio_format,
                        audio_quality=audio_quality,
                        video_format=video_format,
                        rate_limit=rate_limit,
                        subtitles=subtitles,
                        sub_lang=sub_lang,
                        embed_subs=embed_subs,
                        embed_thumbnail=embed_thumbnail,
                        embed_metadata=embed_metadata,
                        playlist=playlist,
                        playlist_items=playlist_items,
                        browser=None if browser == "auto" else browser,
                        cookie_file=cookie_file,
                        proxy=proxy,
                        user_agent=user_agent,
                        referer=referer,
                        show_progress=show_progress,
                        progress_callback=progress_callback,
                    )
                finally:
                    self._in_youtube_403_fallback = False

            if any(k in err_str for k in ["login required", "bot", "confirm you're not a bot", "private video", "sign in", "401", "403", "forbidden"]):
                # Try auto-detecting browser cookies if not explicitly configured
                if not browser or browser == "auto":
                    best_b = get_best_browser()
                    if best_b:
                        self.console.print(f"\n[bold cyan]🔄 Detected {best_b.capitalize()} session cookies. Automatically retrying with {best_b}...[/bold cyan]")
                        return self.download(
                            url=url,
                            output_path=output_path,
                            output_dir=output_dir,
                            quality=quality,
                            format_id=format_id,
                            audio_only=audio_only,
                            audio_format=audio_format,
                            audio_quality=audio_quality,
                            video_format=video_format,
                            rate_limit=rate_limit,
                            subtitles=subtitles,
                            sub_lang=sub_lang,
                            embed_subs=embed_subs,
                            embed_thumbnail=embed_thumbnail,
                            embed_metadata=embed_metadata,
                            playlist=playlist,
                            playlist_items=playlist_items,
                            browser=best_b,
                            cookie_file=cookie_file,
                            proxy=proxy,
                            user_agent=user_agent,
                            referer=referer,
                            show_progress=show_progress,
                            progress_callback=progress_callback,
                        )
                self.console.print("\n[bold yellow]⚠ This platform requires authentication or session cookies.[/bold yellow]")
                self.console.print("[dim]Tip: Retry with your browser session, e.g.:[/dim]")
                self.console.print("  [cyan]vdown \"<link>\" --browser firefox[/cyan]")
                self.console.print("  [cyan]vdown \"<link>\" --browser chrome[/cyan]")
                self.console.print("  [cyan]vdown \"<link>\" --browser brave[/cyan]\n")

            # Isolate social media platforms: never fall through to scraper or direct downloader
            if any(domain in url.lower() for domain in KNOWN_SOCIAL_DOMAINS):
                raise e

            # Fallback: Try webpage video scraper (only for arbitrary blog/news sites)
            scraper = WebpageVideoScraper(headers={"User-Agent": user_agent} if user_agent else None)
            candidates = scraper.find_videos(url)
            if candidates:
                self.console.print(f"[yellow]Searching embedded videos on page... found {len(candidates)} candidates.[/yellow]")
                for cand in candidates:
                    try:
                        return self.download(
                            url=cand["url"],
                            output_path=output_path,
                            output_dir=output_dir or "downloads",
                            quality=quality,
                            format_id=format_id,
                            audio_only=audio_only,
                            audio_format=audio_format,
                            video_format=video_format,
                            rate_limit=rate_limit,
                            show_progress=show_progress,
                            progress_callback=progress_callback,
                        )
                    except Exception:
                        continue

            # Fallback: Direct HTTP downloader (ONLY for direct media file URLs)
            if is_direct_media_url(url):
                self.console.print("[yellow]Trying direct HTTP streaming downloader...[/yellow]")
                downloader = DirectDownloader(rate_limit=rate_limit)
                return downloader.download(
                    url=url,
                    output_path=output_path,
                    output_dir=output_dir or "downloads",
                    show_progress=show_progress,
                )
            raise e

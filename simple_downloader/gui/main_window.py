"""Main Window implementation for VDown Desktop Application (Liquid Glass + Animations)."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QUrl,
    QVariantAnimation,
)
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from simple_downloader import __version__
from simple_downloader.browser_cookies import detect_available_browsers
from simple_downloader.gui.icons import render_icon
from simple_downloader.gui.resources import get_app_icon, get_app_pixmap
from simple_downloader.gui.styles import DARK_THEME_QSS, SLATE_LIGHT_QSS
from simple_downloader.gui.widgets import (
    GlassComboBox,
    GlassModalDialog,
    InspectingLoaderCard,
    PlaylistTrackDelegate,
    SlidingSegmentedControl,
    ThemeTransitionOverlay,
    fade_in_widget,
)
from simple_downloader.gui.workers import DownloadWorker, InspectWorker
from simple_downloader.utils import format_bytes, format_duration


HISTORY_FILE = Path.home() / ".vdown" / "history.json"
SETTINGS_FILE = Path.home() / ".vdown" / "settings.json"
THUMBNAILS_DIR = Path.home() / ".vdown" / "thumbnails"


def _format_display_title(raw_title: str, max_chars: int = 96) -> str:
    """Clean up multi-line social captions and smart-clamp to a tidy 2-line display title."""
    cleaned = " ".join((raw_title or "").split()).strip()
    if not cleaned:
        return "Unknown Media"
    if len(cleaned) <= max_chars:
        return cleaned
    cutoff = cleaned[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-_·|")
    if len(cutoff) < max_chars // 2:
        cutoff = cleaned[:max_chars].rstrip()
    return f"{cutoff}..."


def _elide_inline_text(text: str, max_chars: int = 62) -> str:
    """Shorten long single-line filenames cleanly with an ellipsis."""
    cleaned = " ".join((text or "").split()).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return f"{cleaned[:max_chars - 1].rstrip()}…"


def _indices_to_range_str(indices: List[int]) -> str:
    """Convert a list of 1-based indices into compact yt-dlp range syntax (e.g. '1-3,5,7-8')."""
    unique = sorted({int(i) for i in indices if int(i) > 0})
    if not unique:
        return ""

    ranges: List[str] = []
    start = prev = unique[0]
    for num in unique[1:]:
        if num == prev + 1:
            prev = num
        else:
            ranges.append(f"{start}-{prev}" if start != prev else str(start))
            start = prev = num
    ranges.append(f"{start}-{prev}" if start != prev else str(start))
    return ",".join(ranges)


def _parse_range_str(range_text: str, max_index: int) -> List[int]:
    """Parse yt-dlp style 1-based range syntax (e.g. '1, 3-5, 10, 12-end') into sorted indices."""
    if not range_text or max_index <= 0:
        return []

    selected = set()
    for raw_part in range_text.split(","):
        part = raw_part.strip().lower()
        if not part:
            continue
        if "-" in part:
            pieces = part.split("-", 1)
            left_str, right_str = pieces[0].strip(), pieces[1].strip()
            try:
                start = int(left_str) if left_str else 1
                end = max_index if right_str in ("", "end") else int(right_str)
            except ValueError:
                continue
            if start > end:
                start, end = end, start
            start = max(1, start)
            end = min(max_index, end)
            for idx in range(start, end + 1):
                selected.add(idx)
        else:
            try:
                idx = int(part)
            except ValueError:
                continue
            if 1 <= idx <= max_index:
                selected.add(idx)
    return sorted(selected)


def _extract_dominant_color(img_bytes: Optional[bytes]) -> Optional[QColor]:
    """Extract a rich, vibrant accent color from thumbnail bytes for the adaptive ambient glow."""
    if not img_bytes:
        return None
    img = QImage()
    if not img.loadFromData(img_bytes) or img.isNull():
        return None
    small = img.scaled(16, 16, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    best_color: Optional[QColor] = None
    best_score = -1.0
    for y in range(small.height()):
        for x in range(small.width()):
            c = small.pixelColor(x, y)
            h, s, v, _ = c.getHsv()
            if h < 0 or v < 55 or s < 35:
                continue
            score = (s / 255.0) * 1.4 + (v / 255.0) * 0.6
            if score > best_score:
                best_score = score
                best_color = QColor.fromHsv(h, min(230, max(120, s)), min(235, max(150, v)))
    return best_color


def _make_rounded_thumbnail(
    img_bytes: Optional[bytes],
    width: int = 236,
    height: int = 133,
    is_playlist: bool = False,
    is_audio: bool = False,
    corner_radius: float = 14.0,
    show_badge: bool = True,
) -> QPixmap:
    """Render a rounded-corner 16:9 media thumbnail or lush studio artwork."""
    scale = 2
    pw, ph = width * scale, height * scale
    target = QPixmap(pw, ph)
    target.fill(Qt.GlobalColor.transparent)

    painter = QPainter(target)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.scale(scale, scale)

    clip_path = QPainterPath()
    clip_path.addRoundedRect(QRectF(0, 0, width, height), corner_radius, corner_radius)
    painter.setClipPath(clip_path)

    loaded_src = False
    if img_bytes:
        src = QPixmap()
        if src.loadFromData(img_bytes) and not src.isNull():
            scaled = src.scaled(
                pw,
                ph,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            sx = max(0, (scaled.width() - pw) // 2)
            sy = max(0, (scaled.height() - ph) // 2)
            painter.drawPixmap(QRectF(0, 0, width, height), scaled, QRectF(sx, sy, pw, ph))
            loaded_src = True

    if not loaded_src:
        grad = QLinearGradient(0, 0, width, height)
        if is_audio:
            grad.setColorAt(0.0, QColor("#0f172a"))
            grad.setColorAt(0.55, QColor("#0e7490"))
            grad.setColorAt(1.0, QColor("#10b981"))
        else:
            grad.setColorAt(0.0, QColor("#0f172a"))
            grad.setColorAt(0.55, QColor("#1d4ed8"))
            grad.setColorAt(1.0, QColor("#0ea5e9"))
        painter.fillRect(0, 0, width, height, grad)

        cx, cy = width / 2.0, height / 2.0
        glyph_scale = min(width / 236.0, height / 133.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 26))
        painter.drawEllipse(QPointF(cx, cy), 28 * glyph_scale, 28 * glyph_scale)

        if is_playlist:
            painter.setPen(
                QPen(
                    QColor(255, 255, 255, 230),
                    max(1.2, 2.2 * glyph_scale),
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                )
            )
            painter.drawLine(QPointF(cx - 22 * glyph_scale, cy - 10 * glyph_scale), QPointF(cx + 6 * glyph_scale, cy - 10 * glyph_scale))
            painter.drawLine(QPointF(cx - 22 * glyph_scale, cy), QPointF(cx + 6 * glyph_scale, cy))
            painter.drawLine(QPointF(cx - 22 * glyph_scale, cy + 10 * glyph_scale), QPointF(cx - 4 * glyph_scale, cy + 10 * glyph_scale))
            tri = QPolygonF([
                QPointF(cx + 12 * glyph_scale, cy - 5 * glyph_scale),
                QPointF(cx + 12 * glyph_scale, cy + 12 * glyph_scale),
                QPointF(cx + 25 * glyph_scale, cy + 3.5 * glyph_scale),
            ])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 245))
            painter.drawPolygon(tri)
        else:
            tri = QPolygonF([
                QPointF(cx - 5 * glyph_scale, cy - 9 * glyph_scale),
                QPointF(cx - 5 * glyph_scale, cy + 9 * glyph_scale),
                QPointF(cx + 11 * glyph_scale, cy),
            ])
            painter.setBrush(QColor(255, 255, 255, 245))
            painter.drawPolygon(tri)

    if is_playlist and show_badge and width >= 140:
        badge_rect = QRectF(width - 74, height - 26, 64, 19)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(9, 11, 16, 205))
        painter.drawRoundedRect(badge_rect, 7.0, 7.0)
        painter.setPen(QColor("#f8fafc"))
        badge_font = QFont()
        badge_font.setPointSize(7)
        badge_font.setBold(True)
        painter.setFont(badge_font)
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, "PLAYLIST")

    painter.setClipping(False)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor(255, 255, 255, 36), 1.0))
    painter.drawRoundedRect(QRectF(0.5, 0.5, width - 1.0, height - 1.0), corner_radius, corner_radius)

    painter.end()
    target.setDevicePixelRatio(scale)
    return target


def _cache_thumbnail_bytes(filepath: str, img_bytes: Optional[bytes]) -> Optional[str]:
    """Save thumbnail bytes into ~/.vdown/thumbnails and return its path."""
    if not img_bytes:
        return None
    try:
        THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(str(filepath).encode("utf-8")).hexdigest()[:16]
        dst = THUMBNAILS_DIR / f"{key}.jpg"
        dst.write_bytes(img_bytes)
        return str(dst)
    except Exception:
        return None


def _load_or_extract_library_thumb_bytes(item: Dict[str, Any]) -> Optional[bytes]:
    """Return cached thumbnail bytes for a library item, extracting a frame via ffmpeg if needed."""
    thumb_path = item.get("thumbnail")
    if thumb_path and Path(thumb_path).is_file():
        try:
            return Path(thumb_path).read_bytes()
        except Exception:
            pass

    media_path = item.get("path", "")
    if not media_path:
        return None
    p = Path(media_path)
    if not p.exists():
        return None

    # Check deterministic cache path first
    key = hashlib.sha256(str(media_path).encode("utf-8")).hexdigest()[:16]
    cached = THUMBNAILS_DIR / f"{key}.jpg"
    if cached.is_file():
        try:
            return cached.read_bytes()
        except Exception:
            pass

    # For video files without a cached thumbnail, extract 1 quick frame via ffmpeg
    video_target: Optional[Path] = None
    video_exts = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi"}
    if p.is_file() and p.suffix.lower() in video_exts:
        video_target = p
    elif p.is_dir():
        for child in sorted(p.iterdir()):
            if child.is_file() and child.suffix.lower() in video_exts:
                video_target = child
                break

    if video_target and shutil.which("ffmpeg"):
        try:
            THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss", "00:00:02",
                    "-i", str(video_target),
                    "-frames:v", "1",
                    "-vf", "scale=240:-1",
                    str(cached),
                ],
                capture_output=True,
                timeout=3,
            )
            if proc.returncode == 0 and cached.is_file() and cached.stat().st_size > 0:
                item["thumbnail"] = str(cached)
                return cached.read_bytes()
        except Exception:
            pass

    return None


def _open_file_in_system(filepath: str):
    """Open file with default system player / application."""
    p = Path(filepath).resolve()
    if not p.exists():
        return
    try:
        if platform.system() == "Windows":
            os.startfile(str(p))
        elif platform.system() == "Darwin":
            subprocess.run(["open", str(p)], check=False)
        else:
            subprocess.run(["xdg-open", str(p)], check=False)
    except Exception:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))


def _reveal_in_file_manager(filepath: str):
    """Open containing folder and select file in OS file manager."""
    p = Path(filepath).resolve()
    if not p.exists():
        p = p.parent
    if not p.exists():
        return
    try:
        if platform.system() == "Windows":
            subprocess.run(["explorer", f"/select,{str(p)}"], check=False)
        elif platform.system() == "Darwin":
            subprocess.run(["open", "-R", str(p)], check=False)
        else:
            folder = p.parent if p.is_file() else p
            subprocess.run(["xdg-open", str(folder)], check=False)
    except Exception:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p.parent)))


class _AmbientCanvas(QWidget):
    """Full-bleed canvas painting animated atmospheric ambient gradients behind frosted glass cards."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_light = False
        self._accent_primary = QColor("#2563eb")
        self._accent_secondary = QColor("#06b6d4")
        self._accent_anim: Optional[QVariantAnimation] = None

    def set_theme(self, is_light: bool):
        self._is_light = is_light
        self.update()

    def set_ambient_accent(self, color: Optional[QColor], animate: bool = True):
        target = QColor(color) if (color and color.isValid()) else QColor("#2563eb")
        if animate and self.isVisible():
            if self._accent_anim is not None:
                self._accent_anim.stop()
            anim = QVariantAnimation(self)
            anim.setDuration(420)
            anim.setStartValue(QColor(self._accent_primary))
            anim.setEndValue(target)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.valueChanged.connect(self._on_accent_step)
            self._accent_anim = anim
            anim.start()
        else:
            self._accent_primary = target
            self.update()

    def _on_accent_step(self, val) -> None:
        self._accent_primary = val
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())

        if self._is_light:
            base = QLinearGradient(0, 0, w, h)
            base.setColorAt(0.0, QColor("#f4f7fc"))
            base.setColorAt(1.0, QColor("#eef2f9"))
            p.fillRect(self.rect(), base)
            a1, a2 = 36, 24
        else:
            base = QLinearGradient(0, 0, w, h)
            base.setColorAt(0.0, QColor("#080a10"))
            base.setColorAt(1.0, QColor("#0b0f18"))
            p.fillRect(self.rect(), base)
            a1, a2 = 54, 34

        c1 = QColor(self._accent_primary)
        c1.setAlpha(a1)
        c1_zero = QColor(self._accent_primary)
        c1_zero.setAlpha(0)
        g1 = QRadialGradient(QPointF(w * 0.28, h * 0.14), max(w, h) * 0.62)
        g1.setColorAt(0.0, c1)
        g1.setColorAt(1.0, c1_zero)
        p.fillRect(self.rect(), g1)

        c2 = QColor(self._accent_secondary)
        c2.setAlpha(a2)
        c2_zero = QColor(self._accent_secondary)
        c2_zero.setAlpha(0)
        g2 = QRadialGradient(QPointF(w * 0.82, h * 0.84), max(w, h) * 0.55)
        g2.setColorAt(0.0, c2)
        g2.setColorAt(1.0, c2_zero)
        p.fillRect(self.rect(), g2)

        p.end()


class _TopBar(QFrame):
    """Draggable frameless top bar with double-click maximize."""

    def __init__(self, window: "MainWindow"):
        super().__init__(window)
        self._win = window
        self._drag_offset: Optional[QPoint] = None
        self.setObjectName("TopBar")
        self.setFixedHeight(58)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self._win.windowHandle()
            if handle is not None and handle.startSystemMove():
                event.accept()
                return
            self._drag_offset = event.globalPosition().toPoint() - self._win.frameGeometry().topLeft()
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self._win.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._win._toggle_maximize()
            event.accept()
        super().mouseDoubleClickEvent(event)


class MainWindow(QMainWindow):
    """VDown Desktop Main Application Window."""

    _RESIZE_MARGIN = 6

    def __init__(self):
        super().__init__()
        self.setWindowTitle("VDown")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.resize(1050, 710)
        self.setMinimumSize(880, 620)
        self.setMouseTracking(True)

        app_icon = get_app_icon()
        if not app_icon.isNull():
            self.setWindowIcon(app_icon)

        self.current_inspect_worker: Optional[InspectWorker] = None
        self.current_download_worker: Optional[DownloadWorker] = None
        self.active_media_info: Optional[Dict[str, Any]] = None
        self.last_downloaded_path: Optional[str] = None
        self._updating_playlist_ui: bool = False
        self._syncing_controls: bool = False
        self._is_inspecting: bool = False

        self.download_history: List[Dict[str, Any]] = self._load_history()
        self.settings: Dict[str, Any] = self._load_settings()
        self.current_theme: str = self.settings.get("theme", "dark")

        self._init_ui()
        self._apply_theme(self.current_theme)
        self._apply_default_settings_to_ui()
        self._refresh_cookie_badge()
        self._update_disk_status()
        self.installEventFilter(self)

    # -------------------------------------------------------------------------
    # Frameless Edge Resize & Maximize
    # -------------------------------------------------------------------------
    def _edges_at(self, pos: QPoint) -> Qt.Edge:
        edges = Qt.Edge(0)
        m = self._RESIZE_MARGIN
        if pos.x() <= m:
            edges |= Qt.Edge.LeftEdge
        elif pos.x() >= self.width() - m:
            edges |= Qt.Edge.RightEdge
        if pos.y() <= m:
            edges |= Qt.Edge.TopEdge
        elif pos.y() >= self.height() - m:
            edges |= Qt.Edge.BottomEdge
        return edges

    def _update_resize_cursor(self, edges: Qt.Edge):
        if edges in (Qt.Edge.LeftEdge | Qt.Edge.TopEdge, Qt.Edge.RightEdge | Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif edges in (Qt.Edge.RightEdge | Qt.Edge.TopEdge, Qt.Edge.LeftEdge | Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif edges in (Qt.Edge.LeftEdge, Qt.Edge.RightEdge):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif edges in (Qt.Edge.TopEdge, Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        else:
            self.unsetCursor()

    def eventFilter(self, obj, event):
        if not self.isMaximized():
            etype = event.type()
            if etype == QEvent.Type.HoverMove:
                self._update_resize_cursor(self._edges_at(event.position().toPoint()))
            elif etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                edges = self._edges_at(event.position().toPoint())
                if edges != Qt.Edge(0):
                    handle = self.windowHandle()
                    if handle is not None and handle.startSystemResize(edges):
                        return True
        return super().eventFilter(obj, event)

    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._refresh_icons()

    # -------------------------------------------------------------------------
    # Theme & Smooth Radial Reveal Transition
    # -------------------------------------------------------------------------
    def _icon_color(self) -> str:
        return "#334155" if self.current_theme == "light" else "#e2e8f0"

    def _muted_icon_color(self) -> str:
        return "#64748b" if self.current_theme == "light" else "#94a3b8"

    def _apply_theme(self, theme_name: str):
        self.current_theme = "light" if theme_name == "light" else "dark"
        is_light = self.current_theme == "light"
        self.setStyleSheet(SLATE_LIGHT_QSS if is_light else DARK_THEME_QSS)

        if hasattr(self, "ambient_canvas"):
            self.ambient_canvas.set_theme(is_light)
        if hasattr(self, "nav_capsule"):
            self.nav_capsule.set_theme(is_light)
        if hasattr(self, "mode_segmented"):
            self.mode_segmented.set_theme(is_light)
        if hasattr(self, "pl_mode_segmented"):
            self.pl_mode_segmented.set_theme(is_light)
        if hasattr(self, "playlist_delegate"):
            self.playlist_delegate.set_theme(is_light)
            self.list_playlist_entries.viewport().update()

        self._style_combo_popups()
        self._refresh_icons()
        if hasattr(self, "table_history"):
            self._refresh_history_table()

    def _style_combo_popups(self):
        is_light = self.current_theme == "light"
        for attr in (
            "combo_video_format",
            "combo_audio_quality",
            "combo_browser",
            "combo_settings_quality",
            "combo_settings_audio",
        ):
            cb = getattr(self, attr, None)
            if isinstance(cb, GlassComboBox):
                cb.set_theme(is_light)

    def _refresh_icons(self):
        fg = self._icon_color()
        muted = self._muted_icon_color()

        if hasattr(self, "btn_theme_toggle"):
            self.btn_theme_toggle.setIcon(
                render_icon("moon" if self.current_theme == "light" else "sun", fg, 14)
            )
            self.btn_refresh_cookies.setIcon(render_icon("refresh", muted, 13))
            self.btn_win_min.setIcon(render_icon("minimize", muted, 13))
            self.btn_win_max.setIcon(
                render_icon("restore" if self.isMaximized() else "maximize", muted, 12)
            )
            self.btn_win_close.setIcon(render_icon("clear", muted, 13))
            self.lbl_url_icon.setPixmap(render_icon("link", muted, 16).pixmap(16, 16))
            self.btn_paste.setIcon(render_icon("paste", fg, 14))
            self.btn_clear.setIcon(render_icon("clear", muted, 13))
            if not self._is_inspecting:
                self.btn_inspect.setIcon(render_icon("arrow_right", "#ffffff", 15))
            self.mode_segmented.set_icon("video", render_icon("video", fg, 13), 13)
            self.mode_segmented.set_icon("audio", render_icon("audio", fg, 13), 13)
            self.btn_options_toggle.setIcon(render_icon("settings", muted, 13))
            self.btn_browse.setIcon(render_icon("folder", fg, 14))
            self.btn_open_dest.setIcon(render_icon("external", fg, 14))
            self.btn_download.setIcon(render_icon("download", "#ffffff", 15))
            self.btn_cancel.setIcon(render_icon("stop", "#fda4af" if self.current_theme == "dark" else "#dc2626", 13))
            self.btn_open_file.setIcon(render_icon("play", fg, 12))
            self.btn_show_folder.setIcon(render_icon("folder", fg, 12))
            self.btn_clear_history.setIcon(render_icon("trash", "#fda4af" if self.current_theme == "dark" else "#dc2626", 14))
            self.btn_browse_settings.setIcon(render_icon("folder", fg, 14))
            self.btn_save_settings.setIcon(render_icon("check", "#ffffff", 14))

    def _toggle_theme(self):
        self._set_theme("light" if self.current_theme == "dark" else "dark", animate=True)

    def _set_theme(self, theme_name: str, animate: bool = False):
        new_theme = "light" if theme_name == "light" else "dark"
        if animate and self.isVisible() and hasattr(self, "ambient_canvas") and self.ambient_canvas.width() > 0:
            old_snap = self.ambient_canvas.grab()
            origin = self.btn_theme_toggle.mapTo(
                self.ambient_canvas, self.btn_theme_toggle.rect().center()
            )
            self._apply_theme(new_theme)
            self._theme_overlay = ThemeTransitionOverlay(
                self.ambient_canvas, old_snap, origin, to_light=(new_theme == "light")
            )
        else:
            self._apply_theme(new_theme)

        self.settings["theme"] = self.current_theme
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # Root Shell: Floating Animated Capsule Header + Ambient Canvas
    # -------------------------------------------------------------------------
    def _init_ui(self):
        self.ambient_canvas = _AmbientCanvas()
        self.setCentralWidget(self.ambient_canvas)

        root_layout = QVBoxLayout(self.ambient_canvas)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        topbar = self._build_top_bar()
        root_layout.addWidget(topbar)

        self.pages = QStackedWidget()
        self.page_downloader = self._build_downloader_page()
        self.page_library = self._build_library_page()
        self.page_settings = self._build_settings_page()

        self.pages.addWidget(self.page_downloader)
        self.pages.addWidget(self.page_library)
        self.pages.addWidget(self.page_settings)
        root_layout.addWidget(self.pages, stretch=1)

        self._switch_page(0, animate=False)

    def _build_top_bar(self) -> QFrame:
        bar = _TopBar(self)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(20, 10, 14, 6)
        layout.setSpacing(12)

        # Left: Redesigned Brand Mark
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        pixmap = get_app_pixmap(30)
        if pixmap:
            icon_lbl = QLabel()
            icon_lbl.setPixmap(pixmap)
            icon_lbl.setFixedSize(30, 30)
            brand_row.addWidget(icon_lbl)
        lbl_brand = QLabel("VDown")
        lbl_brand.setObjectName("BrandTitle")
        brand_row.addWidget(lbl_brand)
        layout.addLayout(brand_row)

        layout.addStretch()

        # Center: Smooth Sliding Glass Navigation Capsule (Zero sharp corners!)
        self.nav_capsule = SlidingSegmentedControl(
            [("Download", "download"), ("Library", "library"), ("Settings", "settings")],
            height=36,
            parent=bar,
        )
        self.nav_capsule.selection_changed.connect(self._on_nav_capsule_changed)
        layout.addWidget(self.nav_capsule)

        layout.addStretch()

        # Right: Subtle Session Dot + Theme Toggle + Window Controls
        session_pill = QFrame()
        session_pill.setObjectName("TopNavCapsule")
        sp_layout = QHBoxLayout(session_pill)
        sp_layout.setContentsMargins(10, 4, 6, 4)
        sp_layout.setSpacing(6)

        self.lbl_cookie_dot = QLabel()
        self.lbl_cookie_dot.setObjectName("StatusDotAmber")
        sp_layout.addWidget(self.lbl_cookie_dot)

        self.cookie_status_label = QLabel("Cookies")
        self.cookie_status_label.setObjectName("MutedText")
        sp_layout.addWidget(self.cookie_status_label)

        self.btn_refresh_cookies = QPushButton()
        self.btn_refresh_cookies.setObjectName("WinCtrlBtn")
        self.btn_refresh_cookies.setFixedSize(22, 22)
        self.btn_refresh_cookies.setToolTip("Refresh browser cookies")
        self.btn_refresh_cookies.clicked.connect(self._refresh_cookie_badge)
        sp_layout.addWidget(self.btn_refresh_cookies)
        layout.addWidget(session_pill)

        self.btn_theme_toggle = QPushButton()
        self.btn_theme_toggle.setObjectName("WinCtrlBtn")
        self.btn_theme_toggle.setFixedSize(28, 28)
        self.btn_theme_toggle.setToolTip("Switch Dark / Light theme")
        self.btn_theme_toggle.clicked.connect(self._toggle_theme)
        layout.addWidget(self.btn_theme_toggle)

        self.btn_win_min = QPushButton()
        self.btn_win_min.setObjectName("WinCtrlBtn")
        self.btn_win_min.setFixedSize(26, 26)
        self.btn_win_min.setToolTip("Minimize")
        self.btn_win_min.clicked.connect(self.showMinimized)
        layout.addWidget(self.btn_win_min)

        self.btn_win_max = QPushButton()
        self.btn_win_max.setObjectName("WinCtrlBtn")
        self.btn_win_max.setFixedSize(26, 26)
        self.btn_win_max.setToolTip("Maximize / Restore")
        self.btn_win_max.clicked.connect(self._toggle_maximize)
        layout.addWidget(self.btn_win_max)

        self.btn_win_close = QPushButton()
        self.btn_win_close.setObjectName("WinCloseBtn")
        self.btn_win_close.setFixedSize(26, 26)
        self.btn_win_close.setToolTip("Close")
        self.btn_win_close.clicked.connect(self.close)
        layout.addWidget(self.btn_win_close)

        return bar

    def _on_nav_capsule_changed(self, key: str):
        idx_map = {"download": 0, "library": 1, "settings": 2}
        self._switch_page(idx_map.get(key, 0), animate=True)

    def _switch_page(self, index: int, animate: bool = True):
        key_map = {0: "download", 1: "library", 2: "settings"}
        self.pages.setCurrentIndex(index)
        self.nav_capsule.set_active(key_map.get(index, "download"), animate=animate, emit_signal=False)
        if animate and self.isVisible():
            current = self.pages.currentWidget()
            if current is not None:
                fade_in_widget(current, duration=210)

    def _refresh_cookie_badge(self):
        browsers = detect_available_browsers(force_refresh=True)
        authenticated = [b for b in browsers if b.get("available") and b.get("has_auth")]
        firefox = next((b for b in authenticated if b["browser"] == "firefox"), None)

        if firefox:
            self.cookie_status_label.setText(f"Firefox · {firefox['cookies_count']}")
            self.lbl_cookie_dot.setObjectName("StatusDotGreen")
        elif authenticated:
            b = authenticated[0]
            self.cookie_status_label.setText(f"{b['name']} · {b['cookies_count']}")
            self.lbl_cookie_dot.setObjectName("StatusDotGreen")
        else:
            self.cookie_status_label.setText("No cookies")
            self.lbl_cookie_dot.setObjectName("StatusDotAmber")

        self.lbl_cookie_dot.style().unpolish(self.lbl_cookie_dot)
        self.lbl_cookie_dot.style().polish(self.lbl_cookie_dot)

        if hasattr(self, "combo_browser"):
            current_choice = self.combo_browser.currentData()
            self.combo_browser.clear()
            self.combo_browser.addItem("Auto-Detect Cookies", "auto")
            for b in browsers:
                if b.get("available") and b.get("has_auth"):
                    status = f" ({b['cookies_count']})"
                elif b.get("available"):
                    status = " (no login)"
                else:
                    status = " (not found)"
                self.combo_browser.addItem(f"{b['name']}{status}", b["browser"])
            self.combo_browser.addItem("None (No cookies)", "none")

            idx = self.combo_browser.findData(current_choice)
            if idx >= 0:
                self.combo_browser.setCurrentIndex(idx)

    def _update_disk_status(self):
        try:
            dest = Path(self.txt_dest_dir.text().strip() or str(Path.home() / "Downloads"))
            target = dest if dest.exists() else dest.parent
            if not target.exists():
                target = Path.home()
            free_gb = shutil.disk_usage(str(target)).free / (1024 ** 3)
            short_dest = str(dest).replace(str(Path.home()), "~")
            if hasattr(self, "lbl_home_status"):
                self.lbl_home_status.setText(f"Saving to {short_dest}  ·  {free_gb:.1f} GB free")
            if hasattr(self, "lbl_disk_pill"):
                self.lbl_disk_pill.setText(f"{free_gb:.1f} GB free")
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # Page 1: Cobalt Hero Omni-Bar -> Inspecting Card -> Liquid Glass Studio
    # -------------------------------------------------------------------------
    def _build_downloader_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(32, 10, 32, 24)
        outer.setSpacing(16)

        self.hero_top_spacer = QWidget()
        self.hero_top_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        outer.addWidget(self.hero_top_spacer, stretch=2)

        # 1. Centered Hero Header (visible when idle)
        self.hero_header = QWidget()
        hh_layout = QVBoxLayout(self.hero_header)
        hh_layout.setContentsMargins(0, 0, 0, 12)
        hh_layout.setSpacing(8)
        hh_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_headline = QLabel("Drop any link. Keep it forever.")
        lbl_headline.setObjectName("HeroHeadline")
        lbl_headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hh_layout.addWidget(lbl_headline)

        lbl_sub = QLabel("YouTube  ·  Playlists  ·  Shorts  ·  TikTok  ·  Instagram  ·  Facebook  ·  X  ·  Direct URLs")
        lbl_sub.setObjectName("HeroSub")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hh_layout.addWidget(lbl_sub)

        outer.addWidget(self.hero_header)

        # 2. Floating Full-Pill Omni-Bar
        omni_wrap = QHBoxLayout()
        omni_wrap.setContentsMargins(0, 0, 0, 0)
        omni_wrap.addStretch()
        self.omni_bar = self._build_omni_bar()
        self.omni_bar.setMaximumWidth(880)
        self.omni_bar.setMinimumWidth(620)
        omni_wrap.addWidget(self.omni_bar, stretch=10)
        omni_wrap.addStretch()
        outer.addLayout(omni_wrap)

        # 3. Idle Quick Preset Strip
        self.idle_presets_wrap = QWidget()
        ip_layout = QVBoxLayout(self.idle_presets_wrap)
        ip_layout.setContentsMargins(0, 8, 0, 0)
        ip_layout.setSpacing(14)
        ip_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        quick_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.home_preset_buttons: Dict[str, QPushButton] = {}
        for label, key in [
            ("Video · Best", "v:best"),
            ("1080p HD", "v:1080p"),
            ("Audio · MP3", "a:mp3"),
            ("FLAC Lossless", "a:flac"),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("PillChip")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, k=key: self._apply_home_preset(k))
            quick_row.addWidget(btn)
            self.home_preset_buttons[key] = btn
        ip_layout.addLayout(quick_row)

        self.lbl_home_status = QLabel("")
        self.lbl_home_status.setObjectName("MutedText")
        self.lbl_home_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ip_layout.addWidget(self.lbl_home_status)

        outer.addWidget(self.idle_presets_wrap)

        # 4. Animated Inspecting Loader Card (shown in the body while inspecting!)
        loader_wrap = QHBoxLayout()
        loader_wrap.addStretch()
        self.inspecting_card = InspectingLoaderCard()
        self.inspecting_card.setMinimumWidth(520)
        self.inspecting_card.setVisible(False)
        loader_wrap.addWidget(self.inspecting_card)
        loader_wrap.addStretch()
        outer.addLayout(loader_wrap)

        # 5. Active Frosted-Glass Media Studio Card
        self.info_card = self._build_media_studio_card()
        self.info_card.setVisible(False)
        outer.addWidget(self.info_card)

        # 6. Active Playlist Studio Card
        self.playlist_drawer = self._build_playlist_studio_card()
        self.playlist_drawer.setVisible(False)
        outer.addWidget(self.playlist_drawer, stretch=1)

        self.hero_bottom_spacer = QWidget()
        self.hero_bottom_spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        outer.addWidget(self.hero_bottom_spacer, stretch=3)

        return page

    def _build_omni_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("OmniBar")
        bar.setFixedHeight(52)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(18, 6, 8, 6)
        layout.setSpacing(8)

        self.lbl_url_icon = QLabel()
        self.lbl_url_icon.setFixedSize(16, 16)
        layout.addWidget(self.lbl_url_icon)

        self.url_input = QLineEdit()
        self.url_input.setObjectName("OmniInput")
        self.url_input.setPlaceholderText("Paste a video, playlist, or audio link...")
        self.url_input.textChanged.connect(self._on_url_changed)
        self.url_input.returnPressed.connect(self._start_inspect)
        layout.addWidget(self.url_input, stretch=1)

        self.platform_chip = QLabel("")
        self.platform_chip.setObjectName("PlatformBadge")
        self.platform_chip.setVisible(False)
        layout.addWidget(self.platform_chip)

        self.btn_clear = QPushButton()
        self.btn_clear.setObjectName("GhostButton")
        self.btn_clear.setFixedSize(30, 30)
        self.btn_clear.setToolTip("Clear link")
        self.btn_clear.setVisible(False)
        self.btn_clear.clicked.connect(self._clear_url_input)
        layout.addWidget(self.btn_clear)

        self.btn_paste = QPushButton(" Paste")
        self.btn_paste.setObjectName("GhostButton")
        self.btn_paste.setIconSize(QSize(14, 14))
        self.btn_paste.clicked.connect(self._paste_clipboard)
        layout.addWidget(self.btn_paste)

        self.btn_inspect = QPushButton(" Go")
        self.btn_inspect.setObjectName("OmniSubmitBtn")
        self.btn_inspect.setFixedHeight(36)
        self.btn_inspect.setIconSize(QSize(15, 15))
        self.btn_inspect.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.btn_inspect.clicked.connect(self._start_inspect)
        layout.addWidget(self.btn_inspect)

        return bar

    def _build_media_studio_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        root = QVBoxLayout(card)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(14)

        # Hidden synchronized radios & combos for API/test compatibility
        self.radio_video = QRadioButton("Video", card)
        self.radio_audio = QRadioButton("Audio", card)
        self.radio_video.setChecked(True)
        self.radio_video.hide()
        self.radio_audio.hide()
        mode_group = QButtonGroup(self)
        mode_group.addButton(self.radio_video)
        mode_group.addButton(self.radio_audio)
        self.radio_video.toggled.connect(self._on_mode_toggled)

        self.combo_quality = QComboBox(card)
        for label, val in [
            ("Best", "best"), ("4K", "4k"), ("1440p", "1440p"),
            ("1080p", "1080p"), ("720p", "720p"), ("480p", "480p"), ("360p", "360p"),
        ]:
            self.combo_quality.addItem(label, val)
        self.combo_quality.currentIndexChanged.connect(self._sync_video_tiles_from_combo)
        self.combo_quality.hide()

        self.combo_audio_format = QComboBox(card)
        for label, val in [
            ("MP3", "mp3"), ("FLAC", "flac"), ("M4A", "m4a"), ("WAV", "wav"), ("OPUS", "opus"),
        ]:
            self.combo_audio_format.addItem(label, val)
        self.combo_audio_format.currentIndexChanged.connect(self._sync_audio_tiles_from_combo)
        self.combo_audio_format.hide()

        # Hero Row: Artwork (Left) + Metadata (Center) + Download CTA (Right)
        hero = QHBoxLayout()
        hero.setSpacing(18)

        self.lbl_thumbnail = QLabel()
        self.lbl_thumbnail.setFixedSize(236, 133)
        self.lbl_thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_thumbnail.setPixmap(_make_rounded_thumbnail(None))
        hero.addWidget(self.lbl_thumbnail)

        mid = QVBoxLayout()
        mid.setSpacing(8)
        mid.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        meta_top = QHBoxLayout()
        meta_top.setSpacing(6)
        self.lbl_info_type = QLabel("Video")
        self.lbl_info_type.setObjectName("PlatformBadge")
        meta_top.addWidget(self.lbl_info_type)

        self.lbl_info_uploader = QLabel("Unknown")
        self.lbl_info_uploader.setObjectName("MetaPill")
        meta_top.addWidget(self.lbl_info_uploader)

        self.lbl_info_duration = QLabel("--:--")
        self.lbl_info_duration.setObjectName("MetaPill")
        meta_top.addWidget(self.lbl_info_duration)

        self.lbl_info_views = QLabel("")
        self.lbl_info_views.setObjectName("MetaPill")
        self.lbl_info_views.setVisible(False)
        meta_top.addWidget(self.lbl_info_views)
        meta_top.addStretch()
        mid.addLayout(meta_top)

        self.lbl_info_title = QLabel("Media Title")
        self.lbl_info_title.setStyleSheet("font-size: 16px; font-weight: 700; line-height: 1.35;")
        self.lbl_info_title.setWordWrap(True)
        self.lbl_info_title.setMaximumHeight(56)
        self.lbl_info_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        mid.addWidget(self.lbl_info_title)

        hero.addLayout(mid, stretch=1)

        cta_col = QVBoxLayout()
        cta_col.setSpacing(8)
        cta_col.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)

        self.btn_download = QPushButton(" Download")
        self.btn_download.setObjectName("PrimaryButton")
        self.btn_download.setIconSize(QSize(15, 15))
        self.btn_download.setMinimumWidth(148)
        self.btn_download.setFixedHeight(42)
        self.btn_download.clicked.connect(self._start_download)
        cta_col.addWidget(self.btn_download)

        self.btn_cancel = QPushButton(" Cancel")
        self.btn_cancel.setObjectName("DangerButton")
        self.btn_cancel.setIconSize(QSize(13, 13))
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setVisible(False)
        self.btn_cancel.clicked.connect(self._cancel_download)
        cta_col.addWidget(self.btn_cancel)

        hero.addLayout(cta_col)
        root.addLayout(hero)

        # Full-Width Animated Format + Resolution/Codec + Options Bar
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(10)

        self.mode_segmented = SlidingSegmentedControl(
            [(" Video", "video"), (" Audio", "audio")],
            height=34,
            parent=card,
        )
        self.mode_segmented.selection_changed.connect(self._on_mode_segmented_changed)
        ctrl_row.addWidget(self.mode_segmented)

        self.video_options_widget = QWidget()
        vo_layout = QHBoxLayout(self.video_options_widget)
        vo_layout.setContentsMargins(0, 0, 0, 0)
        vo_layout.setSpacing(6)
        self.video_tiles: Dict[str, QPushButton] = {}
        for label, key in [("Best", "best"), ("4K", "4k"), ("2K", "1440p"), ("1080p", "1080p"), ("720p", "720p"), ("480p", "480p"), ("360p", "360p")]:
            btn = QPushButton(label)
            btn.setObjectName("PillChip")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, k=key: self._select_video_tile(k))
            vo_layout.addWidget(btn)
            self.video_tiles[key] = btn
        ctrl_row.addWidget(self.video_options_widget)

        self.audio_options_widget = QWidget()
        ao_layout = QHBoxLayout(self.audio_options_widget)
        ao_layout.setContentsMargins(0, 0, 0, 0)
        ao_layout.setSpacing(6)
        self.audio_tiles: Dict[str, QPushButton] = {}
        for label, key in [("MP3", "mp3"), ("FLAC", "flac"), ("M4A", "m4a"), ("WAV", "wav"), ("OPUS", "opus")]:
            btn = QPushButton(label)
            btn.setObjectName("PillChip")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, k=key: self._select_audio_tile(k))
            ao_layout.addWidget(btn)
            self.audio_tiles[key] = btn
        ctrl_row.addWidget(self.audio_options_widget)

        ctrl_row.addStretch()

        self.btn_options_toggle = QPushButton(" Options")
        self.btn_options_toggle.setObjectName("PillChip")
        self.btn_options_toggle.setCheckable(True)
        self.btn_options_toggle.setIconSize(QSize(13, 13))
        self.btn_options_toggle.clicked.connect(self._toggle_advanced_drawer)
        ctrl_row.addWidget(self.btn_options_toggle)

        root.addLayout(ctrl_row)

        # Collapsible Advanced Options Drawer
        self.advanced_drawer = QFrame()
        self.advanced_drawer.setObjectName("GlassSubCard")
        ad_layout = QGridLayout(self.advanced_drawer)
        ad_layout.setContentsMargins(14, 12, 14, 12)
        ad_layout.setHorizontalSpacing(14)
        ad_layout.setVerticalSpacing(10)

        lbl_fmt_opt = QLabel("CONTAINER / BITRATE")
        lbl_fmt_opt.setObjectName("Eyebrow")
        ad_layout.addWidget(lbl_fmt_opt, 0, 0)

        self.combo_video_format = GlassComboBox()
        self.combo_video_format.addItem("MP4 Container", "mp4")
        self.combo_video_format.addItem("MKV Container", "mkv")
        self.combo_video_format.addItem("WebM Container", "webm")
        ad_layout.addWidget(self.combo_video_format, 1, 0)

        self.combo_audio_quality = GlassComboBox()
        self.combo_audio_quality.addItem("320 kbps", "320")
        self.combo_audio_quality.addItem("256 kbps", "256")
        self.combo_audio_quality.addItem("192 kbps", "192")
        self.combo_audio_quality.addItem("128 kbps", "128")
        self.combo_audio_quality.addItem("Best VBR", "0")
        self.combo_audio_quality.setVisible(False)
        ad_layout.addWidget(self.combo_audio_quality, 1, 0)

        lbl_sess = QLabel("BROWSER COOKIES")
        lbl_sess.setObjectName("Eyebrow")
        ad_layout.addWidget(lbl_sess, 0, 1)

        self.combo_browser = GlassComboBox()
        self.combo_browser.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_browser.setMinimumContentsLength(14)
        ad_layout.addWidget(self.combo_browser, 1, 1)

        lbl_dest = QLabel("SAVE DESTINATION")
        lbl_dest.setObjectName("Eyebrow")
        ad_layout.addWidget(lbl_dest, 0, 2)

        dest_row = QHBoxLayout()
        dest_row.setSpacing(6)
        default_dir = self.settings.get("download_dir", str(Path.home() / "Downloads" / "vdown"))
        self.txt_dest_dir = QLineEdit(default_dir)
        dest_row.addWidget(self.txt_dest_dir, stretch=1)

        self.btn_browse = QPushButton()
        self.btn_browse.setFixedSize(32, 32)
        self.btn_browse.setToolTip("Choose download folder")
        self.btn_browse.clicked.connect(self._browse_destination_dir)
        dest_row.addWidget(self.btn_browse)

        self.btn_open_dest = QPushButton()
        self.btn_open_dest.setFixedSize(32, 32)
        self.btn_open_dest.setToolTip("Open destination folder")
        self.btn_open_dest.clicked.connect(lambda: _reveal_in_file_manager(self.txt_dest_dir.text().strip()))
        dest_row.addWidget(self.btn_open_dest)
        ad_layout.addLayout(dest_row, 1, 2)

        pp_row = QHBoxLayout()
        pp_row.setSpacing(16)
        self.chk_embed_thumbnail = QCheckBox("Embed Thumbnail")
        self.chk_embed_metadata = QCheckBox("Embed Metadata")
        self.chk_embed_subs = QCheckBox("Embed Subtitles (EN)")
        pp_row.addWidget(self.chk_embed_thumbnail)
        pp_row.addWidget(self.chk_embed_metadata)
        pp_row.addWidget(self.chk_embed_subs)
        pp_row.addStretch()
        ad_layout.addLayout(pp_row, 2, 0, 1, 3)

        ad_layout.setColumnStretch(0, 1)
        ad_layout.setColumnStretch(1, 2)
        ad_layout.setColumnStretch(2, 3)

        self.advanced_drawer.setVisible(False)
        root.addWidget(self.advanced_drawer)

        # Inline Live Progress Section
        self.progress_section = QWidget()
        ps_layout = QVBoxLayout(self.progress_section)
        ps_layout.setContentsMargins(0, 2, 0, 0)
        ps_layout.setSpacing(6)

        prog_meta = QHBoxLayout()
        prog_meta.setSpacing(8)
        self.lbl_progress_status = QLabel("Ready to download")
        self.lbl_progress_status.setStyleSheet("font-weight: 600; font-size: 12px;")
        prog_meta.addWidget(self.lbl_progress_status)

        self.lbl_progress_size = QLabel("")
        self.lbl_progress_size.setObjectName("SubText")
        prog_meta.addWidget(self.lbl_progress_size)
        prog_meta.addStretch()

        self.lbl_progress_speed = QLabel("")
        self.lbl_progress_speed.setObjectName("MetaPill")
        self.lbl_progress_speed.setVisible(False)
        prog_meta.addWidget(self.lbl_progress_speed)

        self.lbl_progress_eta = QLabel("")
        self.lbl_progress_eta.setObjectName("MetaPill")
        self.lbl_progress_eta.setVisible(False)
        prog_meta.addWidget(self.lbl_progress_eta)
        ps_layout.addLayout(prog_meta)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        ps_layout.addWidget(self.progress_bar)

        self.progress_section.setVisible(False)
        root.addWidget(self.progress_section)

        # Completion Banner
        self.success_frame = QFrame()
        self.success_frame.setObjectName("SuccessBanner")
        sf_layout = QHBoxLayout(self.success_frame)
        sf_layout.setContentsMargins(14, 8, 12, 8)
        sf_layout.setSpacing(8)

        self.lbl_success_message = QLabel("Download completed")
        self.lbl_success_message.setStyleSheet("color: #34d399; font-weight: 600; font-size: 12px;")
        sf_layout.addWidget(self.lbl_success_message)
        sf_layout.addStretch()

        self.btn_open_file = QPushButton(" Open")
        self.btn_open_file.setObjectName("CompactButton")
        self.btn_open_file.setIconSize(QSize(12, 12))
        self.btn_open_file.clicked.connect(self._open_completed_file)
        sf_layout.addWidget(self.btn_open_file)

        self.btn_show_folder = QPushButton(" Folder")
        self.btn_show_folder.setObjectName("CompactButton")
        self.btn_show_folder.setIconSize(QSize(12, 12))
        self.btn_show_folder.clicked.connect(self._show_completed_folder)
        sf_layout.addWidget(self.btn_show_folder)

        self.success_frame.setVisible(False)
        root.addWidget(self.success_frame)

        self._on_mode_toggled(animate=False)
        self._sync_video_tiles_from_combo()
        self._sync_audio_tiles_from_combo()
        return card

    def _build_playlist_studio_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        pl_layout = QVBoxLayout(card)
        pl_layout.setContentsMargins(20, 16, 20, 16)
        pl_layout.setSpacing(12)

        # Hidden combo kept synced for API/test compatibility
        self.combo_playlist_mode = QComboBox(card)
        self.combo_playlist_mode.addItem("Entire Playlist", "all")
        self.combo_playlist_mode.addItem("Selected Items", "range")
        self.combo_playlist_mode.addItem("Single Video Only", "single")
        self.combo_playlist_mode.currentIndexChanged.connect(self._on_playlist_mode_changed)
        self.combo_playlist_mode.hide()

        # Streamlined Toolbar with Animated Sliding Mode Control + Range Input + Quick Actions
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        self.pl_mode_segmented = SlidingSegmentedControl(
            [("Entire Playlist", "all"), ("Selected", "range"), ("Single Video", "single")],
            height=34,
            parent=card,
        )
        self.pl_mode_segmented.selection_changed.connect(
            lambda k: self._set_playlist_mode(k, focus_input=(k in ("range", "single")))
        )
        top_bar.addWidget(self.pl_mode_segmented)

        self.txt_playlist_items = QLineEdit()
        self.txt_playlist_items.setPlaceholderText("Type items to select, e.g. 1, 3-5, 10")
        self.txt_playlist_items.textChanged.connect(self._on_playlist_range_typed)
        top_bar.addWidget(self.txt_playlist_items, stretch=1)

        self.lbl_playlist_selected = QLabel("0 / 0")
        self.lbl_playlist_selected.setObjectName("MetaPill")
        top_bar.addWidget(self.lbl_playlist_selected)

        self.btn_pl_all = QPushButton("All")
        self.btn_pl_all.setObjectName("CompactButton")
        self.btn_pl_all.clicked.connect(self._playlist_select_all)
        top_bar.addWidget(self.btn_pl_all)

        self.btn_pl_first5 = QPushButton("First 5")
        self.btn_pl_first5.setObjectName("CompactButton")
        self.btn_pl_first5.clicked.connect(self._playlist_select_first_five)
        top_bar.addWidget(self.btn_pl_first5)

        self.btn_pl_none = QPushButton("None")
        self.btn_pl_none.setObjectName("CompactButton")
        self.btn_pl_none.clicked.connect(self._playlist_select_none)
        top_bar.addWidget(self.btn_pl_none)

        pl_layout.addLayout(top_bar)

        self.list_playlist_entries = QListWidget()
        self.list_playlist_entries.setObjectName("PlaylistPreviewList")
        self.list_playlist_entries.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_playlist_entries.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list_playlist_entries.setMouseTracking(True)
        self.playlist_delegate = PlaylistTrackDelegate(self.list_playlist_entries)
        self.list_playlist_entries.setItemDelegate(self.playlist_delegate)
        self.list_playlist_entries.itemChanged.connect(self._on_playlist_item_changed)
        pl_layout.addWidget(self.list_playlist_entries, stretch=1)

        return card

    # -------------------------------------------------------------------------
    # Page 2: Library & History (With Thumbnails & Delete File Action!)
    # -------------------------------------------------------------------------
    def _build_library_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 12, 32, 24)
        layout.setSpacing(16)

        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        lbl_title = QLabel("Library")
        lbl_title.setObjectName("PageTitle")
        lbl_sub = QLabel("Recent video, audio, and playlist downloads")
        lbl_sub.setObjectName("SubText")
        title_col.addWidget(lbl_title)
        title_col.addWidget(lbl_sub)
        header_row.addLayout(title_col)

        header_row.addStretch()

        self.lbl_disk_pill = QLabel("")
        self.lbl_disk_pill.setObjectName("MetaPill")
        header_row.addWidget(self.lbl_disk_pill)

        self.lbl_history_count = QLabel("0 items")
        self.lbl_history_count.setObjectName("MetaPill")
        header_row.addWidget(self.lbl_history_count)

        self.txt_history_search = QLineEdit()
        self.txt_history_search.setPlaceholderText("Filter library...")
        self.txt_history_search.setFixedWidth(210)
        self.txt_history_search.textChanged.connect(self._refresh_history_table)
        header_row.addWidget(self.txt_history_search)

        self.btn_clear_history = QPushButton(" Clear All")
        self.btn_clear_history.setObjectName("DangerButton")
        self.btn_clear_history.setIconSize(QSize(14, 14))
        self.btn_clear_history.clicked.connect(self._clear_history)
        header_row.addWidget(self.btn_clear_history)
        layout.addLayout(header_row)

        self.table_history = QTableWidget()
        self.table_history.setColumnCount(5)
        self.table_history.setHorizontalHeaderLabels(["MEDIA", "TYPE", "SIZE", "DATE", "ACTIONS"])
        self.table_history.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_history.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_history.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table_history.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table_history.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table_history.verticalHeader().setVisible(False)
        self.table_history.verticalHeader().setDefaultSectionSize(62)
        self.table_history.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_history.setAlternatingRowColors(True)
        self.table_history.setShowGrid(False)

        layout.addWidget(self.table_history, stretch=1)
        self._refresh_history_table()
        return page

    # -------------------------------------------------------------------------
    # Page 3: Settings
    # -------------------------------------------------------------------------
    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(32, 12, 32, 24)
        outer.setSpacing(18)

        center_wrap = QHBoxLayout()
        center_wrap.addStretch()

        col = QVBoxLayout()
        col.setSpacing(16)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        lbl_title = QLabel("Settings")
        lbl_title.setObjectName("PageTitle")
        lbl_sub = QLabel("Default save folder and preferred quality presets")
        lbl_sub.setObjectName("SubText")
        title_col.addWidget(lbl_title)
        title_col.addWidget(lbl_sub)
        col.addLayout(title_col)

        card = QFrame()
        card.setObjectName("GlassCard")
        card.setFixedWidth(640)
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(24, 22, 24, 22)
        c_layout.setSpacing(16)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(14)

        lbl_dir = QLabel("Downloads Directory")
        lbl_dir.setStyleSheet("font-weight: 600;")
        grid.addWidget(lbl_dir, 0, 0)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        self.txt_settings_dir = QLineEdit(self.settings.get("download_dir", str(Path.home() / "Downloads" / "vdown")))
        dir_row.addWidget(self.txt_settings_dir, stretch=1)

        self.btn_browse_settings = QPushButton(" Browse")
        self.btn_browse_settings.setIconSize(QSize(14, 14))
        self.btn_browse_settings.clicked.connect(self._browse_settings_dir)
        dir_row.addWidget(self.btn_browse_settings)
        grid.addLayout(dir_row, 0, 1)

        lbl_q = QLabel("Default Video Quality")
        lbl_q.setStyleSheet("font-weight: 600;")
        grid.addWidget(lbl_q, 1, 0)

        self.combo_settings_quality = GlassComboBox()
        self.combo_settings_quality.addItem("Best Available", "best")
        self.combo_settings_quality.addItem("4K (2160p)", "4k")
        self.combo_settings_quality.addItem("2K (1440p)", "1440p")
        self.combo_settings_quality.addItem("1080p Full HD", "1080p")
        self.combo_settings_quality.addItem("720p HD", "720p")
        self.combo_settings_quality.addItem("480p SD", "480p")
        q_idx = self.combo_settings_quality.findData(self.settings.get("default_quality", "best"))
        if q_idx >= 0:
            self.combo_settings_quality.setCurrentIndex(q_idx)
        grid.addWidget(self.combo_settings_quality, 1, 1)

        lbl_a = QLabel("Default Audio Codec")
        lbl_a.setStyleSheet("font-weight: 600;")
        grid.addWidget(lbl_a, 2, 0)

        self.combo_settings_audio = GlassComboBox()
        self.combo_settings_audio.addItem("MP3 (320 kbps)", "mp3")
        self.combo_settings_audio.addItem("FLAC (Lossless)", "flac")
        self.combo_settings_audio.addItem("M4A / AAC", "m4a")
        self.combo_settings_audio.addItem("WAV (Lossless PCM)", "wav")
        self.combo_settings_audio.addItem("OPUS", "opus")
        a_idx = self.combo_settings_audio.findData(self.settings.get("default_audio", "mp3"))
        if a_idx >= 0:
            self.combo_settings_audio.setCurrentIndex(a_idx)
        grid.addWidget(self.combo_settings_audio, 2, 1)

        c_layout.addLayout(grid)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_save_settings = QPushButton(" Save Preferences")
        self.btn_save_settings.setObjectName("PrimaryButton")
        self.btn_save_settings.setIconSize(QSize(14, 14))
        self.btn_save_settings.clicked.connect(self._save_settings)
        btn_row.addWidget(self.btn_save_settings)
        c_layout.addLayout(btn_row)

        col.addWidget(card)
        col.addStretch()
        center_wrap.addLayout(col)
        center_wrap.addStretch()
        outer.addLayout(center_wrap, stretch=1)
        return page

    # -------------------------------------------------------------------------
    # Format / Preset Sync & Animated Transitions
    # -------------------------------------------------------------------------
    def _toggle_advanced_drawer(self):
        show = self.btn_options_toggle.isChecked()
        self.advanced_drawer.setVisible(show)
        if show and self.isVisible():
            fade_in_widget(self.advanced_drawer, duration=200)

    def _on_mode_segmented_changed(self, key: str):
        if key == "audio":
            self.radio_audio.setChecked(True)
        else:
            self.radio_video.setChecked(True)

    def _apply_home_preset(self, key: str):
        kind, val = key.split(":", 1)
        if kind == "v":
            self.radio_video.setChecked(True)
            self._select_video_tile(val)
        else:
            self.radio_audio.setChecked(True)
            self._select_audio_tile(val)
        self._sync_home_preset_pills()

    def _sync_home_preset_pills(self):
        if not hasattr(self, "home_preset_buttons"):
            return
        active = (
            f"a:{self.combo_audio_format.currentData()}"
            if self.radio_audio.isChecked()
            else f"v:{self.combo_quality.currentData()}"
        )
        for k, btn in self.home_preset_buttons.items():
            btn.setChecked(k == active)

    def _select_video_tile(self, key: str):
        idx = self.combo_quality.findData(key)
        if idx >= 0:
            self.combo_quality.setCurrentIndex(idx)
        self._sync_video_tiles_from_combo()

    def _sync_video_tiles_from_combo(self):
        if self._syncing_controls:
            return
        self._syncing_controls = True
        curr = self.combo_quality.currentData()
        for key, btn in self.video_tiles.items():
            btn.setChecked(key == curr)
        self._syncing_controls = False
        self._sync_home_preset_pills()

    def _select_audio_tile(self, key: str):
        idx = self.combo_audio_format.findData(key)
        if idx >= 0:
            self.combo_audio_format.setCurrentIndex(idx)
        self._sync_audio_tiles_from_combo()

    def _sync_audio_tiles_from_combo(self):
        if self._syncing_controls:
            return
        self._syncing_controls = True
        curr = self.combo_audio_format.currentData()
        for key, btn in self.audio_tiles.items():
            btn.setChecked(key == curr)
        self._syncing_controls = False
        self._sync_home_preset_pills()

    def _on_mode_toggled(self, animate: bool = True):
        is_audio = self.radio_audio.isChecked()
        self.mode_segmented.set_active("audio" if is_audio else "video", animate=animate, emit_signal=False)
        self.video_options_widget.setVisible(not is_audio)
        self.audio_options_widget.setVisible(is_audio)
        if hasattr(self, "combo_video_format"):
            self.combo_video_format.setVisible(not is_audio)
            self.combo_audio_quality.setVisible(is_audio)
        if animate and self.isVisible() and self.info_card.isVisible():
            target = self.audio_options_widget if is_audio else self.video_options_widget
            fade_in_widget(target, duration=210)
        self._sync_home_preset_pills()

    def _apply_default_settings_to_ui(self):
        q_idx = self.combo_quality.findData(self.settings.get("default_quality", "best"))
        if q_idx >= 0:
            self.combo_quality.setCurrentIndex(q_idx)
        self._sync_video_tiles_from_combo()

        a_idx = self.combo_audio_format.findData(self.settings.get("default_audio", "mp3"))
        if a_idx >= 0:
            self.combo_audio_format.setCurrentIndex(a_idx)
        self._sync_audio_tiles_from_combo()
        self._sync_home_preset_pills()

    def _set_idle_mode(self, idle: bool):
        self.hero_top_spacer.setVisible(idle)
        self.hero_header.setVisible(idle)
        self.idle_presets_wrap.setVisible(idle)
        self.hero_bottom_spacer.setVisible(idle or not self.playlist_drawer.isVisible())
        if idle:
            self.inspecting_card.stop()
            self.info_card.setVisible(False)
            self.playlist_drawer.setVisible(False)
            self.ambient_canvas.set_ambient_accent(None, animate=True)

    # -------------------------------------------------------------------------
    # URL & Event Handlers
    # -------------------------------------------------------------------------
    def _on_url_changed(self, text: str):
        url = text.strip()
        self.btn_clear.setVisible(bool(url))

        chip_text = ""
        if not url:
            chip_text = ""
        elif "youtube.com/shorts/" in url:
            chip_text = "Shorts"
        elif ("youtube.com" in url or "youtu.be" in url) and "list=" in url:
            chip_text = "YouTube Playlist"
        elif "youtube.com" in url or "youtu.be" in url:
            chip_text = "YouTube"
        elif "tiktok.com" in url:
            chip_text = "TikTok"
        elif "facebook.com" in url or "fb.watch" in url:
            chip_text = "Facebook"
        elif "instagram.com" in url:
            chip_text = "Instagram"
        elif "twitter.com" in url or "x.com" in url:
            chip_text = "X / Twitter"
        elif "reddit.com" in url:
            chip_text = "Reddit"
        elif "vimeo.com" in url:
            chip_text = "Vimeo"
        elif url.endswith((".mp4", ".mp3", ".m4a", ".flac", ".mkv", ".webm", ".wav")):
            chip_text = "Direct Media"

        self.platform_chip.setText(chip_text)
        self.platform_chip.setVisible(bool(chip_text))

    def _clear_url_input(self):
        self.url_input.clear()
        self.active_media_info = None
        self.progress_section.setVisible(False)
        self.success_frame.setVisible(False)
        self._set_idle_mode(True)

    def _paste_clipboard(self):
        clipboard = QApplication.clipboard()
        if clipboard:
            text = clipboard.text().strip()
            if text:
                self.url_input.setText(text)
                self._start_inspect()

    def _browse_destination_dir(self):
        curr = self.txt_dest_dir.text()
        chosen = QFileDialog.getExistingDirectory(self, "Select Download Directory", curr or str(Path.home() / "Downloads"))
        if chosen:
            self.txt_dest_dir.setText(chosen)
            self._update_disk_status()

    def _browse_settings_dir(self):
        curr = self.txt_settings_dir.text()
        chosen = QFileDialog.getExistingDirectory(self, "Select Default Directory", curr or str(Path.home() / "Downloads"))
        if chosen:
            self.txt_settings_dir.setText(chosen)

    # -------------------------------------------------------------------------
    # Playlist Explorer Handlers (Multi-Select & Exclusive Single-Video Pick!)
    # -------------------------------------------------------------------------
    def _checked_playlist_indices(self) -> List[int]:
        checked: List[int] = []
        for row in range(self.list_playlist_entries.count()):
            it = self.list_playlist_entries.item(row)
            if it.checkState() == Qt.CheckState.Checked:
                checked.append(int(it.data(Qt.ItemDataRole.UserRole)))
        return checked

    def _update_playlist_selected_counter(self):
        total = self.list_playlist_entries.count()
        checked = self._checked_playlist_indices()
        mode = self.combo_playlist_mode.currentData()
        if mode == "single":
            if len(checked) == 1:
                self.lbl_playlist_selected.setText(f"Video #{checked[0]}")
            else:
                self.lbl_playlist_selected.setText("Pick 1")
            return
        self.lbl_playlist_selected.setText(f"{len(checked)} / {total}")

    def _sync_playlist_mode_ui(self, mode: str, animate: bool = True):
        self.pl_mode_segmented.set_active(mode, animate=animate, emit_signal=False)
        is_single = mode == "single"
        # Keep text box and list ENABLED in Single Video mode so the user can pick 1 exact video!
        self.txt_playlist_items.setEnabled(True)
        self.list_playlist_entries.setEnabled(True)
        self.btn_pl_all.setVisible(not is_single)
        self.btn_pl_first5.setVisible(not is_single)
        if is_single:
            self.txt_playlist_items.setPlaceholderText("Pick 1 video below or type its number (e.g. 3)")
        else:
            self.txt_playlist_items.setPlaceholderText("Type items to select, e.g. 1, 3-5, 10")
        self._update_playlist_selected_counter()

    def _set_playlist_mode(self, mode: str, focus_input: bool = False):
        idx = self.combo_playlist_mode.findData(mode)
        if idx >= 0:
            if self.combo_playlist_mode.currentIndex() != idx:
                self.combo_playlist_mode.setCurrentIndex(idx)
            else:
                self._sync_playlist_mode_ui(mode, animate=True)
        if focus_input and mode in ("range", "single"):
            self.txt_playlist_items.setFocus()
            self.txt_playlist_items.selectAll()

    def _populate_playlist_drawer(self, entries: List[Dict[str, Any]]):
        self._updating_playlist_ui = True
        try:
            self.list_playlist_entries.clear()
            for idx, entry in enumerate(entries, 1):
                if isinstance(entry, dict):
                    item_title = entry.get("title") or entry.get("id") or f"Video {idx}"
                else:
                    item_title = f"Video {idx}"
                item = QListWidgetItem(f"{idx:02d}   {item_title}")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setData(Qt.ItemDataRole.UserRole, idx)
                self.list_playlist_entries.addItem(item)

            self.txt_playlist_items.clear()
            all_idx = self.combo_playlist_mode.findData("all")
            if all_idx >= 0:
                self.combo_playlist_mode.setCurrentIndex(all_idx)
            self._sync_playlist_mode_ui("all", animate=False)
        finally:
            self._updating_playlist_ui = False

    def _on_playlist_range_typed(self, text: str):
        if self._updating_playlist_ui:
            return
        total = self.list_playlist_entries.count()
        if total == 0:
            return
        self._updating_playlist_ui = True
        try:
            mode = self.combo_playlist_mode.currentData()
            clean = text.strip()
            if mode == "single":
                parsed = _parse_range_str(clean, total)
                chosen = parsed[0] if parsed else None
                for row in range(total):
                    it = self.list_playlist_entries.item(row)
                    idx = int(it.data(Qt.ItemDataRole.UserRole))
                    it.setCheckState(
                        Qt.CheckState.Checked if idx == chosen else Qt.CheckState.Unchecked
                    )
                self._sync_playlist_mode_ui("single", animate=False)
            elif not clean:
                for row in range(total):
                    self.list_playlist_entries.item(row).setCheckState(Qt.CheckState.Checked)
                all_idx = self.combo_playlist_mode.findData("all")
                if all_idx >= 0:
                    self.combo_playlist_mode.setCurrentIndex(all_idx)
                self._sync_playlist_mode_ui("all", animate=True)
            else:
                selected = set(_parse_range_str(clean, total))
                for row in range(total):
                    it = self.list_playlist_entries.item(row)
                    idx = int(it.data(Qt.ItemDataRole.UserRole))
                    it.setCheckState(
                        Qt.CheckState.Checked if idx in selected else Qt.CheckState.Unchecked
                    )
                range_idx = self.combo_playlist_mode.findData("range")
                if range_idx >= 0:
                    self.combo_playlist_mode.setCurrentIndex(range_idx)
                self._sync_playlist_mode_ui("range", animate=True)
        finally:
            self._updating_playlist_ui = False

    def _on_playlist_item_changed(self, item: QListWidgetItem):
        if self._updating_playlist_ui:
            return
        self._updating_playlist_ui = True
        try:
            mode = self.combo_playlist_mode.currentData()
            if mode == "single":
                # Exclusive single-video selection!
                if item.checkState() == Qt.CheckState.Checked:
                    chosen_idx = int(item.data(Qt.ItemDataRole.UserRole))
                    for row in range(self.list_playlist_entries.count()):
                        other = self.list_playlist_entries.item(row)
                        if other is not item:
                            other.setCheckState(Qt.CheckState.Unchecked)
                    self.txt_playlist_items.setText(str(chosen_idx))
                else:
                    self.txt_playlist_items.clear()
                self._sync_playlist_mode_ui("single", animate=False)
            else:
                checked = self._checked_playlist_indices()
                self.txt_playlist_items.setText(_indices_to_range_str(checked))
                range_idx = self.combo_playlist_mode.findData("range")
                if range_idx >= 0:
                    self.combo_playlist_mode.setCurrentIndex(range_idx)
                self._sync_playlist_mode_ui("range", animate=True)
        finally:
            self._updating_playlist_ui = False

    def _on_playlist_mode_changed(self):
        if self._updating_playlist_ui:
            return
        mode = self.combo_playlist_mode.currentData()
        self._updating_playlist_ui = True
        try:
            if mode == "all":
                self.txt_playlist_items.clear()
                for row in range(self.list_playlist_entries.count()):
                    self.list_playlist_entries.item(row).setCheckState(Qt.CheckState.Checked)
            elif mode == "single":
                # Deselect all items so the user cleanly picks 1 video!
                self.txt_playlist_items.clear()
                for row in range(self.list_playlist_entries.count()):
                    self.list_playlist_entries.item(row).setCheckState(Qt.CheckState.Unchecked)
            self._sync_playlist_mode_ui(mode, animate=True)
        finally:
            self._updating_playlist_ui = False

    def _playlist_select_all(self):
        self._updating_playlist_ui = True
        try:
            for row in range(self.list_playlist_entries.count()):
                self.list_playlist_entries.item(row).setCheckState(Qt.CheckState.Checked)
            self.txt_playlist_items.clear()
            all_idx = self.combo_playlist_mode.findData("all")
            if all_idx >= 0:
                self.combo_playlist_mode.setCurrentIndex(all_idx)
            self._sync_playlist_mode_ui("all", animate=True)
        finally:
            self._updating_playlist_ui = False

    def _playlist_select_first_five(self):
        self._updating_playlist_ui = True
        try:
            checked: List[int] = []
            for row in range(self.list_playlist_entries.count()):
                it = self.list_playlist_entries.item(row)
                if row < 5:
                    it.setCheckState(Qt.CheckState.Checked)
                    checked.append(int(it.data(Qt.ItemDataRole.UserRole)))
                else:
                    it.setCheckState(Qt.CheckState.Unchecked)
            self.txt_playlist_items.setText(_indices_to_range_str(checked))
            range_idx = self.combo_playlist_mode.findData("range")
            if range_idx >= 0:
                self.combo_playlist_mode.setCurrentIndex(range_idx)
            self._sync_playlist_mode_ui("range", animate=True)
        finally:
            self._updating_playlist_ui = False

    def _playlist_select_none(self):
        self._updating_playlist_ui = True
        try:
            for row in range(self.list_playlist_entries.count()):
                self.list_playlist_entries.item(row).setCheckState(Qt.CheckState.Unchecked)
            self.txt_playlist_items.clear()
            curr_mode = self.combo_playlist_mode.currentData()
            target_mode = "single" if curr_mode == "single" else "range"
            t_idx = self.combo_playlist_mode.findData(target_mode)
            if t_idx >= 0:
                self.combo_playlist_mode.setCurrentIndex(t_idx)
            self._sync_playlist_mode_ui(target_mode, animate=True)
        finally:
            self._updating_playlist_ui = False

    # -------------------------------------------------------------------------
    # Media Inspection Logic (With Loader & Animated Result Reveal!)
    # -------------------------------------------------------------------------
    def _start_inspect(self):
        url = self.url_input.text().strip()
        if not url:
            GlassModalDialog.alert(
                self,
                "No URL Provided",
                "Please enter or paste a video link first.",
                variant="warning",
                is_light=(self.current_theme == "light"),
            )
            return

        self._is_inspecting = True
        self.btn_inspect.setEnabled(False)
        self.btn_inspect.setIcon(QIcon())  # Cleanly remove arrow head while inspecting!
        self.btn_inspect.setText("Inspecting")
        self.lbl_progress_status.setText("Inspecting link...")

        # Show animated inspecting card in the body
        self.idle_presets_wrap.setVisible(False)
        self.info_card.setVisible(False)
        self.playlist_drawer.setVisible(False)
        self.inspecting_card.start("Inspecting link...")

        browser_choice = self.combo_browser.currentData()
        if browser_choice == "none":
            browser_choice = None

        self.current_inspect_worker = InspectWorker(url=url, browser=browser_choice)
        self.current_inspect_worker.info_ready.connect(self._on_inspect_success)
        self.current_inspect_worker.error.connect(self._on_inspect_error)
        self.current_inspect_worker.start()

    def _finish_inspect_button(self):
        self._is_inspecting = False
        self.btn_inspect.setEnabled(True)
        self.btn_inspect.setText(" Go")
        self.btn_inspect.setIcon(render_icon("arrow_right", "#ffffff", 15))
        self.inspecting_card.stop()

    def _on_inspect_success(self, info: dict):
        self._finish_inspect_button()
        self.active_media_info = info

        title = info.get("title") or "Unknown Media"
        display_title = _format_display_title(title, max_chars=96)
        uploader = info.get("uploader") or info.get("channel") or info.get("creator") or "Unknown"
        duration_sec = info.get("duration")
        duration_str = format_duration(duration_sec) if duration_sec else None

        self.lbl_info_title.setText(display_title)
        self.lbl_info_title.setToolTip(title)
        self.lbl_info_uploader.setText(_elide_inline_text(uploader, max_chars=30))
        if duration_str:
            self.lbl_info_duration.setText(duration_str)
            self.lbl_info_duration.setVisible(True)
        else:
            self.lbl_info_duration.setVisible(False)

        views = info.get("view_count")
        if views is not None:
            self.lbl_info_views.setText(f"{views:,} views")
            self.lbl_info_views.setVisible(True)
        else:
            self.lbl_info_views.setVisible(False)

        is_playlist = bool(info.get("is_playlist", False))
        entries = info.get("entries") or []
        if is_playlist:
            count = info.get("playlist_count") or len(entries)
            self.lbl_info_type.setText(f"Playlist · {count} items")
            self._populate_playlist_drawer(entries)
            self.playlist_drawer.setVisible(True)
        else:
            if info.get("is_youtube_shorts"):
                self.lbl_info_type.setText("YouTube Shorts")
            elif info.get("is_tiktok"):
                self.lbl_info_type.setText("TikTok · No Watermark")
            else:
                self.lbl_info_type.setText("Video")
            self.playlist_drawer.setVisible(False)

        thumb_bytes = info.get("_thumbnail_bytes")
        self.lbl_thumbnail.setPixmap(
            _make_rounded_thumbnail(
                thumb_bytes,
                width=236,
                height=133,
                is_playlist=is_playlist,
                is_audio=self.radio_audio.isChecked(),
            )
        )

        # Smoothly morph the ambient backdrop to match the artwork's dominant color
        self.ambient_canvas.set_ambient_accent(_extract_dominant_color(thumb_bytes), animate=True)

        self.info_card.setVisible(True)
        self.success_frame.setVisible(False)
        self.progress_section.setVisible(False)
        self._set_idle_mode(False)
        self.lbl_progress_status.setText(f"Ready: {title}")

        # Smooth staggered reveal animation for the results!
        if self.isVisible():
            fade_in_widget(self.info_card, duration=280, delay=0)
            if is_playlist:
                fade_in_widget(self.playlist_drawer, duration=300, delay=75)

    def _on_inspect_error(self, err_msg: str):
        self._finish_inspect_button()
        self._set_idle_mode(True)
        self.lbl_progress_status.setText("Inspection failed.")

        GlassModalDialog.alert(
            self,
            "Media Analysis Error",
            "Could not analyze or extract media from this link.",
            detail=f"{err_msg}\n\nTip: If this platform requires login or verification, ensure browser session cookies are selected.",
            variant="warning",
            is_light=(self.current_theme == "light"),
        )

    # -------------------------------------------------------------------------
    # Download Execution Logic
    # -------------------------------------------------------------------------
    def _resolve_single_entry_url(self, index_1based: int) -> Optional[str]:
        """Resolve a direct video URL for a chosen 1-based playlist entry if available."""
        if not self.active_media_info:
            return None
        entries = self.active_media_info.get("entries") or []
        if 1 <= index_1based <= len(entries):
            entry = entries[index_1based - 1]
            if isinstance(entry, dict):
                direct = entry.get("webpage_url") or entry.get("url")
                if isinstance(direct, str) and direct.startswith(("http://", "https://")):
                    return direct
                vid = entry.get("id")
                if isinstance(vid, str) and len(vid) == 11:
                    return f"https://www.youtube.com/watch?v={vid}"
        return None

    def _start_download(self):
        url = self.url_input.text().strip()
        if not url:
            GlassModalDialog.alert(
                self,
                "No URL",
                "Please enter a media URL before starting download.",
                variant="warning",
                is_light=(self.current_theme == "light"),
            )
            return

        dest_dir = self.txt_dest_dir.text().strip() or str(Path.home() / "Downloads" / "vdown")
        Path(dest_dir).mkdir(parents=True, exist_ok=True)

        is_audio = self.radio_audio.isChecked()
        quality = self.combo_quality.currentData() if not is_audio else None
        video_fmt = self.combo_video_format.currentData() if not is_audio else None
        audio_fmt = self.combo_audio_format.currentData() if is_audio else "mp3"
        audio_qual = self.combo_audio_quality.currentData() if is_audio else "320"
        playlist_items = self.txt_playlist_items.text().strip() or None

        browser_choice = self.combo_browser.currentData()
        if browser_choice == "none":
            browser_choice = None

        target_url = url
        if self.playlist_drawer.isVisible():
            pl_mode = self.combo_playlist_mode.currentData()
            if pl_mode == "single":
                checked = self._checked_playlist_indices()
                if len(checked) == 1:
                    entry_url = self._resolve_single_entry_url(checked[0])
                    if entry_url:
                        target_url = entry_url
                        is_playlist_url = False
                        playlist_items = None
                    else:
                        is_playlist_url = True
                        playlist_items = str(checked[0])
                else:
                    is_playlist_url = False
                    playlist_items = None
            else:
                is_playlist_url = True
        else:
            is_playlist_url = bool(playlist_items) or ("list=" in url.lower())

        self.btn_download.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.btn_cancel.setVisible(True)
        self.success_frame.setVisible(False)
        self.progress_section.setVisible(True)
        if self.isVisible():
            fade_in_widget(self.progress_section, duration=200)
        self.progress_bar.setValue(0)
        self.lbl_progress_status.setText("Starting download...")
        self.lbl_progress_size.setText("")
        self.lbl_progress_speed.setText("Connecting...")
        self.lbl_progress_speed.setVisible(True)
        self.lbl_progress_eta.setText("ETA --:--")
        self.lbl_progress_eta.setVisible(True)

        self.current_download_worker = DownloadWorker(
            url=target_url,
            output_dir=dest_dir,
            quality=quality,
            audio_only=is_audio,
            audio_format=audio_fmt,
            audio_quality=audio_qual,
            video_format=video_fmt,
            playlist=is_playlist_url,
            playlist_items=playlist_items,
            browser=browser_choice,
            embed_thumbnail=self.chk_embed_thumbnail.isChecked(),
            embed_metadata=self.chk_embed_metadata.isChecked(),
            embed_subs=self.chk_embed_subs.isChecked(),
        )

        self.current_download_worker.progress_updated.connect(self._on_download_progress)
        self.current_download_worker.download_finished.connect(self._on_download_finished)
        self.current_download_worker.download_error.connect(self._on_download_error)
        self.current_download_worker.start()

    def _cancel_download(self):
        if self.current_download_worker:
            self.current_download_worker.cancel()
            self.lbl_progress_status.setText("Cancelling download...")
            self.btn_cancel.setEnabled(False)

    def _on_download_progress(self, data: dict):
        self.progress_section.setVisible(True)
        percent = int(data.get("percent", 0))
        self.progress_bar.setValue(percent)

        downloaded_str = data.get("downloaded_str", "0 B")
        total_str = data.get("total_str", "Unknown")
        speed_str = data.get("speed_str")
        eta_str = data.get("eta_str")
        filename = data.get("filename") or "Media"
        p_idx = data.get("playlist_index")
        p_count = data.get("playlist_count")

        prefix = f"[{p_idx}/{p_count}] " if p_idx and p_count else ""

        status = data.get("status")
        if status == "finished":
            self.lbl_progress_status.setText(f"{prefix}Finalizing {filename}...")
        else:
            self.lbl_progress_status.setText(f"{prefix}Downloading {percent}%")

        self.lbl_progress_size.setText(f"{downloaded_str} / {total_str}")
        if speed_str:
            self.lbl_progress_speed.setText(speed_str)
            self.lbl_progress_speed.setVisible(True)
        if eta_str:
            self.lbl_progress_eta.setText(f"ETA {eta_str}")
            self.lbl_progress_eta.setVisible(True)

    def _on_download_finished(self, filepath: str):
        self.btn_download.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setVisible(False)
        self.progress_bar.setValue(100)
        self.progress_section.setVisible(False)

        p = Path(filepath)
        self.lbl_progress_status.setText(f"Completed: {p.name}")
        self.lbl_progress_speed.setVisible(False)
        self.lbl_progress_eta.setVisible(False)

        self.last_downloaded_path = filepath
        self.lbl_success_message.setText(f"Saved: {_elide_inline_text(p.name, max_chars=58)}")
        self.lbl_success_message.setToolTip(str(filepath))
        self.success_frame.setVisible(True)
        if self.isVisible():
            fade_in_widget(self.success_frame, duration=240)

        if p.is_dir():
            files = [
                f for f in p.iterdir()
                if f.is_file() and not f.name.endswith((".part", ".ytdl")) and not f.name.startswith(".")
            ]
            total_bytes = sum(f.stat().st_size for f in files)
            size_str = format_bytes(total_bytes) if files else "Unknown"
            type_str = f"PLAYLIST ({len(files)})"
            title_str = p.name
        else:
            size_str = format_bytes(p.stat().st_size) if p.exists() else "Unknown"
            type_str = p.suffix.lstrip(".").upper() or "MEDIA"
            title_str = p.stem

        thumb_bytes = self.active_media_info.get("_thumbnail_bytes") if self.active_media_info else None
        cached_thumb = _cache_thumbnail_bytes(filepath, thumb_bytes)

        entry = {
            "title": title_str,
            "filename": p.name,
            "path": str(filepath),
            "size": size_str,
            "type": type_str,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "thumbnail": cached_thumb,
        }
        self.download_history.insert(0, entry)
        self._save_history()
        self._refresh_history_table()
        self._update_disk_status()

    def _on_download_error(self, err_msg: str):
        self.btn_download.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setVisible(False)
        self.lbl_progress_status.setText("Download failed")
        self.lbl_progress_speed.setVisible(False)
        self.lbl_progress_eta.setVisible(False)

        GlassModalDialog.alert(
            self,
            "Download Error",
            "Failed to download media.",
            detail=err_msg,
            variant="danger",
            is_light=(self.current_theme == "light"),
        )

    def _open_completed_file(self):
        if self.last_downloaded_path:
            _open_file_in_system(self.last_downloaded_path)

    def _show_completed_folder(self):
        if self.last_downloaded_path:
            _reveal_in_file_manager(self.last_downloaded_path)

    # -------------------------------------------------------------------------
    # History & Library Management (Thumbnails + Delete File!)
    # -------------------------------------------------------------------------
    def _delete_history_item(self, item: Dict[str, Any]):
        raw_title = item.get("title") or item.get("filename") or "this item"
        short_title = _elide_inline_text(raw_title, max_chars=64)
        path_str = item.get("path", "")
        p = Path(path_str) if path_str else None
        exists_on_disk = bool(p and p.exists())

        prompt = (
            f"Delete “{short_title}” from your computer and remove it from Library?"
            if exists_on_disk
            else f"Remove “{short_title}” from your Library history?"
        )
        confirmed = GlassModalDialog.confirm(
            self,
            "Delete File" if exists_on_disk else "Remove from Library",
            prompt,
            confirm_text="Delete" if exists_on_disk else "Remove",
            cancel_text="Cancel",
            variant="danger",
            is_light=(self.current_theme == "light"),
        )
        if not confirmed:
            return

        if exists_on_disk and p is not None:
            try:
                if p.is_dir():
                    shutil.rmtree(p)
                else:
                    p.unlink()
            except Exception as e:
                GlassModalDialog.alert(
                    self,
                    "Delete Failed",
                    "Could not delete file from disk.",
                    detail=str(e),
                    variant="danger",
                    is_light=(self.current_theme == "light"),
                )
                return

        # Clean up cached thumbnail if present
        thumb = item.get("thumbnail")
        if thumb and Path(thumb).is_file():
            try:
                Path(thumb).unlink()
            except Exception:
                pass

        if item in self.download_history:
            self.download_history.remove(item)
        self._save_history()
        self._refresh_history_table()
        self._update_disk_status()

    def _refresh_history_table(self):
        query = ""
        if hasattr(self, "txt_history_search"):
            query = self.txt_history_search.text().strip().lower()

        filtered = [
            item for item in self.download_history
            if not query
            or query in str(item.get("title", "")).lower()
            or query in str(item.get("filename", "")).lower()
            or query in str(item.get("type", "")).lower()
        ]

        total = len(self.download_history)
        if hasattr(self, "nav_capsule"):
            self.nav_capsule.set_text("library", f"Library ({total})" if total > 0 else "Library")
        if hasattr(self, "lbl_history_count"):
            if query:
                self.lbl_history_count.setText(f"{len(filtered)} / {total} items")
            else:
                self.lbl_history_count.setText(f"{total} item{'s' if total != 1 else ''}")

        fg = self._icon_color()
        danger_fg = "#fda4af" if self.current_theme == "dark" else "#dc2626"

        self.table_history.setRowCount(0)
        for i, item in enumerate(filtered):
            self.table_history.insertRow(i)

            # Column 0: Crisp Rounded Thumbnail + Title + Subtitle
            media_cell = QWidget()
            mc_layout = QHBoxLayout(media_cell)
            mc_layout.setContentsMargins(10, 6, 8, 6)
            mc_layout.setSpacing(12)

            type_str = str(item.get("type", "MP4"))
            is_pl = "PLAYLIST" in type_str.upper()
            is_aud = type_str.upper() in ("MP3", "FLAC", "M4A", "WAV", "OPUS", "AAC")
            thumb_bytes = _load_or_extract_library_thumb_bytes(item)

            thumb_lbl = QLabel()
            thumb_lbl.setFixedSize(76, 43)
            thumb_lbl.setPixmap(
                _make_rounded_thumbnail(
                    thumb_bytes,
                    width=76,
                    height=43,
                    is_playlist=is_pl,
                    is_audio=is_aud,
                    corner_radius=7.0,
                    show_badge=False,
                )
            )
            mc_layout.addWidget(thumb_lbl)

            text_col = QVBoxLayout()
            text_col.setSpacing(2)
            text_col.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            raw_item_title = item.get("title", item.get("filename", "Media"))
            t_lbl = QLabel(_elide_inline_text(raw_item_title, max_chars=56))
            t_lbl.setToolTip(raw_item_title)
            t_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
            text_col.addWidget(t_lbl)

            p_str = item.get("path", "")
            short_p = str(Path(p_str).parent).replace(str(Path.home()), "~") if p_str else ""
            sub_lbl = QLabel(short_p)
            sub_lbl.setObjectName("MutedText")
            text_col.addWidget(sub_lbl)
            mc_layout.addLayout(text_col, stretch=1)

            self.table_history.setCellWidget(i, 0, media_cell)
            self.table_history.setItem(i, 1, QTableWidgetItem(type_str))
            self.table_history.setItem(i, 2, QTableWidgetItem(item.get("size", "Unknown")))
            self.table_history.setItem(i, 3, QTableWidgetItem(item.get("date", "")))

            # Actions: Open + Folder + Delete
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(6, 4, 8, 4)
            actions_layout.setSpacing(6)

            path = item.get("path", "")
            btn_play = QPushButton(" Open")
            btn_play.setObjectName("CompactButton")
            btn_play.setIcon(render_icon("play", fg, 11))
            btn_play.setIconSize(QSize(11, 11))
            btn_play.clicked.connect(lambda checked, p=path: _open_file_in_system(p))
            actions_layout.addWidget(btn_play)

            btn_folder = QPushButton(" Folder")
            btn_folder.setObjectName("CompactButton")
            btn_folder.setIcon(render_icon("folder", fg, 11))
            btn_folder.setIconSize(QSize(11, 11))
            btn_folder.clicked.connect(lambda checked, p=path: _reveal_in_file_manager(p))
            actions_layout.addWidget(btn_folder)

            btn_delete = QPushButton()
            btn_delete.setObjectName("DangerButton")
            btn_delete.setFixedSize(30, 26)
            btn_delete.setIcon(render_icon("trash", danger_fg, 12))
            btn_delete.setIconSize(QSize(12, 12))
            btn_delete.setToolTip("Delete file from disk and remove from Library")
            btn_delete.clicked.connect(lambda checked, it=item: self._delete_history_item(it))
            actions_layout.addWidget(btn_delete)

            self.table_history.setCellWidget(i, 4, actions_widget)

    def _load_history(self) -> List[Dict[str, Any]]:
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_history(self):
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.download_history[:100], f, indent=2)
        except Exception:
            pass

    def _clear_history(self):
        confirmed = GlassModalDialog.confirm(
            self,
            "Clear Library History",
            "Remove all download records from your Library? Downloaded files on disk will not be deleted.",
            confirm_text="Clear All",
            cancel_text="Cancel",
            variant="danger",
            is_light=(self.current_theme == "light"),
        )
        if confirmed:
            self.download_history.clear()
            self._save_history()
            self._refresh_history_table()

    # -------------------------------------------------------------------------
    # Settings Management
    # -------------------------------------------------------------------------
    def _load_settings(self) -> Dict[str, Any]:
        default_settings = {
            "download_dir": str(Path.home() / "Downloads" / "vdown"),
            "default_quality": "best",
            "default_audio": "mp3",
            "theme": "dark",
        }
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    default_settings.update(data)
            except Exception:
                pass
        return default_settings

    def _save_settings(self):
        self.settings["download_dir"] = self.txt_settings_dir.text().strip()
        self.settings["default_quality"] = self.combo_settings_quality.currentData()
        self.settings["default_audio"] = self.combo_settings_audio.currentData()
        self.settings["theme"] = self.current_theme
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
            self.txt_dest_dir.setText(self.settings["download_dir"])
            self._apply_default_settings_to_ui()
            self._update_disk_status()
            GlassModalDialog.alert(
                self,
                "Settings Saved",
                "Your preferences have been updated.",
                variant="success",
                is_light=(self.current_theme == "light"),
            )
        except Exception as e:
            GlassModalDialog.alert(
                self,
                "Error Saving Settings",
                "Could not save your preferences.",
                detail=str(e),
                variant="danger",
                is_light=(self.current_theme == "light"),
            )

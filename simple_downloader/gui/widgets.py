"""Custom animated Liquid Glass widgets, delegates, and transition effects for VDown GUI."""

import math
from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QListView,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)
from simple_downloader.gui.icons import render_icon


def fade_in_widget(widget: QWidget, duration: int = 240, delay: int = 0) -> None:
    """Smoothly fade a widget in from transparent to opaque, then clean up its effect."""
    if widget is None:
        return

    def _start():
        if not widget.isVisible():
            return
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(0.0)
        widget.setGraphicsEffect(effect)

        anim = QPropertyAnimation(effect, b"opacity", widget)
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        def _cleanup():
            # Keep widget crisp after animation finishes
            if widget.graphicsEffect() is effect:
                widget.setGraphicsEffect(None)

        anim.finished.connect(_cleanup)
        widget._active_fade_anim = anim  # Keep reference alive
        anim.start()

    if delay > 0:
        QTimer.singleShot(delay, _start)
    else:
        _start()


class SlidingSegmentedControl(QFrame):
    """Glass capsule segmented control with a smoothly gliding rounded active pill."""

    selection_changed = pyqtSignal(str)

    def __init__(
        self,
        items: List[Tuple[str, str]],
        height: int = 34,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._is_light = False
        self._keys: List[str] = []
        self._buttons: Dict[str, QPushButton] = {}
        self._active_key: Optional[str] = None
        self._pill_rect = QRectF()
        self._anim: Optional[QVariantAnimation] = None
        self._radius = height / 2.0

        self.setFixedHeight(height)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(2)

        for label, key in items:
            btn = QPushButton(label, self)
            btn.setCheckable(True)
            btn.setFlat(True)
            btn.setFixedHeight(height - 6)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                "QPushButton { background: transparent; border: none; padding: 0px 15px; "
                "font-size: 12px; font-weight: 600; }"
            )
            btn.clicked.connect(lambda checked, k=key: self.set_active(k, animate=True, emit_signal=True))
            layout.addWidget(btn)
            self._keys.append(key)
            self._buttons[key] = btn

        if self._keys:
            self.set_active(self._keys[0], animate=False, emit_signal=False)

    def button(self, key: str) -> QPushButton:
        return self._buttons[key]

    def set_text(self, key: str, text: str) -> None:
        if key in self._buttons:
            self._buttons[key].setText(text)
            self.updateGeometry()
            QTimer.singleShot(0, self._snap_pill)

    def set_icon(self, key: str, icon: QIcon, size: int = 13) -> None:
        if key in self._buttons:
            self._buttons[key].setIcon(icon)
            self._buttons[key].setIconSize(QSize(size, size))

    def set_theme(self, is_light: bool) -> None:
        self._is_light = is_light
        self._update_button_colors()
        self.update()

    def _update_button_colors(self) -> None:
        for key, btn in self._buttons.items():
            active = key == self._active_key
            if self._is_light:
                color = "#0f172a" if active else "#64748b"
            else:
                color = "#ffffff" if active else "#94a3b8"
            btn.setStyleSheet(
                f"QPushButton {{ background: transparent; border: none; padding: 0px 14px; "
                f"font-size: 12px; font-weight: 600; color: {color}; }}"
            )

    def active_key(self) -> Optional[str]:
        return self._active_key

    def set_active(self, key: str, animate: bool = True, emit_signal: bool = False) -> None:
        if key not in self._buttons:
            return
        changed = key != self._active_key
        self._active_key = key
        for k, btn in self._buttons.items():
            btn.setChecked(k == key)
        self._update_button_colors()

        target = QRectF(self._buttons[key].geometry())
        if target.width() <= 0:
            QTimer.singleShot(0, self._snap_pill)
        elif animate and self._pill_rect.width() > 0 and target != self._pill_rect:
            if self._anim is not None:
                self._anim.stop()
            anim = QVariantAnimation(self)
            anim.setDuration(230)
            anim.setStartValue(self._pill_rect)
            anim.setEndValue(target)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.valueChanged.connect(self._on_anim_val)
            self._anim = anim
            anim.start()
        else:
            self._pill_rect = target
            self.update()

        if emit_signal and changed:
            self.selection_changed.emit(key)

    def _on_anim_val(self, val) -> None:
        self._pill_rect = val
        self.update()

    def _snap_pill(self) -> None:
        if self._active_key and self._active_key in self._buttons:
            g = self._buttons[self._active_key].geometry()
            if g.width() > 0:
                self._pill_rect = QRectF(g)
                self.update()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._snap_pill()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        QTimer.singleShot(0, self._snap_pill)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        r = rect.height() / 2.0

        # Outer glass capsule track
        if self._is_light:
            track_bg = QColor(15, 23, 42, 16)
            track_border = QColor(15, 23, 42, 20)
            pill_bg = QColor(255, 255, 255, 240)
            pill_border = QColor(15, 23, 42, 22)
        else:
            track_bg = QColor(255, 255, 255, 13)
            track_border = QColor(255, 255, 255, 22)
            pill_bg = QColor(255, 255, 255, 34)
            pill_border = QColor(255, 255, 255, 36)

        p.setPen(QPen(track_border, 1.0))
        p.setBrush(track_bg)
        p.drawRoundedRect(rect, r, r)

        # Sliding rounded active pill
        if self._pill_rect.width() > 4 and self._pill_rect.height() > 4:
            pr = self._pill_rect.height() / 2.0
            p.setPen(QPen(pill_border, 1.0))
            p.setBrush(pill_bg)
            p.drawRoundedRect(self._pill_rect, pr, pr)

        p.end()


class ThemeTransitionOverlay(QWidget):
    """Smooth circular radial reveal overlay when transitioning between Dark & Light themes."""

    def __init__(self, parent: QWidget, old_pixmap: QPixmap, origin: QPoint, to_light: bool):
        super().__init__(parent)
        self._old_pixmap = old_pixmap
        self._origin = QPointF(origin)
        self._to_light = to_light
        self._progress = 0.0

        self.setGeometry(parent.rect())
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.show()
        self.raise_()

        w, h = float(self.width()), float(self.height())
        self._max_radius = max(
            math.hypot(self._origin.x(), self._origin.y()),
            math.hypot(w - self._origin.x(), self._origin.y()),
            math.hypot(self._origin.x(), h - self._origin.y()),
            math.hypot(w - self._origin.x(), h - self._origin.y()),
        ) + 24.0

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(400)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_step)
        self._anim.finished.connect(self._on_done)
        self._anim.start()

    def _on_step(self, val: float) -> None:
        self._progress = float(val)
        self.update()

    def _on_done(self) -> None:
        self.hide()
        self.deleteLater()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        radius = self._max_radius * self._progress

        # Punch an expanding circular hole through the old snapshot to reveal the new theme underneath
        full = QPainterPath()
        full.addRect(QRectF(self.rect()))
        hole = QPainterPath()
        hole.addEllipse(self._origin, radius, radius)
        clip = full.subtracted(hole)

        p.save()
        p.setClipPath(clip)
        p.setOpacity(max(0.0, 1.0 - self._progress * 0.35))
        p.drawPixmap(0, 0, self._old_pixmap)
        p.restore()

        # Subtle luminous wavefront ring on the expanding circle edge
        if 0.02 < self._progress < 0.96:
            ring_alpha = int(120 * (1.0 - self._progress))
            ring_color = QColor(56, 189, 248, ring_alpha) if not self._to_light else QColor(37, 99, 235, ring_alpha)
            p.setPen(QPen(ring_color, 2.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(self._origin, radius, radius)

        p.end()


class _OrbitalSpinner(QWidget):
    """Smooth 60fps glowing orbital arc spinner."""

    def __init__(self, size: int = 28, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._angle = 0.0
        self.setFixedSize(size, size)

    def advance(self, delta: float = 7.5) -> None:
        self._angle = (self._angle + delta) % 360.0
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(3.0, 3.0, self.width() - 6.0, self.height() - 6.0)
        # Subtle track
        p.setPen(QPen(QColor(56, 189, 248, 45), 2.5))
        p.drawEllipse(rect)

        # Glowing sweeping arc
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, QColor("#2563eb"))
        grad.setColorAt(0.5, QColor("#38bdf8"))
        grad.setColorAt(1.0, QColor("#34d399"))
        pen = QPen(grad, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, int(-self._angle * 16), 115 * 16)
        p.end()


class _ShimmerBar(QWidget):
    """Indeterminate luminous shimmer bar for active inspection."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._pos = -0.35
        self.setFixedHeight(4)

    def advance(self, delta: float = 0.025) -> None:
        self._pos += delta
        if self._pos > 1.35:
            self._pos = -0.35
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        r = h / 2.0

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(148, 163, 184, 38))
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)

        seg_w = w * 0.36
        cx = self._pos * w
        grad = QLinearGradient(cx - seg_w / 2.0, 0, cx + seg_w / 2.0, 0)
        grad.setColorAt(0.0, QColor(37, 99, 235, 0))
        grad.setColorAt(0.35, QColor(37, 99, 235, 230))
        grad.setColorAt(0.65, QColor(56, 189, 248, 255))
        grad.setColorAt(1.0, QColor(52, 211, 153, 0))

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), r, r)
        p.setClipPath(clip)
        p.setBrush(grad)
        p.drawRect(QRectF(cx - seg_w / 2.0, 0, seg_w, h))
        p.end()


class InspectingLoaderCard(QFrame):
    """Frosted-glass animated status card shown in the body while inspecting a URL."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("GlassCard")
        self.setMaximumWidth(640)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(14)

        top = QHBoxLayout()
        top.setSpacing(14)

        self._spinner = _OrbitalSpinner(30, self)
        top.addWidget(self._spinner)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        self.lbl_title = QLabel("Inspecting link...")
        self.lbl_title.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.lbl_sub = QLabel("Fetching video metadata, artwork, and available streams")
        self.lbl_sub.setObjectName("SubText")
        text_col.addWidget(self.lbl_title)
        text_col.addWidget(self.lbl_sub)
        top.addLayout(text_col, stretch=1)
        layout.addLayout(top)

        self._shimmer = _ShimmerBar(self)
        layout.addWidget(self._shimmer)

        self._tick_count = 0
        self._timer = QTimer(self)
        self._timer.setInterval(20)
        self._timer.timeout.connect(self._tick)

    def start(self, label: str = "Inspecting link...") -> None:
        self.lbl_title.setText(label)
        self._tick_count = 0
        self.setVisible(True)
        if not self._timer.isActive():
            self._timer.start()
        fade_in_widget(self, duration=200)

    def stop(self) -> None:
        self._timer.stop()
        self.setVisible(False)

    def _tick(self) -> None:
        self._spinner.advance(7.5)
        self._shimmer.advance(0.022)
        self._tick_count += 1
        if self._tick_count % 22 == 0:
            dots = "." * (((self._tick_count // 22) % 3) + 1)
            self.lbl_title.setText(f"Inspecting link{dots}")


class PlaylistTrackDelegate(QStyledItemDelegate):
    """Custom delegate rendering playlist tracks with an eye-catching glowing selection dot."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._is_light = False

    def set_theme(self, is_light: bool) -> None:
        self._is_light = is_light

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        return QSize(option.rect.width(), 38)

    def editorEvent(self, event, model, option, index) -> bool:
        if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            if option.rect.contains(event.position().toPoint()):
                curr = index.data(Qt.ItemDataRole.CheckStateRole)
                is_checked = curr in (Qt.CheckState.Checked, Qt.CheckState.Checked.value)
                nxt = Qt.CheckState.Unchecked if is_checked else Qt.CheckState.Checked
                model.setData(index, nxt, Qt.ItemDataRole.CheckStateRole)
                return True
        return False

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(option.rect).adjusted(3, 2, -3, -2)
        check_state = index.data(Qt.ItemDataRole.CheckStateRole)
        is_checked = check_state in (Qt.CheckState.Checked, Qt.CheckState.Checked.value)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        # Row background highlight
        if is_checked:
            bg = QColor(37, 99, 235, 22) if self._is_light else QColor(56, 189, 248, 22)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(rect, 9.0, 9.0)
        elif is_hovered:
            bg = QColor(15, 23, 42, 12) if self._is_light else QColor(255, 255, 255, 13)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(rect, 9.0, 9.0)

        # Eye-catching Glowing Selection Dot on the left
        dot_cx = rect.left() + 20.0
        dot_cy = rect.center().y()
        if is_checked:
            # Soft outer glow aura
            halo = QRadialGradient(QPointF(dot_cx, dot_cy), 12.0)
            if self._is_light:
                halo.setColorAt(0.0, QColor(37, 99, 235, 110))
                halo.setColorAt(1.0, QColor(37, 99, 235, 0))
            else:
                halo.setColorAt(0.0, QColor(56, 189, 248, 135))
                halo.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(QPointF(dot_cx, dot_cy), 11.5, 11.5)

            # Vibrant gradient orb
            orb = QLinearGradient(dot_cx - 6, dot_cy - 6, dot_cx + 6, dot_cy + 6)
            orb.setColorAt(0.0, QColor("#38bdf8"))
            orb.setColorAt(1.0, QColor("#2563eb"))
            painter.setBrush(orb)
            painter.drawEllipse(QPointF(dot_cx, dot_cy), 6.2, 6.2)

            # Crisp bright inner pinpoint dot
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(QPointF(dot_cx, dot_cy), 2.3, 2.3)
        else:
            ring_color = QColor(148, 163, 184, 170) if self._is_light else QColor(148, 163, 184, 110)
            painter.setPen(QPen(ring_color, 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(dot_cx, dot_cy), 6.0, 6.0)

        # Track number & title
        idx_num = index.data(Qt.ItemDataRole.UserRole)
        raw_text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        # Split out leading "01   Title" cleanly if present
        title = raw_text
        num_str = f"{int(idx_num):02d}" if idx_num is not None else ""
        if num_str and raw_text.startswith(num_str):
            title = raw_text[len(num_str):].strip()

        num_rect = QRectF(rect.left() + 38.0, rect.top(), 26.0, rect.height())
        num_color = QColor("#2563eb") if (is_checked and self._is_light) else (
            QColor("#38bdf8") if is_checked else QColor("#64748b")
        )
        num_font = QFont(option.font)
        num_font.setPointSize(9)
        num_font.setBold(is_checked)
        painter.setFont(num_font)
        painter.setPen(num_color)
        painter.drawText(num_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, num_str)

        title_rect = QRectF(rect.left() + 68.0, rect.top(), rect.width() - 80.0, rect.height())
        title_font = QFont(option.font)
        title_font.setPointSize(10)
        title_font.setBold(is_checked)
        painter.setFont(title_font)
        if self._is_light:
            title_color = QColor("#0f172a") if is_checked else QColor("#334155")
        else:
            title_color = QColor("#f8fafc") if is_checked else QColor("#cbd5e1")
        painter.setPen(title_color)
        fm = QFontMetrics(title_font)
        elided = fm.elidedText(title, Qt.TextElideMode.ElideRight, int(max(40, title_rect.width())))
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elided)

        painter.restore()


class _GlassComboItemDelegate(QStyledItemDelegate):
    """Custom item delegate rendering rounded Liquid Glass dropdown rows with active checkmark."""

    def __init__(self, combo: "GlassComboBox", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._combo = combo
        self._is_light = False

    def set_theme(self, is_light: bool) -> None:
        self._is_light = is_light

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        return QSize(option.rect.width(), 36)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(option.rect).adjusted(4.0, 2.0, -4.0, -2.0)
        is_current = index.row() == self._combo.currentIndex()
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)

        if is_current:
            bg = QColor(37, 99, 235, 28) if self._is_light else QColor(56, 189, 248, 34)
            border = QColor(37, 99, 235, 55) if self._is_light else QColor(56, 189, 248, 65)
            painter.setPen(QPen(border, 1.0))
            painter.setBrush(bg)
            painter.drawRoundedRect(rect, 9.0, 9.0)
            text_color = QColor("#1d4ed8") if self._is_light else QColor("#7dd3fc")
        elif is_hovered or is_selected:
            bg = QColor(15, 23, 42, 14) if self._is_light else QColor(255, 255, 255, 18)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(rect, 9.0, 9.0)
            text_color = QColor("#0f172a") if self._is_light else QColor("#f8fafc")
        else:
            text_color = QColor("#334155") if self._is_light else QColor("#cbd5e1")

        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        font = QFont(option.font)
        font.setPointSize(10)
        font.setWeight(QFont.Weight.DemiBold if is_current else QFont.Weight.Medium)
        painter.setFont(font)
        painter.setPen(text_color)

        right_pad = 30.0 if is_current else 12.0
        text_rect = QRectF(rect.left() + 12.0, rect.top(), max(20.0, rect.width() - 12.0 - right_pad), rect.height())
        fm = QFontMetrics(font)
        elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, int(text_rect.width()))
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elided)

        if is_current:
            accent_hex = "#2563eb" if self._is_light else "#38bdf8"
            check_pm = render_icon("check", accent_hex, 13).pixmap(13, 13)
            cx = int(round(rect.right() - 22.0))
            cy = int(round(rect.center().y() - 6.5))
            painter.drawPixmap(cx, cy, check_pm)

        painter.restore()


class GlassComboBox(QComboBox):
    """Modern Liquid Glass dropdown with crisp vector chevron and rounded floating popup."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._is_light = False
        self._popup_open = False

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(36)

        list_view = QListView(self)
        list_view.setFrameShape(QFrame.Shape.NoFrame)
        list_view.setMouseTracking(True)
        list_view.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        list_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._delegate = _GlassComboItemDelegate(self, list_view)
        list_view.setItemDelegate(self._delegate)
        self.setView(list_view)

        self.set_theme(False)

    def set_theme(self, is_light: bool) -> None:
        self._is_light = is_light
        self._delegate.set_theme(is_light)

        if is_light:
            btn_bg = "rgba(255, 255, 255, 0.92)"
            btn_hover_bg = "#ffffff"
            btn_fg = "#0f172a"
            btn_border = "rgba(15, 23, 42, 0.12)"
            btn_hover_border = "rgba(37, 99, 235, 0.55)"
            btn_focus_border = "#2563eb"
            view_bg = "rgba(255, 255, 255, 0.98)"
            view_border = "rgba(15, 23, 42, 0.12)"
            view_fg = "#0f172a"
        else:
            btn_bg = "rgba(0, 0, 0, 0.30)"
            btn_hover_bg = "rgba(255, 255, 255, 0.06)"
            btn_fg = "#f1f5f9"
            btn_border = "rgba(255, 255, 255, 0.10)"
            btn_hover_border = "rgba(56, 189, 248, 0.55)"
            btn_focus_border = "#38bdf8"
            view_bg = "rgba(18, 22, 34, 0.98)"
            view_border = "rgba(255, 255, 255, 0.12)"
            view_fg = "#f1f5f9"

        self.setStyleSheet(
            f"QComboBox {{ background-color: {btn_bg}; color: {btn_fg}; "
            f"border: 1px solid {btn_border}; border-radius: 12px; "
            f"padding: 7px 34px 7px 14px; font-size: 12px; font-weight: 500; min-height: 20px; }}"
            f"QComboBox:hover {{ background-color: {btn_hover_bg}; border: 1px solid {btn_hover_border}; }}"
            f"QComboBox:focus, QComboBox:on {{ border: 1px solid {btn_focus_border}; }}"
            f"QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; "
            f"width: 0px; border: none; background: transparent; }}"
            f"QComboBox::down-arrow {{ image: none; width: 0px; height: 0px; }}"
        )

        view = self.view()
        if view is not None:
            view.setStyleSheet(
                f"QListView {{ background-color: {view_bg}; color: {view_fg}; "
                f"border: 1px solid {view_border}; border-radius: 14px; "
                f"padding: 6px; outline: 0px; }}"
            )
            view.viewport().setStyleSheet("background: transparent;")

        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._popup_open:
            chevron_color = QColor("#2563eb") if self._is_light else QColor("#38bdf8")
        else:
            chevron_color = QColor("#64748b") if self._is_light else QColor("#94a3b8")
        p.setPen(QPen(chevron_color, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))

        cx = float(self.width()) - 18.0
        cy = float(self.height()) / 2.0
        if self._popup_open:
            p.drawLine(QPointF(cx - 4.0, cy + 2.0), QPointF(cx, cy - 2.0))
            p.drawLine(QPointF(cx + 4.0, cy + 2.0), QPointF(cx, cy - 2.0))
        else:
            p.drawLine(QPointF(cx - 4.0, cy - 2.0), QPointF(cx, cy + 2.0))
            p.drawLine(QPointF(cx + 4.0, cy - 2.0), QPointF(cx, cy + 2.0))
        p.end()

    def showPopup(self) -> None:
        self._popup_open = True
        self.update()

        view = self.view()
        container = view.window() if view is not None else None
        if container is not None and container is not self.window():
            container.setWindowFlags(
                Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
            )
            container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            container.setStyleSheet("background: transparent; border: none; padding: 0px; margin: 0px;")
            if container.layout() is not None:
                container.layout().setContentsMargins(0, 0, 0, 0)

        super().showPopup()

        if container is not None and container is not self.window():
            target_w = max(self.width(), 180)
            container.setFixedWidth(target_w)
            view.setFixedWidth(target_w)

            # Calculate clean height fitting all items (up to 8 visible rows)
            row_count = self.count()
            visible_rows = min(max(row_count, 1), 8)
            popup_h = visible_rows * 36 + 14
            container.setFixedHeight(popup_h)
            view.setFixedHeight(popup_h)

            below = self.mapToGlobal(QPoint(0, self.height() + 6))
            screen = self.screen()
            if screen is not None:
                avail = screen.availableGeometry()
                if below.y() + popup_h > avail.bottom() - 8:
                    above = self.mapToGlobal(QPoint(0, -popup_h - 6))
                    if above.y() >= avail.top() + 8:
                        below = above
                if below.x() + target_w > avail.right() - 8:
                    below.setX(max(avail.left() + 8, avail.right() - target_w - 8))
            container.move(below)

    def hidePopup(self) -> None:
        super().hidePopup()
        self._popup_open = False
        self.update()


class GlassModalDialog(QDialog):
    """Frameless modern Liquid Glass modal dialog replacing native OS QMessageBox."""

    def __init__(
        self,
        parent: Optional[QWidget],
        title: str,
        message: str,
        detail: str = "",
        variant: str = "info",
        confirm_text: str = "OK",
        cancel_text: Optional[str] = None,
        is_light: bool = False,
    ):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setFixedWidth(440)

        # Theme & variant palette
        if is_light:
            card_bg = "rgba(255, 255, 255, 0.97)"
            card_border = "rgba(15, 23, 42, 0.12)"
            title_fg = "#0f172a"
            body_fg = "#475569"
            detail_bg = "rgba(15, 23, 42, 0.04)"
            cancel_bg = "rgba(15, 23, 42, 0.06)"
            cancel_hover = "rgba(15, 23, 42, 0.12)"
            cancel_fg = "#334155"
        else:
            card_bg = "rgba(18, 22, 34, 0.96)"
            card_border = "rgba(255, 255, 255, 0.12)"
            title_fg = "#f8fafc"
            body_fg = "#94a3b8"
            detail_bg = "rgba(0, 0, 0, 0.28)"
            cancel_bg = "rgba(255, 255, 255, 0.07)"
            cancel_hover = "rgba(255, 255, 255, 0.13)"
            cancel_fg = "#cbd5e1"

        variant_map = {
            "danger": ("trash", "#f43f5e", "rgba(244, 63, 94, 0.16)"),
            "warning": ("stop", "#f59e0b", "rgba(245, 158, 11, 0.16)"),
            "success": ("check", "#10b981", "rgba(16, 185, 129, 0.16)"),
            "info": ("download", "#38bdf8", "rgba(56, 189, 248, 0.16)"),
        }
        icon_name, accent_hex, badge_bg = variant_map.get(variant, variant_map["info"])

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        self.card = QFrame(self)
        self.card.setStyleSheet(
            f"QFrame {{ background-color: {card_bg}; border: 1px solid {card_border}; border-radius: 18px; }}"
        )
        c_layout = QVBoxLayout(self.card)
        c_layout.setContentsMargins(22, 22, 22, 20)
        c_layout.setSpacing(18)

        # Header: Icon badge + Title + Message
        top = QHBoxLayout()
        top.setSpacing(14)
        top.setAlignment(Qt.AlignmentFlag.AlignTop)

        badge = QLabel()
        badge.setFixedSize(40, 40)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            f"background-color: {badge_bg}; border: none; border-radius: 20px;"
        )
        badge.setPixmap(render_icon(icon_name, accent_hex, 18).pixmap(18, 18))
        top.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

        text_width = 440 - 16 - 44 - 40 - 14
        text_col = QVBoxLayout()
        text_col.setSpacing(6)
        text_col.setContentsMargins(0, 1, 0, 0)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(
            f"color: {title_fg}; font-size: 15px; font-weight: 700; background: transparent; border: none;"
        )
        lbl_title.setWordWrap(True)
        lbl_title.setFixedWidth(text_width)
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        lbl_title.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        lbl_title.setMinimumHeight(lbl_title.heightForWidth(text_width) + 2)
        text_col.addWidget(lbl_title)

        lbl_msg = QLabel(message)
        lbl_msg.setStyleSheet(
            f"color: {body_fg}; font-size: 13px; background: transparent; border: none; padding: 2px 0px;"
        )
        lbl_msg.setWordWrap(True)
        lbl_msg.setFixedWidth(text_width)
        lbl_msg.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        lbl_msg.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        lbl_msg.setMinimumHeight(lbl_msg.heightForWidth(text_width) + 6)
        text_col.addWidget(lbl_msg)
        top.addLayout(text_col, stretch=1)
        c_layout.addLayout(top)

        if detail:
            lbl_detail = QLabel(detail)
            lbl_detail.setWordWrap(True)
            lbl_detail.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            lbl_detail.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            lbl_detail.setStyleSheet(
                f"background-color: {detail_bg}; color: {body_fg}; border: none; "
                f"border-radius: 10px; padding: 10px 12px; font-size: 11px;"
            )
            c_layout.addWidget(lbl_detail)

        # Footer action pills
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch()

        if cancel_text:
            btn_cancel = QPushButton(cancel_text)
            btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_cancel.setStyleSheet(
                f"QPushButton {{ background-color: {cancel_bg}; color: {cancel_fg}; border: none; "
                f"border-radius: 14px; padding: 8px 18px; font-size: 12px; font-weight: 600; }}"
                f"QPushButton:hover {{ background-color: {cancel_hover}; }}"
            )
            btn_cancel.clicked.connect(self.reject)
            btn_row.addWidget(btn_cancel)

        btn_confirm = QPushButton(confirm_text)
        btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        if variant == "danger":
            btn_confirm.setStyleSheet(
                "QPushButton { background-color: #e11d48; color: #ffffff; border: none; "
                "border-radius: 14px; padding: 8px 20px; font-size: 12px; font-weight: 700; }"
                "QPushButton:hover { background-color: #f43f5e; }"
            )
        else:
            btn_confirm.setStyleSheet(
                "QPushButton { background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #0ea5e9); "
                "color: #ffffff; border: none; border-radius: 14px; padding: 8px 20px; font-size: 12px; font-weight: 700; }"
                "QPushButton:hover { background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b82f6, stop:1 #38bdf8); }"
            )
        btn_confirm.clicked.connect(self.accept)
        btn_confirm.setDefault(True)
        btn_row.addWidget(btn_confirm)
        c_layout.addLayout(btn_row)

        outer.addWidget(self.card)

    def showEvent(self, event):
        super().showEvent(event)
        self.adjustSize()
        if self.parentWidget() is not None:
            pg = self.parentWidget().frameGeometry()
            self.move(
                pg.center().x() - self.width() // 2,
                pg.center().y() - self.height() // 2,
            )
        fade_in_widget(self.card, duration=170)

    @classmethod
    def confirm(
        cls,
        parent: Optional[QWidget],
        title: str,
        message: str,
        confirm_text: str = "Delete",
        cancel_text: str = "Cancel",
        variant: str = "danger",
        is_light: bool = False,
    ) -> bool:
        dimmer = None
        if parent is not None and parent.isVisible():
            dimmer = QWidget(parent)
            dimmer.setGeometry(parent.rect())
            dimmer.setStyleSheet("background-color: rgba(4, 6, 12, 0.52);")
            dimmer.show()
            dimmer.raise_()
        try:
            dlg = cls(
                parent=parent,
                title=title,
                message=message,
                variant=variant,
                confirm_text=confirm_text,
                cancel_text=cancel_text,
                is_light=is_light,
            )
            return dlg.exec() == QDialog.DialogCode.Accepted
        finally:
            if dimmer is not None:
                dimmer.hide()
                dimmer.deleteLater()

    @classmethod
    def alert(
        cls,
        parent: Optional[QWidget],
        title: str,
        message: str,
        detail: str = "",
        variant: str = "info",
        confirm_text: str = "OK",
        is_light: bool = False,
    ) -> None:
        dimmer = None
        if parent is not None and parent.isVisible():
            dimmer = QWidget(parent)
            dimmer.setGeometry(parent.rect())
            dimmer.setStyleSheet("background-color: rgba(4, 6, 12, 0.52);")
            dimmer.show()
            dimmer.raise_()
        try:
            dlg = cls(
                parent=parent,
                title=title,
                message=message,
                detail=detail,
                variant=variant,
                confirm_text=confirm_text,
                cancel_text=None,
                is_light=is_light,
            )
            dlg.exec()
        finally:
            if dimmer is not None:
                dimmer.hide()
                dimmer.deleteLater()

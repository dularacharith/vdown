"""Crisp antialiased vector icon generator using QPainter (no emoji dependencies)."""

import math
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF


def render_icon(name: str, color: str = "#e5e7eb", size: int = 16) -> QIcon:
    """Render a minimalist 1.75px-stroke vector icon as a QIcon."""
    scale = 2  # Render at 2x for sharp HiDPI output
    px = size * scale
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent)

    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.scale(scale, scale)

    c = QColor(color)
    pen = QPen(c, 1.65, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    s = float(size)
    m = s / 16.0  # Normalize drawing coordinates to a 16x16 grid

    if name == "download":
        p.drawLine(QPointF(8 * m, 2.5 * m), QPointF(8 * m, 10.5 * m))
        p.drawLine(QPointF(4.8 * m, 7.5 * m), QPointF(8 * m, 10.7 * m))
        p.drawLine(QPointF(11.2 * m, 7.5 * m), QPointF(8 * m, 10.7 * m))
        path = QPainterPath()
        path.moveTo(2.5 * m, 11 * m)
        path.lineTo(2.5 * m, 12.8 * m)
        path.quadTo(2.5 * m, 13.8 * m, 3.5 * m, 13.8 * m)
        path.lineTo(12.5 * m, 13.8 * m)
        path.quadTo(13.5 * m, 13.8 * m, 13.5 * m, 12.8 * m)
        path.lineTo(13.5 * m, 11 * m)
        p.drawPath(path)

    elif name == "library":
        p.drawRoundedRect(QRectF(2.2 * m, 2.5 * m, 4.8 * m, 4.8 * m), 1.2 * m, 1.2 * m)
        p.drawRoundedRect(QRectF(9.0 * m, 2.5 * m, 4.8 * m, 4.8 * m), 1.2 * m, 1.2 * m)
        p.drawRoundedRect(QRectF(2.2 * m, 9.2 * m, 4.8 * m, 4.8 * m), 1.2 * m, 1.2 * m)
        p.drawRoundedRect(QRectF(9.0 * m, 9.2 * m, 4.8 * m, 4.8 * m), 1.2 * m, 1.2 * m)

    elif name == "settings":
        # Three minimalist horizontal sliders
        p.drawLine(QPointF(2.5 * m, 4.2 * m), QPointF(13.5 * m, 4.2 * m))
        p.drawLine(QPointF(2.5 * m, 8.0 * m), QPointF(13.5 * m, 8.0 * m))
        p.drawLine(QPointF(2.5 * m, 11.8 * m), QPointF(13.5 * m, 11.8 * m))
        p.setBrush(c)
        p.drawEllipse(QPointF(5.5 * m, 4.2 * m), 1.5 * m, 1.5 * m)
        p.drawEllipse(QPointF(10.5 * m, 8.0 * m), 1.5 * m, 1.5 * m)
        p.drawEllipse(QPointF(6.8 * m, 11.8 * m), 1.5 * m, 1.5 * m)

    elif name == "paste":
        p.drawRoundedRect(QRectF(3.2 * m, 3.5 * m, 9.6 * m, 10.5 * m), 1.8 * m, 1.8 * m)
        p.drawRoundedRect(QRectF(5.6 * m, 2.0 * m, 4.8 * m, 2.4 * m), 0.9 * m, 0.9 * m)

    elif name == "search":
        p.drawEllipse(QPointF(7.0 * m, 7.0 * m), 4.4 * m, 4.4 * m)
        p.drawLine(QPointF(10.3 * m, 10.3 * m), QPointF(13.6 * m, 13.6 * m))

    elif name == "clear":
        p.drawLine(QPointF(4.2 * m, 4.2 * m), QPointF(11.8 * m, 11.8 * m))
        p.drawLine(QPointF(11.8 * m, 4.2 * m), QPointF(4.2 * m, 11.8 * m))

    elif name == "video":
        p.drawRoundedRect(QRectF(1.8 * m, 3.2 * m, 12.4 * m, 9.6 * m), 2.0 * m, 2.0 * m)
        tri = QPolygonF([
            QPointF(6.7 * m, 5.8 * m),
            QPointF(6.7 * m, 10.2 * m),
            QPointF(10.4 * m, 8.0 * m),
        ])
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(tri)

    elif name == "audio":
        # Minimalist waveform bars
        bars = [(3.0, 6.0, 10.0), (5.5, 3.5, 12.5), (8.0, 2.2, 13.8), (10.5, 4.5, 11.5), (13.0, 6.5, 9.5)]
        for x, y1, y2 in bars:
            p.drawLine(QPointF(x * m, y1 * m), QPointF(x * m, y2 * m))

    elif name == "folder":
        path = QPainterPath()
        path.moveTo(2.0 * m, 4.2 * m)
        path.quadTo(2.0 * m, 3.0 * m, 3.2 * m, 3.0 * m)
        path.lineTo(6.2 * m, 3.0 * m)
        path.lineTo(7.6 * m, 4.6 * m)
        path.lineTo(12.8 * m, 4.6 * m)
        path.quadTo(14.0 * m, 4.6 * m, 14.0 * m, 5.8 * m)
        path.lineTo(14.0 * m, 11.8 * m)
        path.quadTo(14.0 * m, 13.0 * m, 12.8 * m, 13.0 * m)
        path.lineTo(3.2 * m, 13.0 * m)
        path.quadTo(2.0 * m, 13.0 * m, 2.0 * m, 11.8 * m)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "external":
        p.drawLine(QPointF(9.0 * m, 2.8 * m), QPointF(13.2 * m, 2.8 * m))
        p.drawLine(QPointF(13.2 * m, 2.8 * m), QPointF(13.2 * m, 7.0 * m))
        p.drawLine(QPointF(13.0 * m, 3.0 * m), QPointF(7.2 * m, 8.8 * m))
        path = QPainterPath()
        path.moveTo(11.8 * m, 9.2 * m)
        path.lineTo(11.8 * m, 12.2 * m)
        path.quadTo(11.8 * m, 13.2 * m, 10.8 * m, 13.2 * m)
        path.lineTo(3.8 * m, 13.2 * m)
        path.quadTo(2.8 * m, 13.2 * m, 2.8 * m, 12.2 * m)
        path.lineTo(2.8 * m, 5.2 * m)
        path.quadTo(2.8 * m, 4.2 * m, 3.8 * m, 4.2 * m)
        path.lineTo(6.8 * m, 4.2 * m)
        p.drawPath(path)

    elif name == "refresh":
        p.drawArc(QRectF(2.8 * m, 2.8 * m, 10.4 * m, 10.4 * m), 40 * 16, 280 * 16)
        p.drawLine(QPointF(12.2 * m, 2.8 * m), QPointF(12.8 * m, 5.6 * m))
        p.drawLine(QPointF(10.0 * m, 5.4 * m), QPointF(12.8 * m, 5.6 * m))

    elif name == "sun":
        p.drawEllipse(QPointF(8.0 * m, 8.0 * m), 2.8 * m, 2.8 * m)
        for angle_deg in range(0, 360, 45):
            rad = math.radians(angle_deg)
            x1 = 8.0 + 4.7 * math.cos(rad)
            y1 = 8.0 + 4.7 * math.sin(rad)
            x2 = 8.0 + 6.0 * math.cos(rad)
            y2 = 8.0 + 6.0 * math.sin(rad)
            p.drawLine(QPointF(x1 * m, y1 * m), QPointF(x2 * m, y2 * m))

    elif name == "moon":
        path = QPainterPath()
        path.moveTo(11.8 * m, 9.8 * m)
        path.arcTo(QRectF(2.8 * m, 2.8 * m, 10.4 * m, 10.4 * m), -25, -240)
        path.quadTo(7.4 * m, 8.6 * m, 11.8 * m, 9.8 * m)
        p.drawPath(path)

    elif name == "play":
        tri = QPolygonF([
            QPointF(4.6 * m, 3.2 * m),
            QPointF(4.6 * m, 12.8 * m),
            QPointF(12.8 * m, 8.0 * m),
        ])
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(tri)

    elif name == "stop":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(3.6 * m, 3.6 * m, 8.8 * m, 8.8 * m), 1.8 * m, 1.8 * m)

    elif name == "check":
        p.drawLine(QPointF(3.2 * m, 8.4 * m), QPointF(6.5 * m, 11.6 * m))
        p.drawLine(QPointF(6.5 * m, 11.6 * m), QPointF(12.8 * m, 4.6 * m))

    elif name == "trash":
        p.drawLine(QPointF(2.6 * m, 4.5 * m), QPointF(13.4 * m, 4.5 * m))
        p.drawLine(QPointF(6.0 * m, 2.6 * m), QPointF(10.0 * m, 2.6 * m))
        p.drawRoundedRect(QRectF(4.0 * m, 4.5 * m, 8.0 * m, 9.0 * m), 1.2 * m, 1.2 * m)
        p.drawLine(QPointF(6.6 * m, 7.2 * m), QPointF(6.6 * m, 11.0 * m))
        p.drawLine(QPointF(9.4 * m, 7.2 * m), QPointF(9.4 * m, 11.0 * m))

    elif name == "link":
        p.drawRoundedRect(QRectF(2.0 * m, 5.8 * m, 6.2 * m, 4.4 * m), 2.2 * m, 2.2 * m)
        p.drawRoundedRect(QRectF(7.8 * m, 5.8 * m, 6.2 * m, 4.4 * m), 2.2 * m, 2.2 * m)

    elif name == "minimize":
        p.drawLine(QPointF(3.5 * m, 8.5 * m), QPointF(12.5 * m, 8.5 * m))

    elif name == "maximize":
        p.drawRoundedRect(QRectF(3.5 * m, 3.5 * m, 9.0 * m, 9.0 * m), 1.5 * m, 1.5 * m)

    elif name == "restore":
        p.drawRoundedRect(QRectF(3.2 * m, 5.2 * m, 7.6 * m, 7.6 * m), 1.2 * m, 1.2 * m)
        path = QPainterPath()
        path.moveTo(5.4 * m, 5.2 * m)
        path.lineTo(5.4 * m, 3.8 * m)
        path.quadTo(5.4 * m, 3.0 * m, 6.2 * m, 3.0 * m)
        path.lineTo(12.2 * m, 3.0 * m)
        path.quadTo(13.0 * m, 3.0 * m, 13.0 * m, 3.8 * m)
        path.lineTo(13.0 * m, 9.8 * m)
        path.quadTo(13.0 * m, 10.6 * m, 12.2 * m, 10.6 * m)
        path.lineTo(10.8 * m, 10.6 * m)
        p.drawPath(path)

    elif name == "arrow_right":
        p.drawLine(QPointF(3.2 * m, 8.0 * m), QPointF(12.6 * m, 8.0 * m))
        p.drawLine(QPointF(8.6 * m, 4.0 * m), QPointF(12.8 * m, 8.0 * m))
        p.drawLine(QPointF(8.6 * m, 12.0 * m), QPointF(12.8 * m, 8.0 * m))

    elif name == "chevron_down":
        p.drawLine(QPointF(4.0 * m, 6.2 * m), QPointF(8.0 * m, 10.2 * m))
        p.drawLine(QPointF(12.0 * m, 6.2 * m), QPointF(8.0 * m, 10.2 * m))

    p.end()
    icon = QIcon()
    icon.addPixmap(pixmap)
    return icon

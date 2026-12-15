"""Liquid Glass & Adaptive Ambient stylesheets (Dark & Light) for VDown Desktop GUI."""

DARK_THEME_QSS = """
/* ==========================================================================
   VDown — Liquid Glass Dark (Cobalt + Apple Glass + Ambient Studio)
   ========================================================================== */

QWidget {
    background-color: transparent;
    color: #f1f5f9;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
    selection-background-color: #38bdf8;
    selection-color: #090b10;
}

QMainWindow {
    background-color: #090b10;
}

QDialog, QMessageBox {
    background-color: #12151e;
    color: #f1f5f9;
}

/* Integrated Frameless Top Bar */
QFrame#TopBar {
    background-color: transparent;
    border: none;
}

QFrame#TopNavCapsule {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
}

QPushButton#NavPill {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 14px;
    padding: 6px 16px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#NavPill:hover {
    color: #f8fafc;
    background-color: rgba(255, 255, 255, 0.06);
}

QPushButton#NavPill:checked {
    background-color: rgba(255, 255, 255, 0.13);
    color: #ffffff;
}

QPushButton#WinCtrlBtn {
    background-color: transparent;
    border: none;
    border-radius: 13px;
    padding: 0px;
}

QPushButton#WinCtrlBtn:hover {
    background-color: rgba(255, 255, 255, 0.09);
}

QPushButton#WinCloseBtn {
    background-color: transparent;
    border: none;
    border-radius: 13px;
    padding: 0px;
}

QPushButton#WinCloseBtn:hover {
    background-color: rgba(239, 68, 68, 0.85);
}

/* Floating Full-Pill Omni-Bar */
QFrame#OmniBar {
    background-color: rgba(20, 24, 34, 0.82);
    border: 1px solid rgba(255, 255, 255, 0.11);
    border-radius: 26px;
}

QFrame#OmniBar:hover {
    background-color: rgba(24, 29, 42, 0.88);
    border: 1px solid rgba(255, 255, 255, 0.18);
}

QLineEdit#OmniInput {
    background-color: transparent;
    color: #f8fafc;
    border: none;
    padding: 8px 6px;
    font-size: 14px;
}

QLineEdit#OmniInput:focus {
    background-color: transparent;
    border: none;
}

QPushButton#OmniSubmitBtn {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2563eb, stop:1 #0ea5e9);
    color: #ffffff;
    border: none;
    border-radius: 18px;
    font-size: 12px;
    font-weight: 700;
    padding: 0px 14px;
}

QPushButton#OmniSubmitBtn:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #3b82f6, stop:1 #38bdf8);
}

QPushButton#OmniSubmitBtn:disabled {
    background-color: rgba(37, 99, 235, 0.35);
    color: rgba(255, 255, 255, 0.5);
}

/* Frosted Liquid Glass Cards */
QFrame#GlassCard {
    background-color: rgba(18, 22, 32, 0.74);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
}

QFrame#GlassSubCard {
    background-color: rgba(255, 255, 255, 0.035);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 14px;
}

QFrame#SuccessBanner {
    background-color: rgba(16, 185, 129, 0.13);
    border: 1px solid rgba(52, 211, 153, 0.28);
    border-radius: 14px;
}

QFrame#Divider {
    background-color: rgba(255, 255, 255, 0.07);
    max-height: 1px;
    min-height: 1px;
}

/* Segmented Capsule Track */
QFrame#SegmentedTrack {
    background-color: rgba(0, 0, 0, 0.30);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 15px;
}

QPushButton#SegmentBtn {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 12px;
    padding: 5px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SegmentBtn:hover {
    color: #f8fafc;
}

QPushButton#SegmentBtn:checked {
    background-color: rgba(255, 255, 255, 0.14);
    color: #ffffff;
}

/* Typography */
QLabel {
    background-color: transparent;
    color: #f1f5f9;
}

QLabel#BrandTitle {
    font-size: 15px;
    font-weight: 800;
    color: #f8fafc;
    letter-spacing: -0.3px;
}

QLabel#HeroHeadline {
    font-size: 30px;
    font-weight: 800;
    color: #f8fafc;
    letter-spacing: -0.8px;
}

QLabel#HeroSub {
    font-size: 14px;
    color: #94a3b8;
}

QLabel#PageTitle {
    font-size: 22px;
    font-weight: 800;
    color: #f8fafc;
    letter-spacing: -0.4px;
}

QLabel#Eyebrow {
    font-size: 10px;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 0.9px;
}

QLabel#SubText {
    color: #94a3b8;
    font-size: 12px;
}

QLabel#MutedText {
    color: #64748b;
    font-size: 11px;
}

QLabel#MetaPill {
    background-color: rgba(255, 255, 255, 0.06);
    color: #cbd5e1;
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 500;
}

QLabel#PlatformBadge {
    background-color: rgba(56, 189, 248, 0.15);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#StatusDotGreen {
    background-color: #34d399;
    border-radius: 4px;
    min-width: 8px;
    max-width: 8px;
    min-height: 8px;
    max-height: 8px;
}

QLabel#StatusDotAmber {
    background-color: #fbbf24;
    border-radius: 4px;
    min-width: 8px;
    max-width: 8px;
    min-height: 8px;
    max-height: 8px;
}

/* Inputs */
QLineEdit {
    background-color: rgba(0, 0, 0, 0.28);
    color: #f8fafc;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 11px;
    padding: 8px 13px;
    font-size: 12px;
}

QLineEdit:focus {
    border: 1px solid rgba(56, 189, 248, 0.65);
    background-color: rgba(0, 0, 0, 0.42);
}

QLineEdit:disabled {
    color: #475569;
    background-color: rgba(0, 0, 0, 0.15);
    border-color: rgba(255, 255, 255, 0.04);
}

/* Buttons & Chips */
QPushButton {
    background-color: rgba(255, 255, 255, 0.06);
    color: #e2e8f0;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 11px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: rgba(255, 255, 255, 0.12);
    border-color: rgba(255, 255, 255, 0.18);
    color: #ffffff;
}

QPushButton:disabled {
    background-color: rgba(255, 255, 255, 0.03);
    color: #475569;
    border-color: rgba(255, 255, 255, 0.04);
}

QPushButton#PrimaryButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #0ea5e9);
    color: #ffffff;
    border: none;
    border-radius: 18px;
    padding: 10px 24px;
    font-size: 13px;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b82f6, stop:1 #38bdf8);
}

QPushButton#PrimaryButton:disabled {
    background-color: rgba(37, 99, 235, 0.28);
    color: rgba(255, 255, 255, 0.45);
}

QPushButton#GhostButton {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 11px;
    padding: 6px 11px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#GhostButton:hover {
    background-color: rgba(255, 255, 255, 0.08);
    color: #ffffff;
}

QPushButton#PillChip {
    background-color: rgba(255, 255, 255, 0.05);
    color: #94a3b8;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#PillChip:hover {
    background-color: rgba(255, 255, 255, 0.10);
    color: #f8fafc;
}

QPushButton#PillChip:checked {
    background-color: rgba(56, 189, 248, 0.20);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.55);
}

QPushButton#CompactButton {
    background-color: rgba(255, 255, 255, 0.06);
    color: #cbd5e1;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#CompactButton:hover {
    background-color: rgba(255, 255, 255, 0.13);
    color: #ffffff;
}

QPushButton#DangerButton {
    background-color: rgba(244, 63, 94, 0.14);
    color: #fda4af;
    border: 1px solid rgba(244, 63, 94, 0.30);
    border-radius: 16px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#DangerButton:hover {
    background-color: rgba(244, 63, 94, 0.26);
    border-color: #f43f5e;
}

/* Combo Box */
QComboBox {
    background-color: rgba(0, 0, 0, 0.30);
    color: #f1f5f9;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 12px;
    padding: 7px 34px 7px 14px;
    font-size: 12px;
    font-weight: 500;
    min-height: 20px;
}

QComboBox:hover, QComboBox:focus, QComboBox:on {
    border: 1px solid rgba(56, 189, 248, 0.65);
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 0px;
    border: none;
    background: transparent;
}

QComboBox QAbstractItemView {
    background-color: rgba(18, 22, 34, 0.98);
    color: #f1f5f9;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px;
    selection-background-color: rgba(56, 189, 248, 0.16);
    selection-color: #7dd3fc;
    padding: 6px;
    outline: 0px;
}

QComboBox QAbstractItemView::item {
    min-height: 32px;
    padding: 4px 12px;
    border-radius: 9px;
}

/* Checkboxes */
QCheckBox {
    background-color: transparent;
    color: #cbd5e1;
    spacing: 7px;
    font-size: 12px;
    font-weight: 500;
}

QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border-radius: 5px;
    border: 1.5px solid rgba(255, 255, 255, 0.25);
    background-color: rgba(0, 0, 0, 0.25);
}

QCheckBox::indicator:checked {
    border: 1.5px solid #38bdf8;
    background-color: #0ea5e9;
}

/* Luminous Slim Progress Bar */
QProgressBar {
    background-color: rgba(255, 255, 255, 0.07);
    border: none;
    border-radius: 3px;
    height: 6px;
    max-height: 6px;
    color: transparent;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:0.6 #0ea5e9, stop:1 #34d399);
    border-radius: 3px;
}

/* Scrollbars */
QScrollBar:vertical {
    background-color: transparent;
    width: 6px;
    margin: 2px 0px;
}

QScrollBar::handle:vertical {
    background-color: rgba(255, 255, 255, 0.16);
    min-height: 28px;
    border-radius: 3px;
}

QScrollBar::handle:vertical:hover {
    background-color: rgba(255, 255, 255, 0.30);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Playlist List & Library Table */
QListWidget#PlaylistPreviewList {
    background-color: rgba(0, 0, 0, 0.22);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 14px;
    padding: 6px;
    outline: none;
}

QListWidget#PlaylistPreviewList::item {
    padding: 8px 12px;
    border-radius: 9px;
    color: #e2e8f0;
    font-size: 12px;
}

QListWidget#PlaylistPreviewList::item:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: #ffffff;
}

QListWidget#PlaylistPreviewList::item:selected {
    background-color: rgba(56, 189, 248, 0.18);
    color: #ffffff;
}

QListWidget#PlaylistPreviewList::indicator {
    width: 15px;
    height: 15px;
    border-radius: 4px;
    border: 1.5px solid rgba(255, 255, 255, 0.28);
    background-color: rgba(0, 0, 0, 0.25);
}

QListWidget#PlaylistPreviewList::indicator:checked {
    border: 1.5px solid #38bdf8;
    background-color: #0ea5e9;
}

QListWidget#PlaylistPreviewList:disabled {
    color: #475569;
    background-color: rgba(0, 0, 0, 0.10);
}

QTableWidget {
    background-color: rgba(18, 22, 32, 0.72);
    alternate-background-color: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    color: #e2e8f0;
    outline: none;
}

QHeaderView::section {
    background-color: transparent;
    color: #64748b;
    padding: 12px 14px;
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.8px;
}

QTableWidget::item:selected {
    background-color: rgba(56, 189, 248, 0.15);
    color: #ffffff;
}
"""

SLATE_LIGHT_QSS = """
/* ==========================================================================
   VDown — Liquid Glass Light (Apple Sequoia Daylight Glass)
   ========================================================================== */

QWidget {
    background-color: transparent;
    color: #0f172a;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}

QMainWindow {
    background-color: #f4f6fb;
}

QDialog, QMessageBox {
    background-color: #ffffff;
    color: #0f172a;
}

QFrame#TopBar {
    background-color: transparent;
    border: none;
}

QFrame#TopNavCapsule {
    background-color: rgba(15, 23, 42, 0.05);
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: 18px;
}

QPushButton#NavPill {
    background-color: transparent;
    color: #64748b;
    border: none;
    border-radius: 14px;
    padding: 6px 16px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#NavPill:hover {
    color: #0f172a;
    background-color: rgba(15, 23, 42, 0.05);
}

QPushButton#NavPill:checked {
    background-color: #ffffff;
    color: #0f172a;
}

QPushButton#WinCtrlBtn {
    background-color: transparent;
    border: none;
    border-radius: 13px;
    padding: 0px;
}

QPushButton#WinCtrlBtn:hover {
    background-color: rgba(15, 23, 42, 0.08);
}

QPushButton#WinCloseBtn {
    background-color: transparent;
    border: none;
    border-radius: 13px;
    padding: 0px;
}

QPushButton#WinCloseBtn:hover {
    background-color: #ef4444;
}

QFrame#OmniBar {
    background-color: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(15, 23, 42, 0.10);
    border-radius: 26px;
}

QFrame#OmniBar:hover {
    background-color: rgba(255, 255, 255, 0.96);
    border: 1px solid rgba(37, 99, 235, 0.35);
}

QLineEdit#OmniInput {
    background-color: transparent;
    color: #0f172a;
    border: none;
    padding: 8px 6px;
    font-size: 14px;
}

QLineEdit#OmniInput:focus {
    background-color: transparent;
    border: none;
}

QPushButton#OmniSubmitBtn {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2563eb, stop:1 #0ea5e9);
    color: #ffffff;
    border: none;
    border-radius: 18px;
    font-size: 12px;
    font-weight: 700;
    padding: 0px 14px;
}

QPushButton#OmniSubmitBtn:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1d4ed8, stop:1 #0284c7);
}

QFrame#GlassCard {
    background-color: rgba(255, 255, 255, 0.80);
    border: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 20px;
}

QFrame#GlassSubCard {
    background-color: rgba(15, 23, 42, 0.03);
    border: 1px solid rgba(15, 23, 42, 0.06);
    border-radius: 14px;
}

QFrame#SuccessBanner {
    background-color: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 14px;
}

QFrame#Divider {
    background-color: rgba(15, 23, 42, 0.08);
    max-height: 1px;
    min-height: 1px;
}

QFrame#SegmentedTrack {
    background-color: rgba(15, 23, 42, 0.06);
    border: none;
    border-radius: 15px;
}

QPushButton#SegmentBtn {
    background-color: transparent;
    color: #64748b;
    border: none;
    border-radius: 12px;
    padding: 5px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SegmentBtn:hover {
    color: #0f172a;
}

QPushButton#SegmentBtn:checked {
    background-color: #ffffff;
    color: #0f172a;
}

QLabel {
    background-color: transparent;
    color: #0f172a;
}

QLabel#BrandTitle {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: -0.3px;
}

QLabel#HeroHeadline {
    font-size: 30px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: -0.8px;
}

QLabel#HeroSub {
    font-size: 14px;
    color: #64748b;
}

QLabel#PageTitle {
    font-size: 22px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: -0.4px;
}

QLabel#Eyebrow {
    font-size: 10px;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 0.9px;
}

QLabel#SubText {
    color: #64748b;
    font-size: 12px;
}

QLabel#MutedText {
    color: #94a3b8;
    font-size: 11px;
}

QLabel#MetaPill {
    background-color: rgba(15, 23, 42, 0.05);
    color: #334155;
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 500;
}

QLabel#PlatformBadge {
    background-color: rgba(37, 99, 235, 0.10);
    color: #2563eb;
    border: 1px solid rgba(37, 99, 235, 0.22);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#StatusDotGreen {
    background-color: #10b981;
    border-radius: 4px;
    min-width: 8px;
    max-width: 8px;
    min-height: 8px;
    max-height: 8px;
}

QLabel#StatusDotAmber {
    background-color: #f59e0b;
    border-radius: 4px;
    min-width: 8px;
    max-width: 8px;
    min-height: 8px;
    max-height: 8px;
}

QLineEdit {
    background-color: rgba(255, 255, 255, 0.85);
    color: #0f172a;
    border: 1px solid rgba(15, 23, 42, 0.12);
    border-radius: 11px;
    padding: 8px 13px;
    font-size: 12px;
}

QLineEdit:focus {
    border: 1px solid #2563eb;
    background-color: #ffffff;
}

QLineEdit:disabled {
    color: #94a3b8;
    background-color: rgba(15, 23, 42, 0.04);
}

QPushButton {
    background-color: rgba(255, 255, 255, 0.80);
    color: #1e293b;
    border: 1px solid rgba(15, 23, 42, 0.10);
    border-radius: 11px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #ffffff;
    border-color: rgba(37, 99, 235, 0.35);
}

QPushButton#PrimaryButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #0ea5e9);
    color: #ffffff;
    border: none;
    border-radius: 18px;
    padding: 10px 24px;
    font-size: 13px;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1d4ed8, stop:1 #0284c7);
}

QPushButton#PrimaryButton:disabled {
    background-color: #cbd5e1;
    color: #ffffff;
}

QPushButton#GhostButton {
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 11px;
    padding: 6px 11px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#GhostButton:hover {
    background-color: rgba(15, 23, 42, 0.06);
    color: #0f172a;
}

QPushButton#PillChip {
    background-color: rgba(15, 23, 42, 0.04);
    color: #475569;
    border: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 14px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#PillChip:hover {
    background-color: rgba(15, 23, 42, 0.08);
    color: #0f172a;
}

QPushButton#PillChip:checked {
    background-color: rgba(37, 99, 235, 0.12);
    color: #1d4ed8;
    border: 1px solid rgba(37, 99, 235, 0.45);
}

QPushButton#CompactButton {
    background-color: rgba(15, 23, 42, 0.05);
    color: #334155;
    border: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 10px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#CompactButton:hover {
    background-color: rgba(15, 23, 42, 0.10);
    color: #0f172a;
}

QPushButton#DangerButton {
    background-color: rgba(239, 68, 68, 0.10);
    color: #dc2626;
    border: 1px solid rgba(239, 68, 68, 0.28);
    border-radius: 16px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#DangerButton:hover {
    background-color: rgba(239, 68, 68, 0.18);
}

QComboBox {
    background-color: rgba(255, 255, 255, 0.92);
    color: #0f172a;
    border: 1px solid rgba(15, 23, 42, 0.12);
    border-radius: 12px;
    padding: 7px 34px 7px 14px;
    font-size: 12px;
    font-weight: 500;
    min-height: 20px;
}

QComboBox:hover, QComboBox:focus, QComboBox:on {
    border: 1px solid #2563eb;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 0px;
    border: none;
    background: transparent;
}

QComboBox QAbstractItemView {
    background-color: rgba(255, 255, 255, 0.98);
    color: #0f172a;
    border: 1px solid rgba(15, 23, 42, 0.12);
    border-radius: 14px;
    selection-background-color: rgba(37, 99, 235, 0.12);
    selection-color: #1d4ed8;
    padding: 6px;
    outline: 0px;
}

QComboBox QAbstractItemView::item {
    min-height: 32px;
    padding: 4px 12px;
    border-radius: 9px;
}

QCheckBox {
    background-color: transparent;
    color: #334155;
    spacing: 7px;
    font-size: 12px;
    font-weight: 500;
}

QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border-radius: 5px;
    border: 1.5px solid #94a3b8;
    background-color: #ffffff;
}

QCheckBox::indicator:checked {
    border: 1.5px solid #2563eb;
    background-color: #2563eb;
}

QProgressBar {
    background-color: rgba(15, 23, 42, 0.08);
    border: none;
    border-radius: 3px;
    height: 6px;
    max-height: 6px;
    color: transparent;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:0.6 #0ea5e9, stop:1 #10b981);
    border-radius: 3px;
}

QScrollBar:vertical {
    background-color: transparent;
    width: 6px;
    margin: 2px 0px;
}

QScrollBar::handle:vertical {
    background-color: rgba(15, 23, 42, 0.18);
    min-height: 28px;
    border-radius: 3px;
}

QScrollBar::handle:vertical:hover {
    background-color: rgba(15, 23, 42, 0.34);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QListWidget#PlaylistPreviewList {
    background-color: rgba(15, 23, 42, 0.03);
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: 14px;
    padding: 6px;
    outline: none;
}

QListWidget#PlaylistPreviewList::item {
    padding: 8px 12px;
    border-radius: 9px;
    color: #1e293b;
    font-size: 12px;
}

QListWidget#PlaylistPreviewList::item:hover {
    background-color: rgba(15, 23, 42, 0.06);
}

QListWidget#PlaylistPreviewList::item:selected {
    background-color: rgba(37, 99, 235, 0.12);
    color: #1d4ed8;
}

QListWidget#PlaylistPreviewList::indicator {
    width: 15px;
    height: 15px;
    border-radius: 4px;
    border: 1.5px solid #94a3b8;
    background-color: #ffffff;
}

QListWidget#PlaylistPreviewList::indicator:checked {
    border: 1.5px solid #2563eb;
    background-color: #2563eb;
}

QTableWidget {
    background-color: rgba(255, 255, 255, 0.80);
    alternate-background-color: rgba(15, 23, 42, 0.02);
    border: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 18px;
    color: #0f172a;
    outline: none;
}

QHeaderView::section {
    background-color: transparent;
    color: #64748b;
    padding: 12px 14px;
    border: none;
    border-bottom: 1px solid rgba(15, 23, 42, 0.08);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.8px;
}

QTableWidget::item:selected {
    background-color: rgba(37, 99, 235, 0.12);
    color: #1d4ed8;
}
"""

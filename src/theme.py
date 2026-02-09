"""Hacker-style dark theme for the YTDownload application."""

# Color palette
COLORS = {
    "bg_darkest": "#0a0a0a",
    "bg_dark": "#0d1117",
    "bg_medium": "#161b22",
    "bg_light": "#1c2333",
    "bg_lighter": "#232d3f",
    "bg_input": "#111820",
    "border": "#1a3a2a",
    "border_bright": "#00ff41",
    "border_dim": "#1a3a2a",
    "text_primary": "#00ff41",
    "text_secondary": "#00cc33",
    "text_dim": "#4a8c5c",
    "text_muted": "#3d5c4a",
    "text_white": "#c0d0c0",
    "text_bright": "#33ff66",
    "accent": "#00ff41",
    "accent_dim": "#009926",
    "accent_glow": "#00ff4180",
    "red": "#ff3333",
    "red_dim": "#661a1a",
    "orange": "#ff8800",
    "orange_dim": "#664400",
    "blue": "#00aaff",
    "blue_dim": "#003366",
    "purple": "#aa44ff",
    "purple_dim": "#441a66",
    "cyan": "#00ffcc",
    "progress_bg": "#0a1a10",
    "progress_fill": "#00ff41",
    "progress_fill_alt": "#00cc33",
    "scrollbar_bg": "#0d1117",
    "scrollbar_handle": "#1a3a2a",
    "scrollbar_hover": "#00ff41",
}


def get_stylesheet() -> str:
    """Return the full application stylesheet."""
    c = COLORS
    return f"""
    /* ===== GLOBAL ===== */
    QMainWindow, QWidget {{
        background-color: {c['bg_darkest']};
        color: {c['text_primary']};
        font-family: 'Consolas', 'Fira Code', 'Source Code Pro', 'Courier New', monospace;
        font-size: 13px;
    }}

    /* ===== LABELS ===== */
    QLabel {{
        color: {c['text_primary']};
        background: transparent;
        padding: 0px;
    }}
    QLabel[class="title"] {{
        font-size: 22px;
        font-weight: bold;
        color: {c['text_bright']};
    }}
    QLabel[class="subtitle"] {{
        font-size: 11px;
        color: {c['text_dim']};
    }}
    QLabel[class="section-header"] {{
        font-size: 14px;
        font-weight: bold;
        color: {c['accent']};
        padding: 4px 0px;
    }}
    QLabel[class="info-value"] {{
        color: {c['text_white']};
    }}
    QLabel[class="info-label"] {{
        color: {c['text_dim']};
        font-size: 11px;
    }}
    QLabel[class="error"] {{
        color: {c['red']};
    }}
    QLabel[class="status-done"] {{
        color: {c['accent']};
    }}

    /* ===== LINE EDIT ===== */
    QLineEdit {{
        background-color: {c['bg_input']};
        color: {c['text_primary']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        padding: 10px 14px;
        font-size: 14px;
        font-family: 'Consolas', 'Fira Code', monospace;
        selection-background-color: {c['accent_dim']};
    }}
    QLineEdit:focus {{
        border-color: {c['accent']};
        background-color: {c['bg_dark']};
    }}
    QLineEdit::placeholder {{
        color: {c['text_muted']};
    }}

    /* ===== PUSH BUTTONS ===== */
    QPushButton {{
        background-color: {c['bg_medium']};
        color: {c['text_primary']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        padding: 8px 18px;
        font-weight: bold;
        font-family: 'Consolas', monospace;
        font-size: 13px;
        min-height: 20px;
    }}
    QPushButton:hover {{
        background-color: {c['bg_lighter']};
        border-color: {c['accent']};
        color: {c['text_bright']};
    }}
    QPushButton:pressed {{
        background-color: {c['accent_dim']};
    }}
    QPushButton:disabled {{
        background-color: {c['bg_dark']};
        color: {c['text_muted']};
        border-color: {c['bg_medium']};
    }}
    QPushButton[class="primary"] {{
        background-color: {c['accent_dim']};
        border-color: {c['accent']};
        color: {c['text_bright']};
    }}
    QPushButton[class="primary"]:hover {{
        background-color: {c['accent']};
        color: {c['bg_darkest']};
    }}
    QPushButton[class="danger"] {{
        background-color: {c['red_dim']};
        border-color: {c['red']};
        color: {c['red']};
    }}
    QPushButton[class="danger"]:hover {{
        background-color: {c['red']};
        color: {c['bg_darkest']};
    }}
    QPushButton[class="small"] {{
        padding: 4px 10px;
        font-size: 11px;
        min-height: 14px;
    }}

    /* ===== COMBO BOX ===== */
    QComboBox {{
        background-color: {c['bg_input']};
        color: {c['text_primary']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        padding: 8px 12px;
        font-family: 'Consolas', monospace;
        font-size: 13px;
        min-height: 20px;
    }}
    QComboBox:hover {{
        border-color: {c['accent']};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 30px;
    }}
    QComboBox::down-arrow {{
        image: none;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 6px solid {c['accent']};
        margin-right: 8px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {c['bg_dark']};
        color: {c['text_primary']};
        border: 1px solid {c['border_bright']};
        selection-background-color: {c['accent_dim']};
        selection-color: {c['text_bright']};
        outline: none;
    }}

    /* ===== RADIO BUTTONS ===== */
    QRadioButton {{
        color: {c['text_primary']};
        spacing: 8px;
        font-size: 13px;
        background: transparent;
    }}
    QRadioButton::indicator {{
        width: 16px;
        height: 16px;
        border: 2px solid {c['border']};
        border-radius: 9px;
        background-color: {c['bg_dark']};
    }}
    QRadioButton::indicator:checked {{
        background-color: {c['accent']};
        border-color: {c['accent']};
    }}
    QRadioButton::indicator:hover {{
        border-color: {c['accent']};
    }}

    /* ===== CHECK BOX ===== */
    QCheckBox {{
        color: {c['text_primary']};
        spacing: 8px;
        font-size: 13px;
        background: transparent;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border: 2px solid {c['border']};
        border-radius: 3px;
        background-color: {c['bg_dark']};
    }}
    QCheckBox::indicator:checked {{
        background-color: {c['accent']};
        border-color: {c['accent']};
    }}
    QCheckBox::indicator:hover {{
        border-color: {c['accent']};
    }}

    /* ===== PROGRESS BAR ===== */
    QProgressBar {{
        background-color: {c['progress_bg']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        text-align: center;
        color: {c['text_primary']};
        font-size: 12px;
        font-weight: bold;
        min-height: 22px;
        max-height: 22px;
    }}
    QProgressBar::chunk {{
        background-color: {c['progress_fill']};
        border-radius: 3px;
    }}

    /* ===== SCROLL AREA ===== */
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollBar:vertical {{
        background-color: {c['scrollbar_bg']};
        width: 10px;
        margin: 0px;
        border-radius: 5px;
    }}
    QScrollBar::handle:vertical {{
        background-color: {c['scrollbar_handle']};
        min-height: 30px;
        border-radius: 5px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {c['scrollbar_hover']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background-color: {c['scrollbar_bg']};
        height: 10px;
        margin: 0px;
        border-radius: 5px;
    }}
    QScrollBar::handle:horizontal {{
        background-color: {c['scrollbar_handle']};
        min-width: 30px;
        border-radius: 5px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background-color: {c['scrollbar_hover']};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}

    /* ===== TAB WIDGET ===== */
    QTabWidget::pane {{
        border: 1px solid {c['border']};
        border-radius: 4px;
        background-color: {c['bg_dark']};
        top: -1px;
    }}
    QTabBar::tab {{
        background-color: {c['bg_medium']};
        color: {c['text_dim']};
        border: 1px solid {c['border']};
        border-bottom: none;
        padding: 10px 24px;
        font-weight: bold;
        font-family: 'Consolas', monospace;
        margin-right: 2px;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
    }}
    QTabBar::tab:selected {{
        background-color: {c['bg_dark']};
        color: {c['accent']};
        border-color: {c['accent']};
    }}
    QTabBar::tab:hover:!selected {{
        background-color: {c['bg_lighter']};
        color: {c['text_secondary']};
    }}

    /* ===== GROUP BOX ===== */
    QGroupBox {{
        border: 1px solid {c['border']};
        border-radius: 6px;
        margin-top: 12px;
        padding: 16px 12px 12px 12px;
        background-color: {c['bg_dark']};
        font-weight: bold;
        color: {c['accent']};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 14px;
        padding: 0px 8px;
        color: {c['accent']};
        background-color: {c['bg_dark']};
    }}

    /* ===== TEXT EDIT ===== */
    QTextEdit, QPlainTextEdit {{
        background-color: {c['bg_input']};
        color: {c['text_primary']};
        border: 1px solid {c['border']};
        border-radius: 4px;
        padding: 8px;
        font-family: 'Consolas', monospace;
        font-size: 12px;
    }}

    /* ===== FRAME PANELS ===== */
    QFrame[class="panel"] {{
        background-color: {c['bg_dark']};
        border: 1px solid {c['border']};
        border-radius: 6px;
    }}
    QFrame[class="panel-accent"] {{
        background-color: {c['bg_dark']};
        border: 1px solid {c['accent_dim']};
        border-radius: 6px;
    }}
    QFrame[class="separator"] {{
        background-color: {c['border']};
        max-height: 1px;
    }}

    /* ===== MENU BAR ===== */
    QMenuBar {{
        background-color: {c['bg_darkest']};
        color: {c['text_primary']};
        border-bottom: 1px solid {c['border']};
        padding: 2px;
    }}
    QMenuBar::item:selected {{
        background-color: {c['accent_dim']};
    }}
    QMenu {{
        background-color: {c['bg_dark']};
        color: {c['text_primary']};
        border: 1px solid {c['border']};
    }}
    QMenu::item:selected {{
        background-color: {c['accent_dim']};
    }}

    /* ===== TOOLTIPS ===== */
    QToolTip {{
        background-color: {c['bg_medium']};
        color: {c['text_primary']};
        border: 1px solid {c['accent']};
        padding: 6px;
        font-size: 12px;
    }}

    /* ===== FILE DIALOG ===== */
    QFileDialog {{
        background-color: {c['bg_dark']};
    }}

    /* ===== SPLITTER ===== */
    QSplitter::handle {{
        background-color: {c['border']};
    }}
    QSplitter::handle:hover {{
        background-color: {c['accent']};
    }}
    """

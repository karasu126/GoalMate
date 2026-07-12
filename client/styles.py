def get_stylesheet() -> str:
    """
    Returns a unified, premium QSS (Qt Style Sheet) string to style the GoalMate UI.
    This creates a sleek Dark Slate theme with neon accents, soft cards, 
    rounded corners, and consistent typography.
    """
    return """
    /* ================================================================= */
    /* Global Styles                                                     */
    /* ================================================================= */
    QWidget {
        background-color: #121214;
        color: #e3e4e6;
        font-family: 'Segoe UI', 'Roboto', 'Helvetica Neue', sans-serif;
        font-size: 13px;
    }

    /* ================================================================= */
    /* Dialogs & Main Windows                                            */
    /* ================================================================= */
    QMainWindow, QDialog {
        background-color: #121214;
        border: 1px solid #232329;
    }

    /* ================================================================= */
    /* Panels / Cards (Custom frames for content grouping)                */
    /* ================================================================= */
    QFrame#cardFrame {
        background-color: #1a1a1e;
        border: 1px solid #282830;
        border-radius: 12px;
    }
    
    QFrame#historyCard {
        background-color: #16161a;
        border: 1px solid #222228;
        border-radius: 8px;
    }

    /* ================================================================= */
    /* Labels & Headings                                                 */
    /* ================================================================= */
    QLabel {
        background-color: transparent;
    }
    
    QLabel#titleLabel {
        font-size: 18px;
        font-weight: bold;
        color: #ffffff;
    }

    QLabel#subTitleLabel {
        font-size: 12px;
        color: #8a8d93;
    }

    QLabel#streakCount {
        font-size: 36px;
        font-weight: bold;
        color: #ff9f43;
    }

    QLabel#streakUnit {
        font-size: 12px;
        font-weight: bold;
        color: #ff9f43;
    }

    /* ================================================================= */
    /* Input Elements (LineEdit, ComboBox, TimeEdit)                     */
    /* ================================================================= */
    QLineEdit, QTimeEdit, QComboBox {
        background-color: #1e1e24;
        border: 1px solid #32323d;
        border-radius: 6px;
        padding: 8px 12px;
        color: #ffffff;
    }

    QLineEdit:focus, QTimeEdit:focus, QComboBox:focus {
        border: 1px solid #5865F2;
    }

    /* QTimeEdit Spin Buttons styling */
    QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
        background-color: #2b2b36;
        border-left: 1px solid #32323d;
        width: 16px;
    }
    QAbstractSpinBox::up-button {
        border-top-right-radius: 6px;
    }
    QAbstractSpinBox::down-button {
        border-bottom-right-radius: 6px;
    }
    QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {
        background-color: #3e3e4a;
    }

    QComboBox::drop-down {
        border: none;
        width: 20px;
    }

    QComboBox QAbstractItemView {
        background-color: #1e1e24;
        border: 1px solid #32323d;
        selection-background-color: #5865F2;
        selection-color: #ffffff;
        outline: none;
    }

    QComboBox QAbstractItemView::item {
        color: #e3e4e6;
        background-color: #1e1e24;
        padding: 6px 12px;
    }

    QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected {
        background-color: #5865F2;
        color: #ffffff;
    }

    /* Native QComboBox item styling fallback */
    QComboBox::item {
        color: #e3e4e6;
        background-color: #1e1e24;
        padding: 6px 12px;
    }

    QComboBox::item:selected {
        background-color: #5865F2;
        color: #ffffff;
    }

    /* ================================================================= */
    /* Buttons (Primary, Neutral, Success, Warning, Danger)              */
    /* ================================================================= */
    QPushButton {
        background-color: #2b2b36;
        color: #ffffff;
        border: 1px solid #3a3a4a;
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: bold;
        outline: none;
    }

    QPushButton:hover {
        background-color: #383847;
        border: 1px solid #48485c;
    }

    QPushButton:pressed {
        background-color: #21212a;
    }

    /* Accent Buttons */
    QPushButton#primaryButton {
        background-color: #5865F2;
        border: 1px solid #4a56d4;
    }

    QPushButton#primaryButton:hover {
        background-color: #6c78ff;
    }

    QPushButton#learnButton {
        background-color: #10b981;
        border: 1px solid #0d9488;
    }

    QPushButton#learnButton:hover {
        background-color: #34d399;
    }

    QPushButton#breakButton {
        background-color: #f59e0b;
        border: 1px solid #d97706;
    }

    QPushButton#breakButton:hover {
        background-color: #fbbf24;
    }

    QPushButton#skipButton {
        background-color: #ef4444;
        border: 1px solid #dc2626;
    }

    QPushButton#skipButton:hover {
        background-color: #f87171;
    }

    /* ================================================================= */
    /* Scroll Areas and Table View (History Log)                         */
    /* ================================================================= */
    QScrollArea {
        border: none;
        background-color: transparent;
    }

    QScrollBar:vertical {
        border: none;
        background-color: #16161a;
        width: 8px;
        margin: 0px;
    }

    QScrollBar::handle:vertical {
        background-color: #3e3e4a;
        border-radius: 4px;
        min-height: 20px;
    }

    QScrollBar::handle:vertical:hover {
        background-color: #4e4e5d;
    }

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    /* ================================================================= */
    /* Checkboxes                                                        */
    /* ================================================================= */
    QCheckBox {
        color: #e3e4e6;
        spacing: 8px;
    }
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border: 1px solid #5a5a66; /* Light gray border */
        border-radius: 4px;
        background-color: #1e1e24;
    }
    QCheckBox::indicator:hover {
        border: 1px solid #5865F2;
    }
    QCheckBox::indicator:checked {
        background-color: #10b981; /* Glowing emerald check center */
        border: 1px solid #10b981;
    }

    /* ================================================================= */
    /* Context Menus (System Tray Menu)                                  */
    /* ================================================================= */
    QMenu {
        background-color: #1a1a1e;
        border: 1px solid #282830;
        border-radius: 6px;
        padding: 4px 0px;
    }
    QMenu::item {
        padding: 6px 20px 6px 20px;
        color: #e3e4e6;
        background-color: transparent;
    }
    QMenu::item:selected {
        background-color: #5865F2;
        color: #ffffff;
    }
    QMenu::separator {
        height: 1px;
        background-color: #282830;
        margin: 4px 0px;
    }
    """

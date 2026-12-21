from PySide6.QtWidgets import QDialog, QColorDialog
from PySide6.QtGui import QColor, QDoubleValidator
from PySide6.QtCore import QLocale

from ...ui.widgets.themed_dialog import ThemedDialog
from UI_Files.EditObjectWindow import Ui_Object_edit
from ...core.theme_manager import theme_manager

class EditObjectWindow(ThemedDialog):
    # ⭐ Обновленная сигнатура (добавлены initial_zone и is_creation)
    def __init__(self, parent=None, initial_text="", initial_length=120,
                 initial_width=80, initial_color="#96C8FF", initial_zone=0.0, initial_height=0.0, is_creation=False):
        # ОЧЕНЬ ВАЖНО: передаем в базовый класс только parent
        super().__init__(parent)
        self.ui = Ui_Object_edit()
        self.ui.setupUi(self)

        self._initial_text = initial_text
        self._initial_length = initial_length
        self._initial_width = initial_width
        self._initial_color = initial_color
        self._initial_zone = initial_zone # ⭐ Сохраняем начальную зону
        self._initial_height = initial_height

        self.ui.textLineEdit.setText(initial_text)
        self.ui.lengthLineEdit.setText(str(initial_length))
        self.ui.widthLineEdit.setText(str(initial_width))
        self.ui.zoneLineEdit.setText(str(initial_zone)) # ⭐ Заполняем поле
        # ⭐ Программно добавляем поле высоты
        from PySide6.QtWidgets import QLabel, QLineEdit
        self.heightLabel = QLabel("Высота (м):")
        self.heightLineEdit = QLineEdit(str(initial_height))
        _target_layout = None
        for _attr in ("verticalLayout", "verticalLayout_2", "formLayout", "gridLayout"):
            _lay = getattr(self.ui, _attr, None)
            if _lay is not None and _lay.indexOf(self.ui.zoneLineEdit) >= 0:
                _target_layout = _lay
                break
        if _target_layout is not None and hasattr(_target_layout, "insertWidget"):
            _idx = _target_layout.indexOf(self.ui.zoneLineEdit)
            _target_layout.insertWidget(_idx + 1, self.heightLabel)
            _target_layout.insertWidget(_idx + 2, self.heightLineEdit)
        else:
            _fallback = getattr(self.ui, "verticalLayout", None) or getattr(self.ui, "verticalLayout_2", None)
            if _fallback is not None:
                _fallback.addWidget(self.heightLabel)
                _fallback.addWidget(self.heightLineEdit)
        self.ui.colorDisplay.setText(initial_color)
        self.update_color_display(initial_color)

        self.ui.colorChooseButton.clicked.connect(self.open_color_dialog)

        # Настройка валидатора для чисел
        double_validator = QDoubleValidator(0.0, 9999.99, 2)
        double_validator.setNotation(QDoubleValidator.StandardNotation)
        double_validator.setLocale(QLocale(QLocale.English))

        self.ui.lengthLineEdit.setValidator(double_validator)
        self.ui.widthLineEdit.setValidator(double_validator)
        self.ui.zoneLineEdit.setValidator(double_validator) # ⭐ Валидатор для зоны
        self.heightLineEdit.setValidator(double_validator)

        # ⭐ Если мы РЕДАКТИРУЕМ старый объект на сцене, блокируем поле зоны
        if not is_creation:
            self.ui.zoneLineEdit.setReadOnly(True)
            self.heightLineEdit.setReadOnly(True)
            self.heightLineEdit.setToolTip("Высоту можно задать только при создании")
            self.ui.zoneLineEdit.setToolTip("Зону обслуживания можно задать только при создании")

    def open_color_dialog(self):
        current_color = QColor(self.ui.colorDisplay.text().strip() or "#96C8FF")
        dialog = QColorDialog(current_color, self)

        is_dark = theme_manager.is_dark()
        bg = "#1E1E1E" if is_dark else "#F5F5F5"
        fg = "#FFFFFF" if is_dark else "#212121"
        surface = "#2A2A2A" if is_dark else "#FFFFFF"

        dialog.setStyleSheet(f"""
            QDialog {{ background-color: {bg}; color: {fg}; }}
            QLabel {{ color: {fg}; }}
            QPushButton {{
                background-color: {surface}; color: {fg};
                border: 1px solid {'#333333' if is_dark else '#E0E0E0'};
                border-radius: 4px; padding: 6px 12px;
            }}
            QLineEdit, QSpinBox {{ 
                background-color: {surface}; color: {fg}; 
                border: 1px solid {'#333333' if is_dark else '#E0E0E0'}; 
            }}
        """)

        if dialog.exec() == QDialog.Accepted:
            color = dialog.currentColor()
            if color.isValid():
                hex_color = color.name()
                self.ui.colorDisplay.setText(hex_color)
                self.update_color_display(hex_color)

    def update_color_display(self, hex_color):
        color = QColor(hex_color)
        text_color = "black" if color.lightness() > 128 else "white"
        self.ui.colorDisplay.setStyleSheet(f"""
            background-color: {hex_color};
            color: {text_color};
            border: 1px solid {'#333333'};
            border-radius: 4px;
            padding: 6px 8px;
        """)

    def get_data(self):
        data = {}

        text = self.ui.textLineEdit.text().strip()
        if text != self._initial_text:
            data["text"] = text

        try:
            length = float(self.ui.lengthLineEdit.text())
            if length > 0 and abs(length - self._initial_length) > 1e-6:
                data["length"] = length
        except ValueError:
            pass

        try:
            width = float(self.ui.widthLineEdit.text())
            if width > 0 and abs(width - self._initial_width) > 1e-6:
                data["width"] = width
        except ValueError:
            pass

        # ⭐ Добавляем считывание зоны обслуживания (с защитой от запятых)
        try:
            zone_text = self.ui.zoneLineEdit.text().strip().replace(',', '.')
            if zone_text:
                zone = float(zone_text)
                if zone >= 0 and abs(zone - self._initial_zone) > 1e-6:
                    data["zone_margin"] = zone
        except ValueError:
            pass

        # ⭐ Считываем высоту
        try:
            height_text = self.heightLineEdit.text().strip().replace(',', '.')
            if height_text:
                height = float(height_text)
                if height >= 0 and abs(height - self._initial_height) > 1e-6:
                    data["height"] = height
        except ValueError:
            pass
        color_hex = self.ui.colorDisplay.text().strip()
        if color_hex != self._initial_color and QColor(color_hex).isValid():
            data["color"] = color_hex

        return data
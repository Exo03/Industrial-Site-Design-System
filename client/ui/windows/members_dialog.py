"""Диалог управления участниками проекта (только для admin/owner)."""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QComboBox, QMessageBox,
    QLineEdit, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt

from ...api.projects import list_members, add_member, update_member_role, remove_member
from ...core import AsyncWorker
from ..widgets.themed_dialog import ThemedDialog
from client.session_manager import session


ROLE_NAMES = {
    "admin": "Администратор",
    "engineer": "Инженер",
    "viewer": "Наблюдатель",
}


class MembersDialog(ThemedDialog):
    def __init__(self, parent=None, project_data=None):
        super().__init__(parent)
        self.setWindowTitle(f"Участники проекта: {project_data['name']}")
        self.setMinimumSize(600, 400)
        self._project = project_data
        self._members = []
        self._setup_ui()
        self._load_members()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Форма добавления участника
        add_layout = QHBoxLayout()
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Имя пользователя")
        self.role_combo = QComboBox()
        self.role_combo.addItems(["Наблюдатель", "Инженер", "Администратор"])
        self.role_combo.setCurrentIndex(0)
        self.add_btn = QPushButton("Добавить")
        self.add_btn.clicked.connect(self._on_add_member)
        add_layout.addWidget(QLabel("Добавить участника:"))
        add_layout.addWidget(self.username_input, 2)
        add_layout.addWidget(self.role_combo, 1)
        add_layout.addWidget(self.add_btn)
        layout.addLayout(add_layout)

        # Таблица участников
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Пользователь", "Email", "Роль", "Действия"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)

        # Кнопка закрытия
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignRight)

    def _load_members(self):
        if not session.token:
            return
        worker = AsyncWorker.run_async(list_members(self._project['id'], session.token))
        worker.signals.success.connect(self._on_members_loaded)
        worker.signals.error.connect(lambda e: QMessageBox.critical(self, "Ошибка", str(e)))

    def _on_members_loaded(self, members: list):
        self._members = members
        self.table.setRowCount(len(members))
        for row, m in enumerate(members):
            self.table.setItem(row, 0, QTableWidgetItem(m['username']))
            self.table.setItem(row, 1, QTableWidgetItem(m['email']))

            role_combo = QComboBox()
            role_combo.addItems(["Наблюдатель", "Инженер", "Администратор"])
            role_combo.setCurrentText(ROLE_NAMES.get(m['role'], m['role']))
            if m['is_owner']:
                role_combo.setEnabled(False)
                role_combo.setToolTip("Роль владельца нельзя изменить")
            else:
                role_combo.currentTextChanged.connect(
                    lambda text, uid=m['user_id']: self._on_role_changed(uid, text)
                )
            role_combo.setFixedHeight(30)
            self.table.setCellWidget(row, 2, role_combo)

            remove_btn = QPushButton("Удалить")
            if m['is_owner']:
                remove_btn.setEnabled(False)
                remove_btn.setToolTip("Нельзя удалить владельца")
            else:
                remove_btn.clicked.connect(lambda checked, uid=m['user_id']: self._on_remove_member(uid))
            remove_btn.setFixedHeight(30)
            self.table.setCellWidget(row, 3, remove_btn)

    def _on_add_member(self):
        username = self.username_input.text().strip()
        if not username:
            QMessageBox.warning(self, "Ошибка", "Введите имя пользователя")
            return
        role_map = {"Наблюдатель": "viewer", "Инженер": "engineer", "Администратор": "admin"}
        role = role_map[self.role_combo.currentText()]

        worker = AsyncWorker.run_async(add_member(self._project['id'], username, role, session.token))
        worker.signals.success.connect(lambda: (self.username_input.clear(), self._load_members()))
        worker.signals.error.connect(lambda e: QMessageBox.critical(self, "Ошибка", str(e)))

    def _on_role_changed(self, user_id: int, role_text: str):
        role_map = {"Наблюдатель": "viewer", "Инженер": "engineer", "Администратор": "admin"}
        role = role_map[role_text]
        worker = AsyncWorker.run_async(update_member_role(self._project['id'], user_id, role, session.token))
        worker.signals.success.connect(lambda: self.statusBar().showMessage("Роль изменена", 3000) if hasattr(self, 'statusBar') else None)
        worker.signals.error.connect(lambda e: QMessageBox.critical(self, "Ошибка", str(e)))

    def _on_remove_member(self, user_id: int):
        reply = QMessageBox.question(
            self, "Подтверждение", "Удалить этого участника из проекта?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        worker = AsyncWorker.run_async(remove_member(self._project['id'], user_id, session.token))
        worker.signals.success.connect(self._load_members)
        worker.signals.error.connect(lambda e: QMessageBox.critical(self, "Ошибка", str(e)))

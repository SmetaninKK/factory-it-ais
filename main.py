import os
import shutil
import subprocess
import sys
from datetime import datetime

import mysql.connector
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "factory_it_db"

STYLESHEET = """
QMainWindow, QDialog {
    background-color: #f4f6f9;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}
QTabWidget::pane {
    border: 1px solid #d0d7de;
    background: #ffffff;
    border-radius: 4px;
}
QTabBar::tab {
    background: #e9ecef;
    padding: 8px 20px;
    min-width: 150px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    color: #333;
}
QTabBar::tab:selected {
    background: #ffffff;
    font-weight: bold;
    color: #0d6efd;
    border: 1px solid #d0d7de;
    border-bottom: none;
}
QPushButton {
    background-color: #0d6efd;
    color: white;
    border: none;
    padding: 7px 14px;
    border-radius: 4px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #0b5ed7;
}
QPushButton#dangerBtn {
    background-color: #dc3545;
}
QPushButton#dangerBtn:hover {
    background-color: #bb2d3b;
}
QPushButton#successBtn {
    background-color: #198754;
}
QPushButton#successBtn:hover {
    background-color: #157347;
}
QPushButton#secondaryBtn {
    background-color: #6c757d;
}
QPushButton#secondaryBtn:hover {
    background-color: #5c636a;
}
QPushButton:disabled,
QPushButton#dangerBtn:disabled,
QPushButton#successBtn:disabled,
QPushButton#secondaryBtn:disabled {
    background-color: #adb5bd;
    color: #f8f9fa;
}
QTableWidget {
    background-color: #ffffff;
    alternate-background-color: #f8f9fa;
    gridline-color: #dee2e6;
    selection-background-color: #cfe2ff;
    selection-color: #000000;
    border: 1px solid #d0d7de;
}
QHeaderView::section {
    background-color: #e9ecef;
    padding: 6px;
    border: 1px solid #dee2e6;
    font-weight: bold;
}
QLineEdit, QComboBox, QTextEdit, QDateEdit {
    padding: 5px 8px;
    border: 1px solid #ced4da;
    border-radius: 4px;
    background: #ffffff;
}
QGroupBox {
    font-weight: bold;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 12px;
    background: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #0d6efd;
}
"""


def find_mysql_tool(tool_name):
    found = shutil.which(tool_name)
    if found:
        return found

    candidates = [
        rf"C:\Program Files\MySQL\MySQL Server 8.4\bin\{tool_name}.exe",
        rf"C:\Program Files\MySQL\MySQL Server 8.0\bin\{tool_name}.exe",
        rf"C:\Program Files\MySQL\MySQL Server 9.0\bin\{tool_name}.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авторизация — АИС Учета ИТ-оборудования")
        self.setFixedSize(400, 270)
        self.conn = None
        self.user = None
        self.password = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Подключение к серверу MySQL")
        title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        form = QFormLayout()
        self.host_input = QLineEdit(DB_HOST)
        self.user_input = QLineEdit("it_admin")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setPlaceholderText("Введите пароль")

        form.addRow("Сервер:", self.host_input)
        form.addRow("Логин MySQL:", self.user_input)
        form.addRow("Пароль:", self.pass_input)
        layout.addLayout(form)

        hint = QLabel(
            "Роли: it_admin / admin123 | it_tech / tech123 | it_viewer / viewer123\n"
            "(также доступен вход под root)"
        )
        hint.setStyleSheet("color: #6c757d; font-size: 11px;")
        hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint)

        btn_layout = QHBoxLayout()
        self.login_btn = QPushButton("Войти")
        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.setObjectName("secondaryBtn")
        btn_layout.addWidget(self.login_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        self.login_btn.clicked.connect(self.try_login)
        self.cancel_btn.clicked.connect(self.reject)
        self.pass_input.returnPressed.connect(self.try_login)

    def try_login(self):
        host = self.host_input.text().strip()
        user = self.user_input.text().strip()
        password = self.pass_input.text()

        if not user:
            QMessageBox.warning(self, "Ошибка", "Введите логин пользователя MySQL.")
            return

        try:
            conn = mysql.connector.connect(
                host=host,
                port=DB_PORT,
                user=user,
                password=password,
                database=DB_NAME,
            )
            conn.autocommit = True
            self.conn = conn
            self.user = user
            self.password = password
            self.accept()
        except mysql.connector.Error as err:
            QMessageBox.critical(
                self,
                "Ошибка подключения к MySQL",
                f"Не удалось войти на сервер:\n{err.msg}",
            )


class AddEquipmentDialog(QDialog):
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Добавление ИТ-оборудования")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.inv_edit = QLineEdit()
        self.inv_edit.setPlaceholderText("Например: INV-0008")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Например: ПК мастера цеха №2")

        self.cat_combo = QComboBox()
        self.cat_combo.addItems(
            ["ПК", "Сервер", "Принтер", "Сетевое оборудование", "Монитор", "ИБП"]
        )

        self.serial_edit = QLineEdit()
        self.serial_edit.setPlaceholderText("Серийный номер")

        self.dept_combo = QComboBox()
        self.emp_combo = QComboBox()
        self.load_refs()

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")

        form.addRow("Инв. номер:", self.inv_edit)
        form.addRow("Наименование:", self.name_edit)
        form.addRow("Категория:", self.cat_combo)
        form.addRow("Серийный номер:", self.serial_edit)
        form.addRow("Подразделение:", self.dept_combo)
        form.addRow("Ответственный:", self.emp_combo)
        form.addRow("Дата закупки:", self.date_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def load_refs(self):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name FROM departments ORDER BY name")
        for dept_id, name in cur.fetchall():
            self.dept_combo.addItem(name, dept_id)

        cur.execute("SELECT id, full_name FROM employees ORDER BY full_name")
        for emp_id, full_name in cur.fetchall():
            self.emp_combo.addItem(full_name, emp_id)
        cur.close()

    def validate_and_accept(self):
        if (
            not self.inv_edit.text().strip()
            or not self.name_edit.text().strip()
            or not self.serial_edit.text().strip()
        ):
            QMessageBox.warning(self, "Проверка", "Заполните все текстовые поля.")
            return
        self.accept()

    def get_data(self):
        return (
            self.inv_edit.text().strip(),
            self.name_edit.text().strip(),
            self.cat_combo.currentText(),
            self.serial_edit.text().strip(),
            self.dept_combo.currentData(),
            self.emp_combo.currentData(),
            self.date_edit.date().toString("yyyy-MM-dd"),
        )


class AddEmployeeDialog(QDialog):
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Добавление сотрудника")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Например: Смирнов Андрей Олегович")

        self.pos_edit = QLineEdit()
        self.pos_edit.setPlaceholderText("Например: Инженер-программист")

        self.dept_combo = QComboBox()
        cur = self.conn.cursor()
        cur.execute("SELECT id, name FROM departments ORDER BY name")
        for dept_id, name in cur.fetchall():
            self.dept_combo.addItem(name, dept_id)
        cur.close()

        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("Например: вн. 310 или +7...")

        form.addRow("ФИО:", self.name_edit)
        form.addRow("Должность:", self.pos_edit)
        form.addRow("Подразделение:", self.dept_combo)
        form.addRow("Телефон:", self.phone_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate_and_accept(self):
        if not self.name_edit.text().strip() or not self.pos_edit.text().strip():
            QMessageBox.warning(self, "Проверка", "Укажите ФИО и должность сотрудника.")
            return
        self.accept()

    def get_data(self):
        return (
            self.name_edit.text().strip(),
            self.pos_edit.text().strip(),
            self.dept_combo.currentData(),
            self.phone_edit.text().strip() or "—",
        )


class AddDepartmentDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавление подразделения / цеха")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Например: Цех №3 (Упаковочный)")
        self.building_edit = QLineEdit()
        self.building_edit.setPlaceholderText("Например: Корпус В")
        self.room_edit = QLineEdit()
        self.room_edit.setPlaceholderText("Например: 115")

        form.addRow("Название:", self.name_edit)
        form.addRow("Корпус / здание:", self.building_edit)
        form.addRow("Кабинет / участок:", self.room_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate_and_accept(self):
        if (
            not self.name_edit.text().strip()
            or not self.building_edit.text().strip()
            or not self.room_edit.text().strip()
        ):
            QMessageBox.warning(self, "Проверка", "Заполните все поля подразделения.")
            return
        self.accept()

    def get_data(self):
        return (
            self.name_edit.text().strip(),
            self.building_edit.text().strip(),
            self.room_edit.text().strip(),
        )


class CreateTicketDialog(QDialog):
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Новая заявка на обслуживание (sp_create_ticket)")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.eq_combo = QComboBox()
        self.req_combo = QComboBox()
        self.load_refs()

        self.prio_combo = QComboBox()
        self.prio_combo.addItems(["Низкий", "Средний", "Высокий", "Критический"])
        self.prio_combo.setCurrentText("Средний")

        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("Опишите неисправность оборудования...")
        self.desc_edit.setMaximumHeight(100)

        form.addRow("Оборудование:", self.eq_combo)
        form.addRow("Заявитель:", self.req_combo)
        form.addRow("Приоритет:", self.prio_combo)
        form.addRow("Описание проблемы:", self.desc_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def load_refs(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, inv_number, name, status FROM equipment "
            "WHERE status <> 'Списано' ORDER BY inv_number"
        )
        for eq_id, inv, name, status in cur.fetchall():
            self.eq_combo.addItem(f"{inv} — {name} [{status}]", eq_id)

        cur.execute("SELECT id, full_name FROM employees ORDER BY full_name")
        for emp_id, full_name in cur.fetchall():
            self.req_combo.addItem(full_name, emp_id)
        cur.close()

    def validate_and_accept(self):
        if not self.desc_edit.toPlainText().strip():
            QMessageBox.warning(self, "Проверка", "Введите описание неисправности.")
            return
        self.accept()

    def get_data(self):
        return (
            self.eq_combo.currentData(),
            self.req_combo.currentData(),
            self.prio_combo.currentText(),
            self.desc_edit.toPlainText().strip(),
        )


class CloseTicketDialog(QDialog):
    def __init__(self, ticket_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Закрытие заявки №{ticket_id} (sp_close_ticket)")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.tech_edit = QLineEdit("Козлов Алексей Игоревич")
        self.res_edit = QTextEdit()
        self.res_edit.setPlaceholderText("Какие работы выполнены для устранения проблемы...")
        self.res_edit.setMaximumHeight(100)

        form.addRow("Исполнитель (техник):", self.tech_edit)
        form.addRow("Решение / работы:", self.res_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate_and_accept(self):
        if not self.tech_edit.text().strip() or not self.res_edit.toPlainText().strip():
            QMessageBox.warning(self, "Проверка", "Заполните исполнителя и описание решения.")
            return
        self.accept()

    def get_data(self):
        return self.tech_edit.text().strip(), self.res_edit.toPlainText().strip()


class MainWindow(QMainWindow):
    def __init__(self, conn, user, password):
        super().__init__()
        self.conn = conn
        self.user = user
        self.password = password
        self.role_level, self.role_label, self.mode_title, self.badge_color = self.detect_role()

        self.setWindowTitle(
            f"АИС Учета ИТ-оборудования — {self.mode_title} ({self.user})"
        )
        self.resize(1180, 680)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Верхняя информационная панель с бейджем роли
        top_bar = QHBoxLayout()
        role_badge = QLabel(f" {self.mode_title} ")
        role_badge.setStyleSheet(
            f"background-color: {self.badge_color}; color: white; "
            f"font-weight: bold; padding: 5px 10px; border-radius: 4px;"
        )
        info_lbl = QLabel(
            f"  <b>Сервер:</b> {DB_HOST}:{DB_PORT} | <b>БД:</b> {DB_NAME} | "
            f"<b>Логин:</b> {self.user} ({self.role_label})"
        )
        switch_btn = QPushButton("Сменить пользователя")
        switch_btn.setObjectName("secondaryBtn")
        switch_btn.clicked.connect(self.switch_user)

        top_bar.addWidget(role_badge)
        top_bar.addWidget(info_lbl)
        top_bar.addStretch()
        top_bar.addWidget(switch_btn)
        main_layout.addLayout(top_bar)

        # Для наблюдателя добавляем компактную сводку мониторинга сверху
        if self.role_level == "viewer":
            self.viewer_summary_lbl = QLabel("Загрузка сводки...")
            self.viewer_summary_lbl.setStyleSheet(
                "background-color: #e7f1ff; border: 1px solid #b6d4fe; "
                "color: #084298; padding: 10px 14px; border-radius: 6px; font-size: 13px;"
            )
            main_layout.addWidget(self.viewer_summary_lbl)

        # Вкладки собираем строго под конкретную роль
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        if self.role_level == "admin":
            self.init_equipment_tab()
            self.init_tickets_tab()
            self.init_employees_tab()
            self.init_audit_tab()
            self.init_admin_tab()
        elif self.role_level == "tech":
            # Технику сразу открываем заявки — его главный рабочий экран
            self.init_tickets_tab()
            self.init_equipment_tab()
            self.init_employees_tab()
        else:
            # Наблюдателю — только просмотр техники и статусов ремонтов
            self.init_equipment_tab()
            self.init_tickets_tab()

        self.refresh_all()

    def detect_role(self):
        cur = self.conn.cursor()
        cur.execute("SELECT CURRENT_ROLE()")
        row = cur.fetchone()
        cur.close()
        role_str = str(row[0]) if row and row[0] else "NONE"

        if self.user == "root":
            return "admin", "root", "Панель администратора", "#dc3545"
        if "role_admin" in role_str:
            return "admin", "role_admin", "Панель администратора", "#0d6efd"
        if "role_tech" in role_str:
            return "tech", "role_tech", "Рабочее место техника ИТ", "#198754"
        return "viewer", "role_viewer", "Режим мониторинга (только чтение)", "#6c757d"

    # ---------------- ВКЛАДКА: ОБОРУДОВАНИЕ ----------------
    def init_equipment_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        filter_bar = QHBoxLayout()
        self.eq_search = QLineEdit()
        self.eq_search.setPlaceholderText("Поиск по инв. номеру, названию или серийнику...")
        self.eq_search.textChanged.connect(self.load_equipment)

        self.eq_status_filter = QComboBox()
        self.eq_status_filter.addItems(["Все статусы", "В работе", "В ремонте", "На складе", "Списано"])
        self.eq_status_filter.currentTextChanged.connect(self.load_equipment)

        filter_bar.addWidget(self.eq_search, 2)
        filter_bar.addWidget(self.eq_status_filter, 1)

        if self.role_level in ("admin", "tech"):
            btn_add_eq = QPushButton("+ Добавить оборудование")
            btn_add_eq.setObjectName("successBtn")
            btn_add_eq.clicked.connect(self.add_equipment)
            filter_bar.addWidget(btn_add_eq)

            btn_status_eq = QPushButton("Сменить статус")
            btn_status_eq.clicked.connect(self.change_equipment_status)
            filter_bar.addWidget(btn_status_eq)

        if self.role_level == "admin":
            btn_del_eq = QPushButton("Удалить")
            btn_del_eq.setObjectName("dangerBtn")
            btn_del_eq.clicked.connect(self.delete_equipment)
            filter_bar.addWidget(btn_del_eq)

        btn_refresh = QPushButton("Обновить")
        btn_refresh.setObjectName("secondaryBtn")
        btn_refresh.clicked.connect(self.load_equipment)
        filter_bar.addWidget(btn_refresh)
        layout.addLayout(filter_bar)

        self.eq_table = QTableWidget()
        self.eq_table.setColumnCount(9)
        self.eq_table.setHorizontalHeaderLabels(
            [
                "ID",
                "Инв. номер",
                "Наименование",
                "Категория",
                "Серийный №",
                "Статус",
                "Подразделение",
                "Ответственный",
                "Дата закупки",
            ]
        )
        self.setup_table(self.eq_table)
        layout.addWidget(self.eq_table)

        self.tabs.addTab(tab, "ИТ-оборудование")

    def load_equipment(self):
        search = f"%{self.eq_search.text().strip()}%"
        status = self.eq_status_filter.currentText()

        query = """
            SELECT
                e.id, e.inv_number, e.name, e.category, e.serial_number,
                e.status, d.name, COALESCE(emp.full_name, 'Не назначен'), e.purchase_date
            FROM equipment e
            JOIN departments d ON e.department_id = d.id
            LEFT JOIN employees emp ON e.responsible_id = emp.id
            WHERE (e.inv_number LIKE %s OR e.name LIKE %s OR e.serial_number LIKE %s)
        """
        params = [search, search, search]
        if status != "Все статусы":
            query += " AND e.status = %s"
            params.append(status)
        query += " ORDER BY e.id"

        cur = self.conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        cur.close()

        self.eq_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                if c_idx == 5:
                    if val == "В ремонте":
                        item.setBackground(QColor("#fff3cd"))
                        item.setForeground(QColor("#856404"))
                    elif val == "В работе":
                        item.setBackground(QColor("#d1e7dd"))
                        item.setForeground(QColor("#0f5132"))
                    elif val == "Списано":
                        item.setBackground(QColor("#f8d7da"))
                        item.setForeground(QColor("#842029"))
                self.eq_table.setItem(r_idx, c_idx, item)
        self.eq_table.resizeColumnsToContents()

    def add_equipment(self):
        dlg = AddEquipmentDialog(self.conn, self)
        if dlg.exec_() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                cur = self.conn.cursor()
                cur.execute(
                    """INSERT INTO equipment
                       (inv_number, name, category, serial_number, department_id, responsible_id, purchase_date)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    data,
                )
                cur.close()
                self.refresh_all()
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", f"Не удалось добавить запись:\n{err.msg}")

    def change_equipment_status(self):
        row = self.eq_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Выбор", "Выберите строку с оборудованием.")
            return
        eq_id = int(self.eq_table.item(row, 0).text())
        cur_status = self.eq_table.item(row, 5).text()
        statuses = ["В работе", "В ремонте", "На складе", "Списано"]
        idx = statuses.index(cur_status) if cur_status in statuses else 0

        new_status, ok = QInputDialog.getItem(
            self, "Смена статуса", "Выберите новый статус:", statuses, idx, False
        )
        if ok and new_status != cur_status:
            try:
                cur = self.conn.cursor()
                cur.execute("UPDATE equipment SET status = %s WHERE id = %s", (new_status, eq_id))
                cur.close()
                self.refresh_all()
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", err.msg)

    def delete_equipment(self):
        row = self.eq_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Выбор", "Выберите оборудование для удаления.")
            return
        eq_id = int(self.eq_table.item(row, 0).text())
        inv = self.eq_table.item(row, 1).text()
        name = self.eq_table.item(row, 2).text()

        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить оборудование {inv} ({name})?\nСвязанные заявки также будут удалены, а событие запишется в аудит.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                cur = self.conn.cursor()
                cur.execute("DELETE FROM equipment WHERE id = %s", (eq_id,))
                cur.close()
                self.refresh_all()
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", f"Доступ запрещен или ошибка:\n{err.msg}")

    # ---------------- ВКЛАДКА: ЗАЯВКИ ----------------
    def init_tickets_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        bar = QHBoxLayout()
        self.ticket_status_filter = QComboBox()
        self.ticket_status_filter.addItems(["Все заявки", "Открыта", "В работе", "Закрыта"])
        self.ticket_status_filter.currentTextChanged.connect(self.load_tickets)

        bar.addWidget(QLabel("Фильтр по статусу:"))
        bar.addWidget(self.ticket_status_filter)
        bar.addStretch()

        if self.role_level in ("admin", "tech"):
            btn_new_ticket = QPushButton("+ Создать заявку (sp_create_ticket)")
            btn_new_ticket.setObjectName("successBtn")
            btn_new_ticket.clicked.connect(self.create_ticket)
            bar.addWidget(btn_new_ticket)

            btn_close_ticket = QPushButton("Закрыть заявку (sp_close_ticket)")
            btn_close_ticket.clicked.connect(self.close_ticket)
            bar.addWidget(btn_close_ticket)

        btn_refresh = QPushButton("Обновить")
        btn_refresh.setObjectName("secondaryBtn")
        btn_refresh.clicked.connect(self.load_tickets)
        bar.addWidget(btn_refresh)
        layout.addLayout(bar)

        self.tickets_table = QTableWidget()
        self.tickets_table.setColumnCount(11)
        self.tickets_table.setHorizontalHeaderLabels(
            [
                "№",
                "Инв. №",
                "Оборудование",
                "Подразделение",
                "Заявитель",
                "Исполнитель",
                "Приоритет",
                "Статус",
                "Проблема",
                "Создана",
                "Решение",
            ]
        )
        self.setup_table(self.tickets_table)
        layout.addWidget(self.tickets_table)

        self.tabs.addTab(tab, "Заявки на обслуживание")

    def load_tickets(self):
        status = self.ticket_status_filter.currentText()
        query = """
            SELECT
                ticket_id, inv_number, equipment_name, department_name,
                requester_name, technician_name, priority, status,
                issue_description, created_at, COALESCE(resolution, '—')
            FROM v_tickets_detailed
        """
        params = []
        if status != "Все заявки":
            query += " WHERE status = %s"
            params.append(status)
        query += " ORDER BY ticket_id DESC"

        cur = self.conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        cur.close()

        self.tickets_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                if c_idx == 6 and val in ("Высокий", "Критический"):
                    item.setForeground(QColor("#dc3545"))
                    item.setFont(QFont("Segoe UI", 9, QFont.Bold))
                if c_idx == 7:
                    if val == "Открыта":
                        item.setBackground(QColor("#f8d7da"))
                    elif val == "Закрыта":
                        item.setBackground(QColor("#d1e7dd"))
                self.tickets_table.setItem(r_idx, c_idx, item)
        self.tickets_table.resizeColumnsToContents()

    def create_ticket(self):
        dlg = CreateTicketDialog(self.conn, self)
        if dlg.exec_() == QDialog.Accepted:
            eq_id, req_id, prio, desc = dlg.get_data()
            try:
                cur = self.conn.cursor()
                cur.callproc("sp_create_ticket", (eq_id, req_id, prio, desc))
                cur.close()
                self.refresh_all()
                QMessageBox.information(
                    self,
                    "Заявка создана",
                    "Хранимая процедура sp_create_ticket выполнена.\n"
                    "Триггер перевел статус оборудования в «В ремонте» и сделал запись в аудит.",
                )
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", err.msg)

    def close_ticket(self):
        row = self.tickets_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Выбор", "Выберите заявку для закрытия.")
            return
        ticket_id = int(self.tickets_table.item(row, 0).text())
        status = self.tickets_table.item(row, 7).text()
        if status == "Закрыта":
            QMessageBox.information(self, "Инфо", "Эта заявка уже закрыта.")
            return

        dlg = CloseTicketDialog(ticket_id, self)
        if dlg.exec_() == QDialog.Accepted:
            tech, res = dlg.get_data()
            try:
                cur = self.conn.cursor()
                cur.callproc("sp_close_ticket", (ticket_id, tech, res))
                cur.close()
                self.refresh_all()
                QMessageBox.information(
                    self,
                    "Заявка закрыта",
                    "Хранимая процедура sp_close_ticket выполнена.\n"
                    "Триггер вернул оборудованию статус «В работе» и обновил журнал аудита.",
                )
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", err.msg)

    # ---------------- ВКЛАДКА: СОТРУДНИКИ И ЦЕХА ----------------
    def init_employees_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        bar = QHBoxLayout()
        self.emp_search = QLineEdit()
        self.emp_search.setPlaceholderText("Поиск по ФИО, должности или цеху...")
        self.emp_search.textChanged.connect(self.load_employees)
        bar.addWidget(self.emp_search, 2)

        if self.role_level == "admin":
            btn_add_emp = QPushButton("+ Добавить сотрудника")
            btn_add_emp.setObjectName("successBtn")
            btn_add_emp.clicked.connect(self.add_employee)
            bar.addWidget(btn_add_emp)

            btn_add_dept = QPushButton("+ Добавить цех/отдел")
            btn_add_dept.clicked.connect(self.add_department)
            bar.addWidget(btn_add_dept)

            btn_del_emp = QPushButton("Удалить сотрудника")
            btn_del_emp.setObjectName("dangerBtn")
            btn_del_emp.clicked.connect(self.delete_employee)
            bar.addWidget(btn_del_emp)

        btn_refresh = QPushButton("Обновить")
        btn_refresh.setObjectName("secondaryBtn")
        btn_refresh.clicked.connect(self.load_employees)
        bar.addWidget(btn_refresh)
        layout.addLayout(bar)

        self.emp_table = QTableWidget()
        self.emp_table.setColumnCount(6)
        self.emp_table.setHorizontalHeaderLabels(
            ["ID", "ФИО сотрудника", "Должность", "Подразделение / Цех", "Корпус / Каб.", "Телефон"]
        )
        self.setup_table(self.emp_table)
        layout.addWidget(self.emp_table)

        tab_title = "Сотрудники и цеха" if self.role_level == "admin" else "Справочник сотрудников"
        self.tabs.addTab(tab, tab_title)

    def load_employees(self):
        search = f"%{self.emp_search.text().strip()}%"
        query = """
            SELECT
                e.id, e.full_name, e.position, d.name,
                CONCAT(d.building, ', каб. ', d.room), COALESCE(e.phone, '—')
            FROM employees e
            JOIN departments d ON e.department_id = d.id
            WHERE e.full_name LIKE %s OR e.position LIKE %s OR d.name LIKE %s
            ORDER BY e.id
        """
        cur = self.conn.cursor()
        cur.execute(query, (search, search, search))
        rows = cur.fetchall()
        cur.close()

        self.emp_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                self.emp_table.setItem(r_idx, c_idx, QTableWidgetItem(str(val)))
        self.emp_table.resizeColumnsToContents()

    def add_employee(self):
        dlg = AddEmployeeDialog(self.conn, self)
        if dlg.exec_() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                cur = self.conn.cursor()
                cur.execute(
                    "INSERT INTO employees (full_name, position, department_id, phone) VALUES (%s, %s, %s, %s)",
                    data,
                )
                cur.close()
                self.refresh_all()
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", f"Не удалось добавить сотрудника:\n{err.msg}")

    def add_department(self):
        dlg = AddDepartmentDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                cur = self.conn.cursor()
                cur.execute(
                    "INSERT INTO departments (name, building, room) VALUES (%s, %s, %s)",
                    data,
                )
                cur.close()
                QMessageBox.information(
                    self,
                    "Добавлено",
                    f"Подразделение «{data[0]}» добавлено в базу и доступно при выборе.",
                )
                self.refresh_all()
            except mysql.connector.Error as err:
                QMessageBox.critical(self, "Ошибка БД", f"Не удалось добавить цех/отдел:\n{err.msg}")

    def delete_employee(self):
        row = self.emp_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Выбор", "Выберите сотрудника для удаления.")
            return
        emp_id = int(self.emp_table.item(row, 0).text())
        full_name = self.emp_table.item(row, 1).text()

        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить сотрудника «{full_name}»?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                cur = self.conn.cursor()
                cur.execute("DELETE FROM employees WHERE id = %s", (emp_id,))
                cur.close()
                self.refresh_all()
            except mysql.connector.Error as err:
                if err.errno == 1451:
                    QMessageBox.warning(
                        self,
                        "Нельзя удалить",
                        "На этого сотрудника оформлены заявки в базе данных (ограничение внешнего ключа ON DELETE RESTRICT).",
                    )
                else:
                    QMessageBox.critical(self, "Ошибка БД", err.msg)

    # ---------------- ВКЛАДКА: АУДИТ (ТОЛЬКО АДМИН) ----------------
    def init_audit_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("Журнал автоматического аудита действий (заполняется триггерами MySQL):"))
        bar.addStretch()
        btn_refresh = QPushButton("Обновить журнал")
        btn_refresh.setObjectName("secondaryBtn")
        btn_refresh.clicked.connect(self.load_audit)
        bar.addWidget(btn_refresh)
        layout.addLayout(bar)

        self.audit_table = QTableWidget()
        self.audit_table.setColumnCount(7)
        self.audit_table.setHorizontalHeaderLabels(
            ["ID", "Дата и время", "Пользователь MySQL", "Таблица", "Операция", "ID записи", "Подробности"]
        )
        self.setup_table(self.audit_table)
        layout.addWidget(self.audit_table)

        self.tabs.addTab(tab, "Журнал аудита")

    def load_audit(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, event_time, db_user, table_name, action_type, record_id, details "
            "FROM audit_log ORDER BY id DESC LIMIT 200"
        )
        rows = cur.fetchall()
        cur.close()

        self.audit_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                self.audit_table.setItem(r_idx, c_idx, QTableWidgetItem(str(val)))
        self.audit_table.resizeColumnsToContents()

    # ---------------- ВКЛАДКА: АДМИНИСТРИРОВАНИЕ И БЭКАП (ТОЛЬКО АДМИН) ----------------
    def init_admin_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        srv_group = QGroupBox("Сведения о сервере MySQL и статистике БД")
        srv_layout = QVBoxLayout(srv_group)
        self.server_info_lbl = QLabel("Загрузка...")
        self.server_info_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        srv_layout.addWidget(self.server_info_lbl)
        layout.addWidget(srv_group)

        backup_group = QGroupBox("Резервное копирование и восстановление (mysqldump / mysql)")
        backup_layout = QVBoxLayout(backup_group)

        btn_row = QHBoxLayout()
        btn_backup = QPushButton("Создать резервную копию (.sql)")
        btn_backup.setObjectName("successBtn")
        btn_backup.clicked.connect(self.backup_database)

        btn_restore = QPushButton("Восстановить БД из копии (.sql)")
        btn_restore.setObjectName("dangerBtn")
        btn_restore.clicked.connect(self.restore_database)

        btn_row.addWidget(btn_backup)
        btn_row.addWidget(btn_restore)
        btn_row.addStretch()
        backup_layout.addLayout(btn_row)

        self.admin_log = QTextEdit()
        self.admin_log.setReadOnly(True)
        self.admin_log.setPlaceholderText("Здесь будет отображаться лог операций резервного копирования и восстановления...")
        backup_layout.addWidget(self.admin_log)

        layout.addWidget(backup_group)
        self.tabs.addTab(tab, "Администрирование и Бэкап")

    def load_server_stats(self):
        cur = self.conn.cursor()
        cur.execute("SELECT VERSION(), CURRENT_USER(), CURRENT_ROLE()")
        ver, cur_user, cur_role = cur.fetchone()
        cur.execute("SELECT COUNT(*) FROM equipment")
        eq_cnt = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM employees")
        emp_cnt = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM tickets WHERE status <> 'Закрыта'")
        open_tickets = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM audit_log")
        audit_cnt = cur.fetchone()[0]
        cur.close()

        self.server_info_lbl.setText(
            f"<b>Версия сервера MySQL:</b> {ver}<br>"
            f"<b>Текущая сессия:</b> {cur_user} | <b>Активная роль:</b> {cur_role}<br>"
            f"<b>Оборудования на учете:</b> {eq_cnt} | "
            f"<b>Сотрудников в базе:</b> {emp_cnt} | "
            f"<b>Активных заявок:</b> {open_tickets} | "
            f"<b>Записей в аудите:</b> {audit_cnt}"
        )

    def load_viewer_summary(self):
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM equipment")
        total_eq = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM equipment WHERE status = 'В работе'")
        ok_eq = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM equipment WHERE status = 'В ремонте'")
        repair_eq = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM tickets WHERE status <> 'Закрыта'")
        open_tickets = cur.fetchone()[0]
        cur.close()

        self.viewer_summary_lbl.setText(
            f"<b>Сводка по заводу:</b>   Всего техники: <b>{total_eq}</b>   |   "
            f"В работе: <b>{ok_eq}</b>   |   В ремонте: <b>{repair_eq}</b>   |   "
            f"Открытых заявок: <b>{open_tickets}</b>"
        )

    def backup_database(self):
        mysqldump = find_mysql_tool("mysqldump")
        if not mysqldump:
            QMessageBox.warning(
                self,
                "Утилита не найдена",
                "Не найден mysqldump.exe. Укажите путь к нему вручную (обычно C:\\Program Files\\MySQL\\MySQL Server 8.4\\bin\\mysqldump.exe).",
            )
            mysqldump, _ = QFileDialog.getOpenFileName(
                self, "Укажите mysqldump.exe", "C:\\Program Files\\MySQL", "Executable (*.exe)"
            )
            if not mysqldump:
                return

        default_name = f"backup_{DB_NAME}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить резервную копию БД", default_name, "SQL Dump (*.sql)"
        )
        if not save_path:
            return

        env = os.environ.copy()
        env["MYSQL_PWD"] = self.password

        cmd = [
            mysqldump,
            f"--host={DB_HOST}",
            f"--port={DB_PORT}",
            f"--user={self.user}",
            "--default-character-set=utf8mb4",
            "--no-tablespaces",
            "--routines",
            "--triggers",
            "--single-transaction",
            DB_NAME,
        ]

        res = subprocess.run(cmd, capture_output=True, env=env, check=False)
        if res.returncode == 0:
            with open(save_path, "wb") as f:
                f.write(res.stdout)
            size_kb = os.path.getsize(save_path) / 1024
            msg = f"[{datetime.now().strftime('%H:%M:%S')}] Бэкап успешно создан: {save_path} ({size_kb:.1f} КБ)"
            self.admin_log.append(msg)
            QMessageBox.information(self, "Бэкап готов", msg)
        else:
            err_text = res.stderr.decode("utf-8", errors="replace")
            self.admin_log.append(f"[ОШИБКА БЭКАПА] {err_text}")
            QMessageBox.critical(self, "Ошибка mysqldump", err_text)

    def restore_database(self):
        mysql_exe = find_mysql_tool("mysql")
        if not mysql_exe:
            mysql_exe, _ = QFileDialog.getOpenFileName(
                self, "Укажите mysql.exe", "C:\\Program Files\\MySQL", "Executable (*.exe)"
            )
            if not mysql_exe:
                return

        sql_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл резервной копии (.sql)", "", "SQL Dump (*.sql)"
        )
        if not sql_path:
            return

        reply = QMessageBox.question(
            self,
            "Восстановление БД",
            f"Восстановить базу данных {DB_NAME} из файла:\n{sql_path}?\nТекущие данные будут перезаписаны.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        env = os.environ.copy()
        env["MYSQL_PWD"] = self.password

        cmd = [
            mysql_exe,
            f"--host={DB_HOST}",
            f"--port={DB_PORT}",
            f"--user={self.user}",
            "--default-character-set=utf8mb4",
            DB_NAME,
        ]

        with open(sql_path, "rb") as f:
            sql_bytes = f.read()

        res = subprocess.run(cmd, input=sql_bytes, capture_output=True, env=env, check=False)
        if res.returncode == 0:
            msg = f"[{datetime.now().strftime('%H:%M:%S')}] База данных успешно восстановлена из {sql_path}"
            self.admin_log.append(msg)
            self.refresh_all()
            QMessageBox.information(self, "Восстановление завершено", msg)
        else:
            err_text = res.stderr.decode("utf-8", errors="replace")
            self.admin_log.append(f"[ОШИБКА ВОССТАНОВЛЕНИЯ] {err_text}")
            hint = ""
            if "1419" in err_text or "1227" in err_text or "SUPER" in err_text:
                hint = "\n\nПодсказка: дамп содержит триггеры и процедуры с DEFINER=root. Для полного восстановления перелогиньтесь под учетной записью root."
            QMessageBox.critical(self, "Ошибка восстановления", err_text + hint)

    # ---------------- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ----------------
    def setup_table(self, table):
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setStretchLastSection(True)

    def refresh_all(self):
        if hasattr(self, "eq_table"):
            self.load_equipment()
        if hasattr(self, "tickets_table"):
            self.load_tickets()
        if hasattr(self, "emp_table"):
            self.load_employees()
        if hasattr(self, "audit_table"):
            self.load_audit()
        if hasattr(self, "server_info_lbl"):
            self.load_server_stats()
        if hasattr(self, "viewer_summary_lbl"):
            self.load_viewer_summary()

    def switch_user(self):
        dlg = LoginDialog()
        if dlg.exec_() == QDialog.Accepted:
            self.conn.close()
            self.new_win = MainWindow(dlg.conn, dlg.user, dlg.password)
            self.new_win.show()
            self.close()

    def closeEvent(self, event):
        if self.conn and self.conn.is_connected():
            self.conn.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    login = LoginDialog()
    if login.exec_() == QDialog.Accepted:
        win = MainWindow(login.conn, login.user, login.password)
        win.show()
        sys.exit(app.exec_())


if __name__ == "__main__":
    main()
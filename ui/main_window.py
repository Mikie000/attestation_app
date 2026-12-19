"""Главное окно подсистемы аттестации специалистов."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QMainWindow, QTabWidget, QTableWidget, QTableWidgetItem, QWidget,
                             QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox,
                             QHeaderView, QMessageBox, QLineEdit)

from calc import DECISION_NAMES
from ui.sheet_dialog import SheetDialog
from ui.decision_dialog import DecisionDialog

AT_TYPES = {1: 'Плановая', 2: 'Внеочередная', 3: 'Повторная'}
AT_STATUS = {1: 'Запланирована', 2: 'Проводится', 3: 'Завершена'}


def fill(table, headers, rows):
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            item = QTableWidgetItem('' if v is None else str(v))
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, c, item)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    table.horizontalHeader().setStretchLastSection(True)


class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle('Подсистема аттестации специалистов – ИС УП')
        self.resize(1000, 560)
        self._menu()

        central = QWidget()
        lay = QVBoxLayout(central)
        top = QHBoxLayout()
        top.addWidget(QLabel('Аттестация:'))
        self.cb_att = QComboBox()
        self.cb_att.currentIndexChanged.connect(self.load_sheets)
        top.addWidget(self.cb_att, 1)
        top.addWidget(QLabel('Поиск:'))
        self.search = QLineEdit()
        self.search.setPlaceholderText('ФИО или табельный номер')
        self.search.textChanged.connect(self.filter_rows)
        top.addWidget(self.search, 1)
        lay.addLayout(top)

        self.tabs = QTabWidget()
        self.t_att = QTableWidget()
        self.t_sheets = QTableWidget()
        self.t_reg = QTableWidget()
        for t in (self.t_att, self.t_sheets, self.t_reg):
            t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            t.verticalHeader().setVisible(False)
        self.tabs.addTab(self.t_sheets, 'Аттестационные листы')
        self.tabs.addTab(self.t_att, 'График аттестаций')
        self.tabs.addTab(self.t_reg, 'Реестр квалификаций')
        lay.addWidget(self.tabs)

        btns = QHBoxLayout()
        self.b_sheet = QPushButton('Открыть аттестационный лист')
        self.b_dec = QPushButton('Оформить решение комиссии')
        self.b_ref = QPushButton('Обновить')
        self.b_sheet.clicked.connect(self.open_sheet)
        self.b_dec.clicked.connect(self.open_decision)
        self.b_ref.clicked.connect(self.reload)
        for b in (self.b_sheet, self.b_dec):
            btns.addWidget(b)
        btns.addStretch(1)
        btns.addWidget(self.b_ref)
        lay.addLayout(btns)
        self.setCentralWidget(central)
        self.statusBar().showMessage('Подключено к БД PostgreSQL: attestation')
        self.reload()

    def _menu(self):
        m = self.menuBar()
        f = m.addMenu('Файл')
        a = QAction('Выход', self)
        a.triggered.connect(self.close)
        f.addAction(a)
        m.addMenu('Справочники').addActions([QAction(t, self) for t in
                                             ('Подразделения', 'Должности', 'Специалисты', 'Критерии оценки')])
        m.addMenu('Отчеты').addActions([QAction(t, self) for t in
                                        ('Протокол заседания', 'Сводный отчет по аттестации')])
        m.addMenu('Справка')

    def reload(self):
        self.atts = self.db.attestations()
        self.cb_att.blockSignals(True)
        self.cb_att.clear()
        for a in self.atts:
            self.cb_att.addItem(f'№ {a[0]} от {a[1]:%d.%m.%Y} – {AT_TYPES[a[2]].lower()}, {AT_STATUS[a[3]].lower()}', a[0])
        self.cb_att.blockSignals(False)
        fill(self.t_att, ['№', 'Дата', 'Вид', 'Статус', 'Председатель комиссии', 'Аттестуемых'],
             [(a[0], f'{a[1]:%d.%m.%Y}', AT_TYPES[a[2]], AT_STATUS[a[3]], a[4], a[5]) for a in self.atts])
        fill(self.t_reg, ['Рег. номер решения', 'Специалист', 'Должность', 'Решение', 'Дата', 'Квалификация / программа / причина'],
             [(r[0], r[1], r[2], DECISION_NAMES[r[3]], f'{r[4]:%d.%m.%Y}', r[5]) for r in self.db.registry()])
        self.load_sheets()

    def at_id(self):
        return self.cb_att.currentData()

    def load_sheets(self):
        if self.at_id() is None:
            return
        rows = self.db.sheets(self.at_id())
        fill(self.t_sheets, ['Таб. №', 'ФИО', 'Должность', 'Подразделение', 'Допуск', 'Итоговый балл', 'Решение'],
             [(r[0], r[1], r[2], r[3], 'да' if r[4] else 'нет',
               '' if r[5] is None else f'{r[5]:.2f}', DECISION_NAMES.get(r[6], '–')) for r in rows])

    def filter_rows(self, text):
        for r in range(self.t_sheets.rowCount()):
            row = ' '.join(self.t_sheets.item(r, c).text() for c in (0, 1))
            self.t_sheets.setRowHidden(r, text.lower() not in row.lower())

    def selected_sp(self):
        r = self.t_sheets.currentRow()
        if r < 0:
            QMessageBox.information(self, 'Аттестация', 'Выберите специалиста в списке.')
            return None
        return int(self.t_sheets.item(r, 0).text())

    def open_sheet(self):
        sp = self.selected_sp()
        if sp and SheetDialog(self.db, self.at_id(), sp, self).exec():
            self.reload()

    def open_decision(self):
        sp = self.selected_sp()
        if sp and DecisionDialog(self.db, self.at_id(), sp, self).exec():
            self.reload()

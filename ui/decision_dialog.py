"""Форма решения аттестационной комиссии с регистрационным номером."""
from datetime import date

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (QDialog, QFormLayout, QLabel, QComboBox, QLineEdit, QDateEdit,
                             QDialogButtonBox, QVBoxLayout, QGroupBox, QMessageBox)

from calc import DECISION_NAMES
from classifier import make_number


class DecisionDialog(QDialog):
    def __init__(self, db, at_id, sp_id, parent=None):
        super().__init__(parent)
        self.db, self.at_id, self.sp_id = db, at_id, sp_id
        self.info = db.sheet_info(at_id, sp_id)
        total = db.query('SELECT sh_total FROM att_sheet WHERE at_id=%s AND sp_id=%s', (at_id, sp_id))[0][0]
        self.setWindowTitle('Решение аттестационной комиссии')
        self.resize(620, 400)
        lay = QVBoxLayout(self)
        box = QGroupBox(f'{self.info[0]} – {self.info[1]}')
        f = QFormLayout(box)
        f.addRow('Итоговый балл:', QLabel('–' if total is None else f'{total:.2f}'))
        self.cb = QComboBox()
        for k, v in DECISION_NAMES.items():
            self.cb.addItem(v, k)
        if total is not None:
            self.cb.setCurrentIndex(0 if total >= 4 else 1 if total >= 3 else 2)
        self.cb.currentIndexChanged.connect(self.update_fields)
        f.addRow('Тип решения:', self.cb)
        self.date = QDateEdit(QDate.currentDate())
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat('dd.MM.yyyy')
        f.addRow('Дата решения:', self.date)
        self.e_qual = QLineEdit()
        self.e_prog = QLineEdit()
        self.e_reason = QLineEdit()
        self.e_rec = QLineEdit()
        self.until = QDateEdit(QDate.currentDate().addYears(5))
        self.until.setDisplayFormat('dd.MM.yyyy')
        f.addRow('Присвоенная квалификация:', self.e_qual)
        f.addRow('Программа обучения:', self.e_prog)
        f.addRow('Причина несоответствия:', self.e_reason)
        f.addRow('Рекомендация комиссии:', self.e_rec)
        f.addRow('Срок действия / обучения до:', self.until)
        self.num = QLabel()
        self.num.setStyleSheet('font-family: monospace; font-weight: bold;')
        f.addRow('Регистрационный номер:', self.num)
        lay.addWidget(box)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText('Утвердить и внести в реестр')
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText('Отмена')
        bb.accepted.connect(self.save)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.update_fields()

    def number(self):
        year = self.date.date().year()
        return make_number(self.info[4], self.info[3], self.info[5], year,
                           self.cb.currentData(), self.db.next_seq(year))

    def update_fields(self):
        t = self.cb.currentData()
        self.e_qual.setEnabled(t == 1)
        self.e_prog.setEnabled(t == 2)
        self.e_reason.setEnabled(t == 3)
        self.until.setEnabled(t in (1, 2))
        self.num.setText(self.number())

    def save(self):
        t = self.cb.currentData()
        if t == 1 and not self.e_qual.text():
            QMessageBox.warning(self, 'Решение', 'Укажите присвоенную квалификацию.')
            return
        d = self.date.date().toPyDate()
        fields = (self.e_qual.text() or None,
                  self.until.date().toPyDate() if t in (1, 2) else None,
                  self.e_prog.text() or None, self.e_reason.text() or None,
                  self.e_rec.text() or None)
        try:
            self.db.save_decision(self.at_id, self.sp_id, t, d, fields)
        except ValueError as e:
            QMessageBox.warning(self, 'Решение', str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, 'Решение', f'Решение не сохранено:\n{e}')
            return
        self.accept()

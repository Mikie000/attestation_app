"""Форма аттестационного листа: ввод баллов по критериям."""
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLabel, QTableWidget, QTableWidgetItem,
                             QDoubleSpinBox, QDialogButtonBox, QHeaderView, QGroupBox)
from PyQt6.QtCore import Qt

from calc import calc_decision, DECISION_NAMES


class SheetDialog(QDialog):
    def __init__(self, db, at_id, sp_id, parent=None):
        super().__init__(parent)
        self.db, self.at_id, self.sp_id = db, at_id, sp_id
        info = db.sheet_info(at_id, sp_id)
        self.setWindowTitle(f'Аттестационный лист – {info[0]}')
        self.resize(720, 470)
        lay = QVBoxLayout(self)

        box = QGroupBox('Сведения об аттестуемом')
        f = QFormLayout(box)
        f.addRow('ФИО:', QLabel(info[0]))
        f.addRow('Должность / подразделение:', QLabel(f'{info[1]} / {info[2]}'))
        f.addRow('Стаж, лет:', QLabel(str(info[7])))
        f.addRow('Дата аттестации:', QLabel(f'{info[6]:%d.%m.%Y}'))
        lay.addWidget(box)

        self.rows = db.criteria_scores(at_id, sp_id)
        self.t = QTableWidget(len(self.rows), 4)
        self.t.setHorizontalHeaderLabels(['Критерий оценки', 'Вес', 'Балл (1–5)', 'Комментарий'])
        self.t.verticalHeader().setVisible(False)
        self.spins = []
        for r, (cr_id, name, w, score, note) in enumerate(self.rows):
            for c, v in ((0, name), (1, f'{w:.2f}')):
                it = QTableWidgetItem(v)
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.t.setItem(r, c, it)
            sb = QDoubleSpinBox()
            sb.setRange(1, 5)
            sb.setSingleStep(0.5)
            sb.setDecimals(1)
            sb.setValue(float(score) if score is not None else 4.0)
            sb.valueChanged.connect(self.recalc)
            self.spins.append(sb)
            self.t.setCellWidget(r, 2, sb)
            self.t.setItem(r, 3, QTableWidgetItem(note or ''))
        h = self.t.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.t)

        self.lbl = QLabel()
        self.lbl.setStyleSheet('font-weight: bold; padding: 4px;')
        lay.addWidget(self.lbl)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Save).setText('Сохранить оценки')
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText('Отмена')
        bb.accepted.connect(self.save)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.recalc()

    def values(self):
        return [s.value() for s in self.spins], [float(r[2]) for r in self.rows]

    def recalc(self):
        scores, weights = self.values()
        self.total, self.dc_type = calc_decision(scores, weights)
        self.lbl.setText(f'Итоговый балл: {self.total:.2f}    Предлагаемое решение: {DECISION_NAMES[self.dc_type]}')

    def save(self):
        scores, _ = self.values()
        data = [(r[0], s, self.t.item(i, 3).text()) for i, (r, s) in enumerate(zip(self.rows, scores))]
        self.db.save_scores(self.at_id, self.sp_id, data, self.total)
        self.accept()

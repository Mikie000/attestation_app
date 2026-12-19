"""Точка запуска клиента подсистемы аттестации специалистов."""
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from db import Database
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    try:
        db = Database()
    except Exception as e:
        QMessageBox.critical(None, 'Ошибка подключения', f'Нет связи с сервером БД:\n{e}')
        return 1
    w = MainWindow(db)
    w.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())

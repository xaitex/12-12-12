"""Точка входу: меню, діалог із користувачем та оброблення помилок."""

import json
from pathlib import Path

import pandas as pd

from analyzer import DataAnalyzer
from data_manager import ExcelDataManager
from exporter import ReportExporter
from visualizer import DataVisualizer

BASE_DIR = Path(__file__).resolve().parent
DEFAULTS = {"input_file": "data/input.xlsx", "output_dir": "output",
            "group_column": "Категорія", "second_column": "Місто", "top_n": 5}
MENU = """
=== АНАЛІЗАТОР ТАБЛИЦЬ EXCEL ===
1. Завантажити та очистити файл
2. Переглянути дані
3. Відфільтрувати / скинути фільтри
4. Відсортувати
5. Аналіз даних
6. Зберегти графіки та звіти
0. Вихід"""


def load_config():
    """Читає config.json; якщо файл пошкоджено, бере типові значення."""
    try:
        text = (BASE_DIR / "config.json").read_text(encoding="utf-8-sig")
        config = {**DEFAULTS, **json.loads(text)}
        if not isinstance(config["top_n"], int) or config["top_n"] < 1:
            raise ValueError("top_n має бути цілим числом, більшим за 0")
        return config
    except (OSError, ValueError, TypeError) as exc:
        print(f"[УВАГА] config.json: {exc}. Використано типові налаштування.")
        return dict(DEFAULTS)


def show(table):
    """Друкує таблицю з вирівняними стовпцями."""
    table = table.copy()
    for column in table.columns:
        if pd.api.types.is_datetime64_any_dtype(table[column]):
            table[column] = table[column].dt.strftime("%d.%m.%Y")
    print(table.to_string(index=False, col_space=11, float_format="{:.2f}".format))


class App:
    """Зв'язує пункти меню з модулями програми."""

    def __init__(self):
        self._config = load_config()
        self._data = ExcelDataManager()
        self._actions = {"1": self.load, "2": self.preview, "3": self.filter,
                         "4": self.sort, "5": self.analyze, "6": self.export}

    def run(self):
        print(MENU)
        while True:
            choice = input("\nПункт меню (Enter - показати меню): ").strip()
            if choice == "0":
                print("Роботу завершено.")
                break
            if choice == "":
                print(MENU)
            elif choice not in self._actions:
                print(f"[ПОМИЛКА] Пункту '{choice}' немає в меню.")
            else:
                self._execute(self._actions[choice])

    @staticmethod
    def _execute(action):
        """Перетворює винятки на повідомлення, щоб програма не завершилася аварійно."""
        try:
            action()
        except PermissionError as exc:
            name = Path(exc.filename or "report.xlsx").name
            print(f"[ПОМИЛКА] Закрийте файл {name} і спробуйте ще раз.")
        except Exception as exc:
            print(f"[ПОМИЛКА] {exc}")

    def load(self):
        default = self._config["input_file"]
        path = input(f"Шлях до файлу (Enter - {default}): ").strip().strip('"') or default
        print("[INFO] Завантаження та очищення...")
        for name, value in self._data.load(BASE_DIR / path).items():
            print(f"  {name}: {value}")

    def preview(self):
        view = self._data.view
        text = input("Скільки рядків показати (Enter - 10): ").strip() or "10"
        if not text.isdecimal() or int(text) == 0:
            raise ValueError(f"Потрібне ціле число, більше за 0, а не '{text}'.")
        show(view.head(int(text)))
        print(f"[INFO] Рядків у вибірці: {len(view)}. Фільтри: {self._data.filters}")

    def filter(self):
        print("Стовпці:", ", ".join(self._data.view.columns))
        column = input("Стовпець (Enter - скинути фільтри): ").strip()
        if column:
            sign = input(f"Оператор ({' '.join(self._data.OPERATORS)}): ").strip()
            self._data.filter(column, sign, input("Значення: ").strip())
        else:
            self._data.reset()
        print(f"[OK] Рядків у вибірці: {len(self._data.view)}. Фільтри: {self._data.filters}")

    def sort(self):
        print("Стовпці:", ", ".join(self._data.view.columns))
        column = input("Стовпець: ").strip()
        order = input("1 - за зростанням, 2 - за спаданням: ").strip()
        if order not in ("1", "2"):
            raise ValueError("Потрібно ввести 1 або 2.")
        self._data.sort(column, ascending=order == "1")
        show(self._data.view.head(5))

    def _tables(self):
        """Усі результати аналізу: назва -> таблиця."""
        analyzer, config = DataAnalyzer(self._data.view), self._config
        return {
            "Основні показники": analyzer.kpi(),
            "Описова статистика": analyzer.stats(),
            "Основне групування": analyzer.group(config["group_column"]),
            "Додаткове групування": analyzer.group(config["second_column"]),
            "Динаміка за місяцями": analyzer.monthly(),
            f"ТОП-{config['top_n']} продажів": analyzer.top(config["top_n"]),
        }

    def analyze(self):
        for title, table in self._tables().items():
            print(f"\n--- {title} ---")
            show(table)

    def export(self):
        tables = self._tables()
        folder = BASE_DIR / self._config["output_dir"]
        folder.mkdir(parents=True, exist_ok=True)
        print("[INFO] Побудова графіків і збереження звітів...")
        charts, exporter = DataVisualizer(folder), ReportExporter(folder)
        images = [
            charts.bar(tables["Основне групування"], self._config["group_column"]),
            charts.share(tables["Додаткове групування"], self._config["second_column"]),
            charts.line(tables["Динаміка за місяцями"]),
        ]
        view = self._data.view
        files = images + [exporter.to_csv(view), exporter.to_json(view),
                          exporter.to_excel(self._data.df, view, tables, images)]
        for file in files:
            print(f"[OK] Збережено: {folder.name}/{file.name}")


if __name__ == "__main__":
    try:
        App().run()
    except (KeyboardInterrupt, EOFError):
        print("\nРоботу перервано.")

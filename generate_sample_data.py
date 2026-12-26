"""Генерація тестового Excel-файлу з навмисно "брудними" даними."""

from datetime import date, timedelta
from pathlib import Path
import random

from openpyxl import Workbook

HEADERS = ["Дата", "Категорія", "Товар", "Кількість", "Ціна", "Місто", "Менеджер"]
CATALOG = {
    "Ноутбуки": [("Lenovo ThinkPad", 34500), ("ASUS VivoBook", 24900), ("HP Pavilion", 28900)],
    "Смартфони": [("Samsung Galaxy A55", 16500), ("iPhone 15", 36900), ("Xiaomi Redmi Note", 9800)],
    "Аксесуари": [("Миша Logitech", 1250), ("Клавіатура Keychron", 3400), ("Навушники Sony", 5600)],
    "Монітори": [('Dell 27"', 11200), ("LG UltraGear", 13800), ("Samsung Odyssey", 14500)],
}
CITIES = ["Київ", "Львів", "Суми", "Одеса", "Дніпро", "Харків"]
MANAGERS = ["Іваненко О.", "Петренко М.", "Коваленко І.", "Бондар Д."]


def make_clean_records(rows: int) -> list:
    """Створює список коректних записів про продажі."""
    start_date = date(2026, 1, 5)
    records = []
    for _ in range(rows):
        category = random.choice(list(CATALOG))
        product, base_price = random.choice(CATALOG[category])
        price = round(base_price * random.uniform(0.92, 1.08), 2)
        order_date = start_date + timedelta(days=random.randint(0, 170))
        records.append([order_date, category, product, random.randint(1, 6), price,
                        random.choice(CITIES), random.choice(MANAGERS)])
    return records


def add_dirty_values(records: list) -> None:
    """Псує частину записів, щоб показати роботу етапу очищення."""
    # Зайві пробіли в тексті
    records[2][1] = f"  {records[2][1]}  "
    records[5][5] = f" {records[5][5]} "
    records[41][6] = records[41][6].replace(" ", "   ")
    # Пропущені значення
    records[8][4] = None
    records[33][4] = None
    records[12][3] = None
    records[15][5] = None
    records[47][6] = None
    records[19][2] = None
    records[52][0] = None
    # Числа й дати, записані як текст ("\u00a0" - нерозривний пробіл)
    records[22][3] = " 3 "
    records[25][4] = f"{records[25][4]:,.2f}".replace(",", "\u00a0").replace(".", ",")
    records[38][4] = f"{records[38][4]:.2f} грн".replace(".", ",")
    records[30][0] = records[30][0].strftime("%d.%m.%Y")
    records[44][0] = records[44][0].strftime("%d.%m.%Y")
    # Неможливе значення: від'ємна кількість
    records[28][3] = -2
    # Повні дублікати рядків
    for index in (0, 1, 4, 17):
        records.append(list(records[index]))


def generate_sales_excel(output_path: Path, rows: int = 120) -> Path:
    """Створює вхідний XLSX-файл із продажами, пропусками та дублікатами."""
    random.seed(42)  # однакові дані під час кожного запуску
    records = make_clean_records(rows)
    add_dirty_values(records)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Продажі"
    sheet.append(HEADERS)
    for record in records:
        sheet.append(record)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)
    print(f"[OK] Тестовий файл створено: {output_path} (рядків даних: {len(records)})")
    return output_path


if __name__ == "__main__":
    try:
        generate_sales_excel(Path(__file__).resolve().parent / "data" / "input.xlsx")
    except PermissionError:
        print("[ПОМИЛКА] Закрийте data/input.xlsx в Excel і запустіть скрипт ще раз.")

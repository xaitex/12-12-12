"""Завантаження, очищення, фільтрація та сортування даних."""

import operator
from pathlib import Path
import re
import zipfile

import pandas as pd

# Порядок літер для сортування: у Unicode "І" стоїть перед "Б"
ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
UA_ORDER = str.maketrans({letter: chr(0xE000 + i) for i, letter in enumerate(ALPHABET)})


def to_number(value):
    """Перетворює "12 450,50" або "980 грн" на число, інший текст - на None."""
    if not isinstance(value, str):
        return value
    text = re.sub(r"\s|грн", "", value).replace(",", ".")
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else None


def to_dates(series):
    """Читає дати у форматах РРРР-ММ-ДД і ДД.ММ.РРРР."""
    iso = pd.to_datetime(series, errors="coerce", format="ISO8601")
    local = pd.to_datetime(series.where(iso.isna()).astype("string").str.strip(),
                           errors="coerce", format="%d.%m.%Y")
    return iso.fillna(local)


class ExcelDataManager:
    """Зберігає таблицю продажів і поточну вибірку з неї."""

    TEXT = ["Категорія", "Товар", "Місто", "Менеджер"]
    COLUMNS = ["Дата", "Категорія", "Товар", "Кількість", "Ціна", "Місто", "Менеджер"]
    OPERATORS = {"==": operator.eq, "!=": operator.ne, ">": operator.gt,
                 ">=": operator.ge, "<": operator.lt, "<=": operator.le}

    def __init__(self):
        self._df = None      # очищена таблиця
        self._view = None    # вибірка після фільтрів і сортування
        self._filters = []   # опис застосованих фільтрів

    @property
    def df(self):
        self._check_loaded()
        return self._df.copy()

    @property
    def view(self):
        self._check_loaded()
        return self._view.copy()

    @property
    def filters(self):
        return "; ".join(self._filters) or "немає"

    def _check_loaded(self):
        if self._df is None:
            raise RuntimeError("Спочатку завантажте файл (пункт 1).")

    def load(self, path):
        """Читає .xlsx або .csv, очищує дані та повертає статистику очищення."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Файл не знайдено: {path}")
        if path.suffix.lower() not in (".xlsx", ".csv"):
            raise ValueError(f"Формат '{path.suffix}' не підтримується, потрібен .xlsx чи .csv.")
        try:
            if path.suffix.lower() == ".xlsx":
                raw = pd.read_excel(path, engine="openpyxl")
            else:
                header = path.read_text(encoding="utf-8-sig").split("\n")[0]
                separator = ";" if ";" in header else ","
                raw = pd.read_csv(path, sep=separator, encoding="utf-8-sig")
        except (zipfile.BadZipFile, KeyError, UnicodeDecodeError,
                pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
            raise ValueError("Файл пошкоджено або він порожній.") from exc
        missing = [column for column in self.COLUMNS if column not in raw.columns]
        if missing:
            raise ValueError(f"У файлі немає стовпців: {', '.join(missing)}")
        self._df, report = self._clean(raw[self.COLUMNS].copy())
        self.reset()
        return report

    def _clean(self, df):
        """Виправляє типи, видаляє помилкові рядки, заповнює пропуски."""
        report = {"Рядків у файлі": len(df)}
        for column in self.TEXT:
            text = df[column].astype("string").str.replace(r"\s+", " ", regex=True)
            df[column] = text.str.strip().replace("", pd.NA)
        for column in ("Кількість", "Ціна"):
            df[column] = pd.to_numeric(df[column].map(to_number), errors="coerce")
        df["Дата"] = to_dates(df["Дата"])

        before = len(df)
        df = df.drop_duplicates()
        report["Видалено дублікатів"] = before - len(df)

        before = len(df)
        df = df.dropna(subset=["Дата", "Категорія", "Товар"])
        df = df[~(df["Кількість"] <= 0) & ~(df["Ціна"] <= 0)].copy()
        report["Видалено помилкових рядків"] = before - len(df)

        report["Заповнено пропусків"] = int(df.isna().sum().sum())
        # Ціну беремо як медіану цього ж товару, бо миша і ноутбук коштують по-різному
        df["Ціна"] = df["Ціна"].fillna(df.groupby("Товар")["Ціна"].transform("median"))
        df = df.dropna(subset=["Ціна"])
        df["Ціна"] = df["Ціна"].round(2)
        df["Кількість"] = df["Кількість"].fillna(1).astype(int)
        df[["Місто", "Менеджер"]] = df[["Місто", "Менеджер"]].fillna("Не вказано")
        if df.empty:
            raise ValueError("Після очищення не залишилося жодного рядка.")
        df["Сума"] = (df["Кількість"] * df["Ціна"]).round(2)
        report["Залишилося рядків"] = len(df)
        return df.reset_index(drop=True), report

    def filter(self, column, sign, value):
        """Звужує поточну вибірку; кілька фільтрів діють разом."""
        self._check_column(column)
        if sign not in self.OPERATORS or (column in self.TEXT and sign not in ("==", "!=")):
            raise ValueError(f"Оператор '{sign}' не підходить для стовпця '{column}'.")
        series = self._view[column]
        if column in self.TEXT:
            series, target = series.str.lower(), value.lower()
        elif column == "Дата":
            target = to_dates(pd.Series([value]))[0]
        else:
            target = to_number(value)
        if pd.isna(target):
            raise ValueError(f"Значення '{value}' не підходить для стовпця '{column}'.")
        result = self._view[self.OPERATORS[sign](series, target)]
        if result.empty:
            raise ValueError("Нічого не знайдено, вибірку не змінено.")
        self._view = result
        self._filters.append(f"{column} {sign} {value}")

    def sort(self, column, ascending):
        """Сортує вибірку, текст - за українською абеткою."""
        self._check_column(column)
        key = None
        if column in self.TEXT:
            def key(series):
                return series.map(lambda text: text.lower().translate(UA_ORDER))
        self._view = self._view.sort_values(column, ascending=ascending, key=key)

    def reset(self):
        """Скасовує фільтри та сортування."""
        self._check_loaded()
        self._view = self._df.copy()
        self._filters = []

    def _check_column(self, column):
        self._check_loaded()
        if column not in self._df.columns:
            raise ValueError(f"Стовпця '{column}' немає в таблиці.")

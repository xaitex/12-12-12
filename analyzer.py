"""Статистика, групування та рейтинг продажів."""

import pandas as pd


class DataAnalyzer:
    """Обчислює показники за вибіркою, не змінюючи її."""

    def __init__(self, df):
        self._df = df

    def kpi(self):
        """Основні показники у вигляді таблиці."""
        total, orders = self._df["Сума"].sum(), len(self._df)
        rows = [("Замовлень", orders),
                ("Продано одиниць", int(self._df["Кількість"].sum())),
                ("Виручка, грн", round(total, 2)),
                ("Середній чек, грн", round(total / orders, 2))]
        return pd.DataFrame(rows, columns=["Показник", "Значення"], dtype=object)

    def stats(self):
        """Описова статистика числових стовпців."""
        numbers = self._df[["Кількість", "Ціна", "Сума"]]
        table = numbers.agg(["mean", "median", "min", "max"]).T
        table.columns = ["Середнє", "Медіана", "Мінімум", "Максимум"]
        return table.round(2).rename_axis("Стовпець").reset_index()

    def group(self, column):
        """Кількість замовлень, виручка та частка для кожного значення стовпця."""
        if column not in self._df.columns:
            raise ValueError(f"Стовпця групування '{column}' немає в таблиці.")
        table = self._df.groupby(column)["Сума"].agg(["count", "sum"])
        table.columns = ["Замовлень", "Виручка"]
        table["Частка, %"] = table["Виручка"] / table["Виручка"].sum() * 100
        return table.sort_values("Виручка", ascending=False).round(2).reset_index()

    def monthly(self):
        """Виручка за місяцями; місяць без продажів отримує нуль."""
        table = self._df.set_index("Дата")["Сума"].resample("MS").sum().reset_index()
        table["Дата"] = table["Дата"].dt.strftime("%m.%Y")
        return table.rename(columns={"Дата": "Місяць", "Сума": "Виручка"}).round(2)

    def top(self, n):
        """N найбільших продажів."""
        return self._df.nlargest(n, "Сума")

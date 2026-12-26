"""Побудова графіків і збереження їх у PNG."""

import matplotlib

matplotlib.use("Agg")  # малюємо одразу у файл, без вікна
import matplotlib.pyplot as plt


class DataVisualizer:
    """Створює три типи діаграм."""

    def __init__(self, output_dir):
        self._dir = output_dir

    def _save(self, figure, axes, title, x_label, y_label, name):
        """Додає підписи, сітку й легенду та зберігає рисунок."""
        axes.set(title=title, xlabel=x_label, ylabel=y_label)
        axes.grid(alpha=0.4)
        axes.set_axisbelow(True)
        axes.legend()
        path = self._dir / name
        figure.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(figure)
        return path

    def bar(self, table, column):
        """Стовпчаста діаграма виручки."""
        figure, axes = plt.subplots(figsize=(7, 4.5))
        bars = axes.bar(table[column], table["Виручка"] / 1000, label="Виручка")
        axes.bar_label(bars, fmt="%.0f")
        axes.margins(y=0.15)
        title = f"Виручка: {column.lower()}"
        return self._save(figure, axes, title, column, "тис. грн", "bar.png")

    def share(self, table, column):
        """Горизонтальна діаграма часток."""
        figure, axes = plt.subplots(figsize=(7, 4.5))
        bars = axes.barh(table[column], table["Частка, %"], label="Частка")
        axes.bar_label(bars, fmt="%.1f%%", padding=3)
        axes.invert_yaxis()  # найбільше значення зверху
        axes.margins(x=0.15)
        title = f"Частка у виручці: {column.lower()}"
        return self._save(figure, axes, title, "Частка, %", column, "share.png")

    def line(self, table):
        """Лінійний графік за місяцями."""
        figure, axes = plt.subplots(figsize=(7, 4.5))
        axes.plot(table["Місяць"], table["Виручка"] / 1000, marker="o", label="Виручка")
        axes.set_ylim(bottom=0)
        title = "Виручка за місяцями"
        return self._save(figure, axes, title, "Місяць", "тис. грн", "monthly.png")

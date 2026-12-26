"""Збереження результатів у XLSX, CSV та JSON."""

from openpyxl.drawing.image import Image
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd


class ReportExporter:
    """Записує вибірку та результати аналізу у файли."""

    def __init__(self, output_dir):
        self._dir = output_dir

    def to_excel(self, df, view, tables, charts):
        """Створює книгу з аркушами "Дані", "Вибірка" та "Аналітика"."""
        path = self._dir / "report.xlsx"
        with pd.ExcelWriter(path, engine="openpyxl", datetime_format="DD.MM.YYYY") as writer:
            for name, table in (("Дані", df), ("Вибірка", view)):
                table.to_excel(writer, sheet_name=name, index=False)
                self._add_totals(writer.sheets[name], len(table) + 1)
            row = 0
            for title, table in tables.items():
                table.to_excel(writer, sheet_name="Аналітика", index=False, startrow=row + 1)
                sheet = writer.sheets["Аналітика"]
                sheet.cell(row + 1, 1, title).font = Font(bold=True, size=13)
                self._style_header(sheet, row + 2)
                row += len(table) + 3
            for number, chart in enumerate(charts):
                image = Image(str(chart))
                image.width, image.height = 560, 560 * image.height // image.width
                sheet.add_image(image, f"K{1 + number * 20}")
            for sheet in writer.sheets.values():
                self._format_cells(sheet)
        return path

    def _add_totals(self, sheet, last):
        """Додає автофільтр і підсумки, які враховують лише видимі рядки."""
        self._style_header(sheet, 1)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = f"A1:H{last}"
        sheet.cell(last + 2, 1, "РАЗОМ").font = Font(bold=True)
        for letter in "DH":  # стовпці "Кількість" і "Сума"
            sheet[f"{letter}{last + 2}"] = f"=SUBTOTAL(109,{letter}2:{letter}{last})"
            sheet[f"{letter}{last + 2}"].font = Font(bold=True)

    @staticmethod
    def _style_header(sheet, row):
        for cell in sheet[row]:
            if cell.value is not None:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", start_color="1F4E78")
                cell.alignment = Alignment(horizontal="center")

    @staticmethod
    def _format_cells(sheet):
        """Задає формат чисел і ширину стовпців."""
        for column in sheet.iter_cols():
            for cell in column:
                if isinstance(cell.value, float):
                    cell.number_format = "#,##0.00"
            sheet.column_dimensions[get_column_letter(column[0].column)].width = 20

    def to_csv(self, view):
        """CSV з роздільником ";" і десятковою комою для українського Excel."""
        path = self._dir / "selection.csv"
        view.to_csv(path, index=False, sep=";", decimal=",", encoding="utf-8-sig")
        return path

    def to_json(self, view):
        path = self._dir / "selection.json"
        view.assign(Дата=view["Дата"].dt.strftime("%Y-%m-%d")).to_json(
            path, orient="records", force_ascii=False, indent=2)
        return path

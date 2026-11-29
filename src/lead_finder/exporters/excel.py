"""Excel export using xlsxwriter."""

import io
from datetime import datetime

import xlsxwriter

from ..models import Lead, LeadQuality
from .base import BaseExporter


class ExcelExporter(BaseExporter):
    """Export leads to Excel format."""

    COLUMNS = [
        ("Name", 30),
        ("Specialty", 20),
        ("Address", 40),
        ("Wilaya", 15),
        ("City", 15),
        ("Phone", 20),
        ("Website", 30),
        ("Rating", 10),
        ("Reviews", 10),
        ("Quality Score", 12),
        ("Quality Level", 12),
    ]

    @property
    def file_extension(self) -> str:
        return "xlsx"

    @property
    def content_type(self) -> str:
        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def export(self, leads: list[Lead]) -> bytes:
        """Export leads to Excel bytes.

        Args:
            leads: List of leads to export

        Returns:
            Excel file as bytes
        """
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
        worksheet = workbook.add_worksheet("Leads")

        # Create formats
        header_format = workbook.add_format(
            {
                "bold": True,
                "bg_color": "#4472C4",
                "font_color": "white",
                "border": 1,
                "align": "center",
                "valign": "vcenter",
            }
        )

        cell_format = workbook.add_format(
            {
                "border": 1,
                "valign": "vcenter",
            }
        )

        # Quality level formats
        quality_formats = {
            LeadQuality.HIGH: workbook.add_format(
                {
                    "bg_color": "#C6EFCE",
                    "font_color": "#006100",
                    "border": 1,
                    "align": "center",
                }
            ),
            LeadQuality.MEDIUM: workbook.add_format(
                {
                    "bg_color": "#FFEB9C",
                    "font_color": "#9C5700",
                    "border": 1,
                    "align": "center",
                }
            ),
            LeadQuality.LOW: workbook.add_format(
                {
                    "bg_color": "#FFC7CE",
                    "font_color": "#9C0006",
                    "border": 1,
                    "align": "center",
                }
            ),
        }

        number_format = workbook.add_format(
            {
                "border": 1,
                "align": "center",
                "num_format": "0.0",
            }
        )

        # Write headers and set column widths
        for col, (name, width) in enumerate(self.COLUMNS):
            worksheet.write(0, col, name, header_format)
            worksheet.set_column(col, col, width)

        # Write data
        for row, lead in enumerate(leads, start=1):
            data = lead.to_excel_row()

            worksheet.write(row, 0, data["Name"], cell_format)
            worksheet.write(row, 1, data["Specialty"], cell_format)
            worksheet.write(row, 2, data["Address"], cell_format)
            worksheet.write(row, 3, data["Wilaya"], cell_format)
            worksheet.write(row, 4, data["City"], cell_format)
            worksheet.write(row, 5, data["Phone"], cell_format)
            worksheet.write(row, 6, data["Website"], cell_format)

            # Rating
            if data["Rating"]:
                worksheet.write(row, 7, data["Rating"], number_format)
            else:
                worksheet.write(row, 7, "", cell_format)

            # Reviews
            if data["Reviews"]:
                worksheet.write(row, 8, data["Reviews"], cell_format)
            else:
                worksheet.write(row, 8, "", cell_format)

            # Quality Score
            if data["Quality Score"]:
                worksheet.write(row, 9, data["Quality Score"], number_format)
            else:
                worksheet.write(row, 9, "", cell_format)

            # Quality Level with conditional formatting
            quality_level = lead.quality_level
            if quality_level:
                fmt = quality_formats.get(quality_level, cell_format)
                worksheet.write(row, 10, data["Quality Level"], fmt)
            else:
                worksheet.write(row, 10, "", cell_format)

        # Freeze header row
        worksheet.freeze_panes(1, 0)

        # Add autofilter
        if leads:
            worksheet.autofilter(0, 0, len(leads), len(self.COLUMNS) - 1)

        workbook.close()
        output.seek(0)
        return output.getvalue()

    def get_filename(self, prefix: str = "leads") -> str:
        """Generate filename with timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}.{self.file_extension}"

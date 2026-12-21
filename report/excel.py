"""Write the formatted Excel report."""
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.marker import DataPoint
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill

HEAD_FILL = PatternFill("solid", fgColor="1F4E78")
HEAD_FONT = Font(bold=True, color="FFFFFF")
RED = PatternFill("solid", fgColor="F4CCCC")
GREEN = PatternFill("solid", fgColor="D9EAD3")
MONEY = '"£"#,##0;-"£"#,##0'
PERCENT = "0.0%"
NUMBER = "#,##0"


def header(ws, row, titles):
    for col, title in enumerate(titles, 1):
        c = ws.cell(row, col, title)
        c.fill, c.font = HEAD_FILL, HEAD_FONT


def widths(ws, values):
    for letter, width in values.items():
        ws.column_dimensions[letter].width = width


def table(ws, frame, formats):
    header(ws, 1, list(frame.columns))
    for r, row in enumerate(frame.itertuples(index=False), 2):
        for c, value in enumerate(row, 1):
            cell = ws.cell(r, c, value)
            if isinstance(value, str):
                cell.data_type = "s"  # text from the data is never a formula
            if frame.columns[c - 1] in formats:
                cell.number_format = formats[frame.columns[c - 1]]
    ws.freeze_panes = "A2"


def trend_sheet(ws, months):
    header(ws, 1, ["Month", "Gross sales", "Cancelled", "Net sales", "Orders",
                   "Avg order value", "Cancel rate", "Customers", "Target"])
    for r, (month, k) in enumerate(months.iterrows(), 2):
        target = None if k["target"] != k["target"] else float(k["target"])
        row = [month, float(k["gross"]), float(k["cancelled"]), f"=B{r}-C{r}",
               int(k["orders"]), f"=B{r}/E{r}", f"=C{r}/B{r}",
               int(k["customers"]), target]
        formats = [None, MONEY, MONEY, MONEY, NUMBER, MONEY, PERCENT, NUMBER, MONEY]
        for c, (value, fmt) in enumerate(zip(row, formats), 1):
            cell = ws.cell(r, c, value)
            if fmt:
                cell.number_format = fmt
    ws.freeze_panes = "B2"
    widths(ws, {k: 16 for k in "ABCDEFGHI"})

    chart = LineChart()
    chart.title, chart.width, chart.height = "Net sales per month", 24, 9
    chart.add_data(Reference(ws, min_col=4, min_row=1, max_row=len(months) + 1),
                   titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=len(months) + 1))
    chart.series[0].smooth = False  # straight lines, no invented peaks
    chart.x_axis.delete = chart.y_axis.delete = False
    ws.add_chart(chart, f"A{len(months) + 4}")


def summary_sheet(ws, month, row_of_month, has_previous, comments):
    ws["A1"] = f"Monthly sales report {month}"
    ws["A1"].font = Font(bold=True, size=16)
    header(ws, 3, ["KPI", "This month", "Previous month", "Change"])
    kpis = [("Gross sales", "B", MONEY), ("Cancelled", "C", MONEY),
            ("Net sales", "D", MONEY), ("Orders", "E", NUMBER),
            ("Avg order value", "F", MONEY), ("Cancel rate", "G", PERCENT)]
    for r, (name, col, fmt) in enumerate(kpis, 4):
        ws.cell(r, 1, name)
        ws.cell(r, 2, f"=Trend!{col}{row_of_month}").number_format = fmt
        if has_previous:
            ws.cell(r, 3, f"=Trend!{col}{row_of_month - 1}").number_format = fmt
            ws.cell(r, 4, f'=IFERROR(B{r}/C{r}-1,"n/a")').number_format = PERCENT
    # For cancellations an increase is bad, so the colours are swapped.
    for area, good, bad in [("D4", "greaterThan", "lessThan"),
                            ("D6:D8", "greaterThan", "lessThan"),
                            ("D5", "lessThan", "greaterThan"),
                            ("D9", "lessThan", "greaterThan")]:
        ws.conditional_formatting.add(area, CellIsRule(operator=good, formula=["0"], fill=GREEN))
        ws.conditional_formatting.add(area, CellIsRule(operator=bad, formula=["0"], fill=RED))

    ws["A11"], ws["A12"], ws["A13"] = "Target net sales", "Actual net sales", "Difference"
    ws["B11"] = f'=IF(ISBLANK(Trend!I{row_of_month}),"n/a",Trend!I{row_of_month})'
    ws["B12"] = f"=Trend!D{row_of_month}"
    ws["B13"] = '=IFERROR(B12-B11,"n/a")'
    for cell in ("B11", "B12", "B13"):
        ws[cell].number_format = MONEY
    ws.conditional_formatting.add("B13", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
    ws["C11"] = "Assumption: same month last year + 5 %"

    ws["A15"] = "Comments"
    ws["A15"].font = Font(bold=True)
    for r, text in enumerate(comments, 16):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
        ws.cell(r, 1, text).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 34
    widths(ws, {"A": 24, "B": 18, "C": 18, "D": 34})


def variance_sheet(ws, v, old_month, new_month):
    header(ws, 1, ["Step", "Amount", "Chart base", "Bar"])
    labels = [f"Sales {old_month}", "Price", "Volume", "Mix",
              "New products", "Lost products", f"Sales {new_month}"]
    keys = ["start", "price", "volume", "mix", "new", "lost", "end"]
    running = 0.0
    for r, (label, key) in enumerate(zip(labels, keys), 2):
        amount = v[key]
        if key in ("start", "end"):
            base, running = 0.0, amount
        else:
            base = min(running, running + amount)
            running += amount
        ws.cell(r, 1, label)
        ws.cell(r, 2, amount).number_format = MONEY
        ws.cell(r, 3, base).number_format = MONEY
        ws.cell(r, 4, abs(amount)).number_format = MONEY
    ws["A10"], ws["B10"] = "Check (should be 0)", "=ROUND(B2+SUM(B3:B7)-B8,2)"
    widths(ws, {"A": 24, "B": 16, "C": 16, "D": 16})

    chart = BarChart()
    chart.type, chart.grouping, chart.overlap = "col", "stacked", 100
    chart.title, chart.width, chart.height = "What changed sales", 22, 10
    chart.add_data(Reference(ws, min_col=3, max_col=4, min_row=1, max_row=8),
                   titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=8))
    chart.series[0].graphicalProperties.noFill = True  # invisible base = waterfall
    # Totals blue, increases green, decreases red.
    for i, key in enumerate(keys):
        colour = "1F4E78" if key in ("start", "end") else ("6AA84F" if v[key] >= 0 else "CC0000")
        point = DataPoint(idx=i)
        point.graphicalProperties.solidFill = colour
        chart.series[1].dPt.append(point)
    chart.legend = None
    chart.x_axis.delete = chart.y_axis.delete = False
    ws.add_chart(chart, "F2")


def write_report(path, month, months, variance, old_month, comments,
                 products, cancelled_products, cancel_customers, quality):
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    trend_sheet(wb.create_sheet("Trend"), months)
    row = list(months.index).index(month) + 2
    summary_sheet(summary, month, row, row > 2, comments)
    if variance:
        variance_sheet(wb.create_sheet("Variance"), variance, old_month, month)

    money = {"Value": MONEY, "Units": NUMBER}
    for name, frame in [("Top products", products),
                        ("Cancelled products", cancelled_products),
                        ("Cancel customers", cancel_customers),
                        ("Data quality", quality)]:
        ws = wb.create_sheet(name)
        table(ws, frame, {**money, "Rows": NUMBER})
        widths(ws, {"A": 46 if name == "Data quality" else 16,
                    "B": 40, "C": 22, "D": 16})

    for ws in wb.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToHeight = 1
    wb.save(path)

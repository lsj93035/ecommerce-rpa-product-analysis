from pathlib import Path

from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "jd_bluetooth_earphone_sample_v1_3.xlsx"
OUT_DIR = ROOT / "screenshots"


def font(size=24, bold=False):
    candidates = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def cell_text(value):
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.2f}".rstrip("0").rstrip(".")
    return str(value)


def wrap_text(draw, text, font_obj, max_width):
    text = cell_text(text)
    if not text:
        return [""]
    lines = []
    current = ""
    for ch in text:
        trial = current + ch
        if draw.textbbox((0, 0), trial, font=font_obj)[2] <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return lines[:4]


def draw_sheet_table(ws, out_file, title, start_row, end_row, start_col, end_col, col_widths=None):
    OUT_DIR.mkdir(exist_ok=True)
    header_font = font(32, True)
    cell_font = font(20)
    bold_font = font(20, True)
    small_font = font(17)

    cols = end_col - start_col + 1
    if col_widths is None:
        col_widths = [180] * cols
    row_h = 72
    title_h = 82
    pad = 28
    width = sum(col_widths) + pad * 2
    height = title_h + (end_row - start_row + 1) * row_h + pad

    img = Image.new("RGB", (width, height), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, width, title_h), fill="#0f766e")
    draw.text((pad, 22), title, font=header_font, fill="white")

    y = title_h
    for r in range(start_row, end_row + 1):
        x = pad
        bg = "#ffffff" if (r - start_row) % 2 == 0 else "#eef7f6"
        if r == start_row:
            bg = "#d9f3ef"
        draw.rectangle((pad, y, width - pad, y + row_h), fill=bg)
        for idx, c in enumerate(range(start_col, end_col + 1)):
            w = col_widths[idx]
            value = ws.cell(r, c).value
            f = bold_font if r == start_row or c == start_col else cell_font
            if idx == 0 and r != start_row:
                f = bold_font
            lines = wrap_text(draw, value, f, w - 18)
            text_y = y + 12
            for line in lines:
                draw.text((x + 9, text_y), line, font=f if len(line) < 50 else small_font, fill="#1f2937")
                text_y += 24
            draw.line((x, y, x, y + row_h), fill="#d0d7de")
            x += w
        draw.line((width - pad, y, width - pad, y + row_h), fill="#d0d7de")
        draw.line((pad, y + row_h, width - pad, y + row_h), fill="#d0d7de")
        y += row_h
    img.save(OUT_DIR / out_file)


def draw_dashboard(ws):
    img = Image.new("RGB", (1180, 760), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    title_font = font(38, True)
    label_font = font(22)
    value_font = font(34, True)
    body_font = font(22)

    draw.rectangle((0, 0, 1180, 96), fill="#0f766e")
    draw.text((42, 28), "京东蓝牙耳机商品采集 Dashboard", font=title_font, fill="white")

    metrics = []
    for row in ws.iter_rows(min_row=1, max_row=28, values_only=True):
        for idx in range(len(row) - 1):
            label = row[idx]
            value = row[idx + 1]
            if label in ["采集商品数", "去重后商品数", "重复商品数", "最低价", "最高价", "平均价", "主流价格区间"]:
                metrics.append((label, value))

    x0, y0 = 42, 130
    card_w, card_h = 250, 128
    for i, (label, value) in enumerate(metrics[:8]):
        x = x0 + (i % 4) * (card_w + 26)
        y = y0 + (i // 4) * (card_h + 28)
        draw.rounded_rectangle((x, y, x + card_w, y + card_h), radius=14, fill="white", outline="#d0d7de")
        draw.text((x + 22, y + 20), cell_text(label), font=label_font, fill="#475569")
        draw.text((x + 22, y + 62), cell_text(value), font=value_font, fill="#0f766e")

    notes = [
        "数据来源：影刀 RPA 采集京东搜索页，关键词为“蓝牙耳机”。",
        "处理结果：字段清洗、价格数值化、评论数转换、去重标记、命中关键词和推荐分计算。",
        "分析结论：样本价格主要集中在 100-199 元区间，可用于竞品筛选和选品初步判断。",
    ]
    y = 460
    draw.text((42, y), "项目结论", font=font(28, True), fill="#111827")
    y += 50
    for note in notes:
        draw.text((62, y), "• " + note, font=body_font, fill="#1f2937")
        y += 42

    img.save(OUT_DIR / "excel-dashboard.png")


def draw_analysis_summary(ws):
    rows = []
    for row in ws.iter_rows(values_only=True):
        text = " ".join(cell_text(v) for v in row if cell_text(v).strip())
        if text.strip():
            rows.append(text.strip())

    title_font = font(36, True)
    body_font = font(22)
    num_font = font(24, True)
    width = 1280
    pad = 42
    line_h = 31
    blocks = []
    dummy = Image.new("RGB", (10, 10), "white")
    draw = ImageDraw.Draw(dummy)
    for idx, text in enumerate(rows[:10], 1):
        prefix = f"{idx}. "
        wrapped = []
        current = ""
        for ch in text:
            trial = current + ch
            if draw.textbbox((0, 0), trial, font=body_font)[2] <= width - pad * 2 - 42:
                current = trial
            else:
                wrapped.append(current)
                current = ch
        if current:
            wrapped.append(current)
        blocks.append((prefix, wrapped))

    height = 108 + sum(max(1, len(lines)) * line_h + 28 for _, lines in blocks) + 32
    img = Image.new("RGB", (width, height), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, width, 92), fill="#0f766e")
    draw.text((pad, 24), "Analysis Summary 分析总结", font=title_font, fill="white")

    y = 120
    for prefix, lines in blocks:
        draw.rounded_rectangle((pad, y - 12, width - pad, y + max(1, len(lines)) * line_h + 18), radius=12, fill="white", outline="#d0d7de")
        draw.text((pad + 18, y), prefix, font=num_font, fill="#0f766e")
        tx = pad + 58
        for i, line in enumerate(lines):
            draw.text((tx, y + i * line_h), line, font=body_font, fill="#1f2937")
        y += max(1, len(lines)) * line_h + 38
    img.save(OUT_DIR / "analysis-summary.png")


def main():
    wb = load_workbook(DATA_FILE, data_only=True)
    draw_dashboard(wb["Dashboard"])
    draw_sheet_table(
        wb["Top_Products"],
        "top-products.png",
        "Top Products 推荐商品",
        1,
        11,
        1,
        6,
        [80, 430, 110, 230, 130, 150],
    )
    draw_analysis_summary(wb["Analysis_Summary"])


if __name__ == "__main__":
    main()

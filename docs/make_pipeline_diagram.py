from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont


def load_font(size: int):
    # DejaVu fonts usually available
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def round_rect(draw: ImageDraw.ImageDraw, xy, radius, outline=(0,0,0), width=2, fill=(255,255,255)):
    draw.rounded_rectangle(xy, radius=radius, outline=outline, width=width, fill=fill)


def arrow(draw, start, end, width=3):
    draw.line([start, end], fill=(0,0,0), width=width)
    # arrow head
    ex, ey = end
    sx, sy = start
    dx, dy = ex - sx, ey - sy
    # Normalize
    import math
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    # perpendicular
    px, py = -uy, ux
    head_len = 14
    head_w = 7
    p1 = (ex - int(ux * head_len) + int(px * head_w), ey - int(uy * head_len) + int(py * head_w))
    p2 = (ex - int(ux * head_len) - int(px * head_w), ey - int(uy * head_len) - int(py * head_w))
    draw.polygon([end, p1, p2], fill=(0,0,0))


def center_text(draw, box, text, font):
    x0, y0, x1, y1 = box
    w = x1 - x0
    h = y1 - y0
    lines = text.split("\n")
    # simple line layout
    line_heights = [draw.textbbox((0,0), ln, font=font)[3] for ln in lines]
    total_h = sum(line_heights) + (len(lines)-1)*4
    y = y0 + (h - total_h)//2
    for i, ln in enumerate(lines):
        tw = draw.textbbox((0,0), ln, font=font)[2]
        draw.text((x0 + (w - tw)//2, y), ln, fill=(0,0,0), font=font)
        y += line_heights[i] + 4


def main():
    W, H = 1400, 800
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)

    title_font = load_font(34)
    font = load_font(18)
    small = load_font(15)

    d.text((40, 25), "Automated Reporting / ETL Pipeline", fill=(0,0,0), font=title_font)
    d.text((40, 70), "Retail Store Inventory dataset -> staging -> cleaning/validation -> SQLite warehouse -> reports + dashboard", fill=(0,0,0), font=small)

    # Boxes (x0,y0,x1,y1)
    raw = (80, 170, 360, 270)
    staging = (420, 170, 700, 270)
    transform = (760, 170, 1040, 270)

    warehouse = (420, 360, 700, 470)
    reports = (80, 560, 360, 690)
    dashboard = (760, 560, 1040, 690)

    round_rect(d, raw, 18)
    round_rect(d, staging, 18)
    round_rect(d, transform, 18)
    round_rect(d, warehouse, 18)
    round_rect(d, reports, 18)
    round_rect(d, dashboard, 18)

    center_text(d, raw, "RAW LANDING\nCSV drop", font)
    center_text(d, staging, "STAGING\nTimestamped copy\n+ manifest.json", font)
    center_text(d, transform, "TRANSFORM + DQ\nType casting\nRules + quarantine\nDedup", font)
    center_text(d, warehouse, "LOAD\nSQLite star schema\n(dims + fact)\n+ aggregates", font)
    center_text(d, reports, "AUTOMATED OUTPUTS\nDaily KPIs (CSV)\nCategory/Region KPIs\nHTML summary", font)
    center_text(d, dashboard, "INTERACTIVE DASHBOARD\nFilters + KPIs\nTrends + breakdowns", font)

    # Arrows top row
    arrow(d, (360, 220), (420, 220))
    arrow(d, (700, 220), (760, 220))

    # Down arrow to warehouse
    arrow(d, (900, 270), (560, 360))

    # Outgoing to reports/dashboard
    arrow(d, (420, 415), (360, 625))
    arrow(d, (700, 415), (760, 625))

    # Footer note
    d.text((40, 740), "Run order: 01_extract.py -> 02_transform.py -> 03_load_sqlite.py -> 04_generate_reports.py -> dash_app/app.py", fill=(0,0,0), font=small)

    out_path = "/mnt/data/automated-reporting-etl-pipeline/assets/pipeline_diagram.png"
    img.save(out_path)


if __name__ == "__main__":
    main()

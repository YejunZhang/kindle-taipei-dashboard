#!/usr/bin/env python3
"""
Taipei E-Ink Weather Dashboard Renderer (1072 x 1448, 8-bit grayscale PNG)
Designed for Kindle Paperwhite 3 / Voyage (300 PPI) using Open-Meteo API (no API key required).
"""

import argparse
import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageDraw, ImageFont

# Kindle PW3 / Voyage native resolution
WIDTH = 1072
HEIGHT = 1448

# Taipei coordinates
LAT = 25.0330
LON = 121.5654
CITY_ZH = "台北"
CITY_EN = "TAIPEI"
TZ = timezone(timedelta(hours=8))

# Grayscale palette (0=black, 255=white)
BLACK = 0
DARK = 48
MID = 110
LIGHT = 175
PALE = 228
BG_CARD = 244
WHITE = 255

WEEKDAYS_ZH = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
WEEKDAYS_SHORT = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

WMO_DESC = {
    0: ("晴朗", "sun"),
    1: ("大部晴朗", "sun"),
    2: ("多云", "partly_cloudy"),
    3: ("阴天", "cloud"),
    45: ("有雾", "fog"),
    48: ("冻雾", "fog"),
    51: ("毛毛雨", "drizzle"),
    53: ("小毛毛雨", "drizzle"),
    55: ("密毛毛雨", "drizzle"),
    56: ("冻毛毛雨", "drizzle"),
    57: ("强冻毛毛雨", "drizzle"),
    61: ("小雨", "rain"),
    63: ("中雨", "rain"),
    65: ("大雨", "rain"),
    66: ("冻雨", "rain"),
    67: ("强冻雨", "rain"),
    71: ("小雪", "snow"),
    73: ("中雪", "snow"),
    75: ("大雪", "snow"),
    77: ("雪粒", "snow"),
    80: ("阵雨", "rain"),
    81: ("中阵雨", "rain"),
    82: ("强阵雨", "rain"),
    85: ("阵雪", "snow"),
    86: ("强阵雪", "snow"),
    95: ("雷阵雨", "storm"),
    96: ("雷雨夹冰雹", "storm"),
    99: ("强雷暴冰雹", "storm"),
}


def find_font(bold=False):
    """Find a CJK-capable TrueType/OpenType font across Linux (GitHub Actions) and macOS."""
    candidates_bold = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansSC-Bold.otf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    candidates_regular = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for path in (candidates_bold if bold else candidates_regular):
        if os.path.exists(path):
            return path
    return None


def load_font(size, bold=False):
    path = find_font(bold=bold)
    if path:
        # PingFang.ttc index 2 is Medium/Semibold on macOS; index 0 is Regular
        idx = 0
        if path.endswith("PingFang.ttc") and bold:
            idx = 2
        try:
            return ImageFont.truetype(path, size=size, index=idx)
        except Exception:
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def fetch_weather():
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={LAT}&longitude={LON}"
        f"&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"
        f"&hourly=temperature_2m,precipitation_probability,weather_code"
        f"&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max"
        f"&timezone=Asia%2FTaipei&forecast_days=6"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "KindleTaipeiDashboard/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def draw_weather_icon(draw, cx, cy, r, kind, stroke=5):
    """Draw crisp geometric e-ink weather icons centered at (cx, cy) with radius r."""
    if kind == "sun":
        sun_r = int(r * 0.44)
        draw.ellipse((cx - sun_r, cy - sun_r, cx + sun_r, cy + sun_r), fill=BG_CARD, outline=BLACK, width=stroke)
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            x1 = cx + math.cos(rad) * (r * 0.62)
            y1 = cy + math.sin(rad) * (r * 0.62)
            x2 = cx + math.cos(rad) * (r * 0.88)
            y2 = cy + math.sin(rad) * (r * 0.88)
            draw.line((x1, y1, x2, y2), fill=BLACK, width=stroke)
    elif kind == "partly_cloudy":
        # Small sun behind top-right
        sx, sy = cx + int(r * 0.24), cy - int(r * 0.24)
        sr = int(r * 0.30)
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            draw.line(
                (sx + math.cos(rad) * (sr + r * 0.10), sy + math.sin(rad) * (sr + r * 0.10),
                 sx + math.cos(rad) * (sr + r * 0.24), sy + math.sin(rad) * (sr + r * 0.24)),
                fill=DARK, width=max(2, stroke - 1)
            )
        draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=WHITE, outline=BLACK, width=stroke)
        # Foreground cloud
        _draw_cloud(draw, cx - int(r * 0.08), cy + int(r * 0.14), int(r * 0.78), stroke, fill=WHITE)
    elif kind == "cloud":
        _draw_cloud(draw, cx, cy + int(r * 0.04), int(r * 0.88), stroke, fill=BG_CARD)
    elif kind == "fog":
        _draw_cloud(draw, cx, cy - int(r * 0.12), int(r * 0.76), stroke, fill=BG_CARD)
        for i in range(3):
            y = cy + int(r * (0.34 + i * 0.18))
            w = int(r * (0.68 if i != 1 else 0.52))
            draw.line((cx - w, y, cx + w, y), fill=DARK, width=max(2, stroke - 1))
    elif kind in ("drizzle", "rain"):
        _draw_cloud(draw, cx, cy - int(r * 0.16), int(r * 1.05), stroke, fill=BG_CARD)
        drops = 3 if kind == "drizzle" else 4
        span = int(r * 0.84)
        start_x = cx - span // 2
        step = span // max(1, drops - 1)
        for i in range(drops):
            x = start_x + i * step
            y1 = cy + int(r * 0.28)
            y2 = cy + int(r * (0.52 if kind == "drizzle" else 0.66))
            draw.line((x, y1, x - int(r * 0.10), y2), fill=BLACK, width=max(2, stroke - 1))
    elif kind == "storm":
        _draw_cloud(draw, cx, cy - int(r * 0.18), int(r * 0.78), stroke, fill=PALE)
        # Lightning bolt
        bolt = [
            (cx + int(r * 0.04), cy + int(r * 0.18)),
            (cx - int(r * 0.18), cy + int(r * 0.52)),
            (cx + int(r * 0.02), cy + int(r * 0.52)),
            (cx - int(r * 0.12), cy + int(r * 0.86)),
            (cx + int(r * 0.22), cy + int(r * 0.42)),
            (cx + int(r * 0.02), cy + int(r * 0.42)),
        ]
        draw.polygon(bolt, fill=BLACK)
    elif kind == "snow":
        _draw_cloud(draw, cx, cy - int(r * 0.18), int(r * 0.78), stroke, fill=WHITE)
        for dx in (-0.36, 0.0, 0.36):
            fx = cx + int(r * dx)
            fy = cy + int(r * 0.52)
            fr = max(3, int(r * 0.09))
            draw.ellipse((fx - fr, fy - fr, fx + fr, fy + fr), fill=BLACK)


def _draw_cloud(draw, cx, cy, size, stroke, fill=WHITE):
    # Base cloud shape from 3 circles + bottom rect
    w = size
    h = int(size * 0.54)
    left = cx - w // 2
    right = cx + w // 2
    bottom = cy + h // 2

    r1 = int(h * 0.42)
    r2 = int(h * 0.54)
    r3 = int(h * 0.38)

    c1 = (left + r1, bottom - r1)
    c2 = (cx - int(w * 0.04), bottom - int(h * 0.52))
    c3 = (right - r3, bottom - r3)

    # Outer outline pass (slightly larger)
    for (x, y), rad in ((c1, r1), (c2, r2), (c3, r3)):
        draw.ellipse((x - rad - stroke, y - rad - stroke, x + rad + stroke, y + rad + stroke), fill=BLACK)
    draw.rectangle((c1[0], bottom - r1 * 2 - stroke, c3[0], bottom + stroke), fill=BLACK)

    # Inner fill pass
    for (x, y), rad in ((c1, r1), (c2, r2), (c3, r3)):
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=fill)
    draw.rectangle((c1[0], bottom - r1 * 2, c3[0], bottom), fill=fill)


def render(data, output_path):
    img = Image.new("L", (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(img)

    # Fonts
    f_city = load_font(56, bold=True)
    f_city_en = load_font(26, bold=False)
    f_date = load_font(28, bold=False)
    f_upd = load_font(24, bold=False)
    f_temp_big = load_font(176, bold=True)
    f_cond = load_font(44, bold=True)
    f_hl = load_font(28, bold=False)
    f_metric_lbl = load_font(24, bold=False)
    f_metric_val = load_font(38, bold=True)
    f_sec = load_font(30, bold=True)
    f_chart_val = load_font(24, bold=True)
    f_chart_lbl = load_font(22, bold=False)
    f_day = load_font(30, bold=True)
    f_day_cond = load_font(26, bold=False)
    f_day_temp = load_font(28, bold=True)
    f_footer = load_font(20, bold=False)

    margin = 56
    now = datetime.now(TZ)

    # --- 1. Header ---
    draw.text((margin, 44), CITY_ZH, fill=BLACK, font=f_city)
    city_bbox = draw.textbbox((margin, 44), CITY_ZH, font=f_city)
    draw.text((city_bbox[2] + 18, 68), CITY_EN, fill=MID, font=f_city_en)

    date_str = f"{now.year}年{now.month}月{now.day}日  {WEEKDAYS_ZH[now.weekday()]}"
    draw.text((margin, 118), date_str, fill=DARK, font=f_date)

    upd_str = f"更新于 {now.strftime('%H:%M')}"
    upd_bbox = draw.textbbox((0, 0), upd_str, font=f_upd)
    draw.text((WIDTH - margin - (upd_bbox[2] - upd_bbox[0]), 66), upd_str, fill=MID, font=f_upd)

    draw.line((margin, 168, WIDTH - margin, 168), fill=BLACK, width=3)

    # --- 2. Hero Current Weather ---
    cur = data["current"]
    cur_temp = round(cur["temperature_2m"])
    cur_feels = round(cur["apparent_temperature"])
    cur_hum = round(cur["relative_humidity_2m"])
    cur_wind = round(cur["wind_speed_10m"])
    cur_code = int(cur["weather_code"])
    cur_desc, cur_icon = WMO_DESC.get(cur_code, ("多云", "cloud"))

    daily = data["daily"]
    today_max = round(daily["temperature_2m_max"][0])
    today_min = round(daily["temperature_2m_min"][0])
    sunrise = daily["sunrise"][0].split("T")[1]
    sunset = daily["sunset"][0].split("T")[1]

    # Icon on left
    draw_weather_icon(draw, margin + 150, 340, 115, cur_icon, stroke=7)

    # Big temperature & condition on right
    temp_str = f"{cur_temp}°"
    draw.text((400, 198), temp_str, fill=BLACK, font=f_temp_big)
    temp_bbox = draw.textbbox((400, 198), temp_str, font=f_temp_big)

    right_col_x = max(720, temp_bbox[2] + 30)
    if right_col_x > 800:
        right_col_x = 740
    draw.text((right_col_x, 248), cur_desc, fill=BLACK, font=f_cond)
    draw.text((right_col_x, 316), f"最高 {today_max}°  /  最低 {today_min}°", fill=DARK, font=f_hl)

    # Rain probability badge for today
    today_rain = int(daily["precipitation_probability_max"][0] or 0)
    badge_text = f"今日降雨概率 {today_rain}%"
    b_box = draw.textbbox((0, 0), badge_text, font=f_upd)
    bw = (b_box[2] - b_box[0]) + 32
    bh = (b_box[3] - b_box[1]) + 18
    draw.rounded_rectangle((right_col_x, 368, right_col_x + bw, 368 + bh), radius=10, fill=BG_CARD, outline=DARK, width=2)
    draw.text((right_col_x + 16, 375), badge_text, fill=BLACK, font=f_upd)

    # --- 3. Metrics Strip (4 cards) ---
    cards_y = 492
    cards_h = 128
    gap = 18
    card_w = (WIDTH - 2 * margin - 3 * gap) // 4
    metrics = [
        ("体感温度", f"{cur_feels}°C"),
        ("相对湿度", f"{cur_hum}%"),
        ("当前风速", f"{cur_wind} km/h"),
        ("日出 / 日落", f"{sunrise} - {sunset}"),
    ]
    for i, (lbl, val) in enumerate(metrics):
        x0 = margin + i * (card_w + gap)
        x1 = x0 + card_w
        draw.rounded_rectangle((x0, cards_y, x1, cards_y + cards_h), radius=14, fill=BG_CARD, outline=LIGHT, width=2)
        draw.text((x0 + 20, cards_y + 18), lbl, fill=MID, font=f_metric_lbl)
        val_font = f_metric_val if len(val) <= 8 else load_font(28, bold=True)
        val_y = cards_y + (58 if len(val) <= 8 else 66)
        draw.text((x0 + 20, val_y), val, fill=BLACK, font=val_font)

    # --- 4. 24-Hour Temperature & Rain Trend Chart ---
    sec1_y = 656
    draw.text((margin, sec1_y), "未来 24 小时温度与降雨趋势", fill=BLACK, font=f_sec)
    draw.line((margin, sec1_y + 44, WIDTH - margin, sec1_y + 44), fill=LIGHT, width=2)

    hourly = data["hourly"]
    times = hourly["time"]
    temps = hourly["temperature_2m"]
    rains = hourly["precipitation_probability"]

    # Find current hour index
    now_prefix = now.strftime("%Y-%m-%dT%H")
    start_idx = 0
    for idx, t in enumerate(times):
        if t.startswith(now_prefix):
            start_idx = idx
            break

    # Take 8 points every 3 hours (24h span)
    pts = []
    for k in range(9):
        idx = min(start_idx + k * 3, len(times) - 1)
        hh = times[idx].split("T")[1][:5]
        pts.append((hh, temps[idx], rains[idx] or 0))

    chart_x0 = margin + 28
    chart_x1 = WIDTH - margin - 28
    chart_y0 = sec1_y + 92
    chart_y1 = sec1_y + 276
    chart_h = chart_y1 - chart_y0

    t_vals = [p[1] for p in pts]
    t_min = math.floor(min(t_vals)) - 2
    t_max = math.ceil(max(t_vals)) + 1
    if t_max == t_min:
        t_max += 2

    # Horizontal dotted baseline & grid
    for frac in (0.0, 0.5, 1.0):
        gy = int(chart_y0 + frac * chart_h)
        for gx in range(chart_x0, chart_x1, 12):
            draw.line((gx, gy, min(gx + 5, chart_x1), gy), fill=PALE, width=2)

    # Rain bars + Temperature curve
    coords = []
    step_x = (chart_x1 - chart_x0) / (len(pts) - 1)
    for i, (hh, tv, rv) in enumerate(pts):
        px = int(chart_x0 + i * step_x)
        py = int(chart_y1 - ((tv - t_min) / (t_max - t_min)) * chart_h)
        coords.append((px, py))

        # Rain probability bar at bottom
        if rv > 0:
            bar_h = int((rv / 100.0) * (chart_h * 0.28))
            draw.rectangle((px - 14, chart_y1 - bar_h, px + 14, chart_y1), fill=PALE, outline=LIGHT, width=1)

        # Time label below
        lbl = "现在" if i == 0 else hh
        lb = draw.textbbox((0, 0), lbl, font=f_chart_lbl)
        draw.text((px - (lb[2] - lb[0]) // 2, chart_y1 + 14), lbl, fill=DARK, font=f_chart_lbl)

        # Rain % label if >= 20%
        if rv >= 20:
            rlbl = f"{int(rv)}%"
            rb = draw.textbbox((0, 0), rlbl, font=f_footer)
            draw.text((px - (rb[2] - rb[0]) // 2, chart_y1 + 42), rlbl, fill=MID, font=f_footer)

    # Draw polyline
    for i in range(len(coords) - 1):
        draw.line((coords[i][0], coords[i][1], coords[i + 1][0], coords[i + 1][1]), fill=BLACK, width=5)

    # Draw points + temperature values above points
    for i, ((px, py), (_, tv, _)) in enumerate(zip(coords, pts)):
        draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill=WHITE, outline=BLACK, width=4)
        tlbl = f"{round(tv)}°"
        tb = draw.textbbox((0, 0), tlbl, font=f_chart_val)
        draw.text((px - (tb[2] - tb[0]) // 2, py - 38), tlbl, fill=BLACK, font=f_chart_val)

    # --- 5. 5-Day Forecast ---
    sec2_y = 1030
    draw.text((margin, sec2_y), "未来 5 日预报", fill=BLACK, font=f_sec)
    draw.line((margin, sec2_y + 44, WIDTH - margin, sec2_y + 44), fill=LIGHT, width=2)

    days_count = min(5, len(daily["time"]) - 1)
    week_min = min(daily["temperature_2m_min"][1 : 1 + days_count])
    week_max = max(daily["temperature_2m_max"][1 : 1 + days_count])
    if week_max == week_min:
        week_max += 1

    row_y = sec2_y + 58
    row_h = 56
    for d in range(1, 1 + days_count):
        dt = datetime.strptime(daily["time"][d], "%Y-%m-%d")
        day_name = "明天" if d == 1 else WEEKDAYS_SHORT[dt.weekday()]
        day_date = f"{dt.month}/{dt.day}"
        d_code = int(daily["weather_code"][d])
        d_desc, d_icon = WMO_DESC.get(d_code, ("多云", "cloud"))
        d_min = round(daily["temperature_2m_min"][d])
        d_max = round(daily["temperature_2m_max"][d])
        d_rain = int(daily["precipitation_probability_max"][d] or 0)

        cy = row_y + row_h // 2

        # Day name & date
        draw.text((margin, row_y + 8), f"{day_name}", fill=BLACK, font=f_day)
        draw.text((margin + 78, row_y + 12), day_date, fill=MID, font=f_day_cond)

        # Mini icon
        draw_weather_icon(draw, margin + 206, cy, 22, d_icon, stroke=3)

        # Condition + rain
        draw.text((margin + 252, row_y + 11), d_desc, fill=BLACK, font=f_day_cond)
        if d_rain >= 15:
            draw.text((margin + 412, row_y + 14), f"降雨 {d_rain}%", fill=MID, font=f_chart_lbl)

        # Min/Max bar
        bar_x0 = WIDTH - margin - 300
        bar_x1 = WIDTH - margin - 76
        draw.text((bar_x0 - 66, row_y + 10), f"{d_min}°", fill=DARK, font=f_day_temp)
        draw.text((bar_x1 + 18, row_y + 10), f"{d_max}°", fill=BLACK, font=f_day_temp)

        # Track background
        draw.rounded_rectangle((bar_x0, cy - 6, bar_x1, cy + 6), radius=6, fill=PALE)
        # Active range bar
        bx0 = int(bar_x0 + ((daily["temperature_2m_min"][d] - week_min) / (week_max - week_min)) * (bar_x1 - bar_x0))
        bx1 = int(bar_x0 + ((daily["temperature_2m_max"][d] - week_min) / (week_max - week_min)) * (bar_x1 - bar_x0))
        if bx1 - bx0 < 14:
            bx1 = min(bar_x1, bx0 + 14)
        draw.rounded_rectangle((bx0, cy - 6, bx1, cy + 6), radius=6, fill=DARK)

        # Subtle row divider
        if d < days_count:
            draw.line((margin, row_y + row_h, WIDTH - margin, row_y + row_h), fill=PALE, width=1)
        row_y += row_h + 4

    # --- 6. Footer ---
    draw.line((margin, HEIGHT - 54, WIDTH - margin, HEIGHT - 54), fill=LIGHT, width=1)
    footer_l = f"Kindle E-Ink Weather Dashboard · {CITY_ZH} ({LAT:.2f}°N, {LON:.2f}°E)"
    footer_r = "Open-Meteo"
    draw.text((margin, HEIGHT - 42), footer_l, fill=MID, font=f_footer)
    fr_box = draw.textbbox((0, 0), footer_r, font=f_footer)
    draw.text((WIDTH - margin - (fr_box[2] - fr_box[0]), HEIGHT - 42), footer_r, fill=MID, font=f_footer)

    # Save as 8-bit grayscale non-interlaced PNG (required by Kindle eips)
    img.convert("L").save(output_path, format="PNG", optimize=True)
    print(f"Rendered {output_path} ({WIDTH}x{HEIGHT}, 8-bit grayscale)")


def main():
    parser = argparse.ArgumentParser(description="Render Taipei Weather Dashboard PNG for Kindle")
    parser.add_argument("--output", "-o", default="dashboard.png", help="Output PNG path")
    args = parser.parse_args()

    data = fetch_weather()
    render(data, args.output)


if __name__ == "__main__":
    main()

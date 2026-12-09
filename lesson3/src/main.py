"""地域を選べる天気アプリ。

気象庁の天気予報 JSON を requests.get() で取得して表示します。
"""

import asyncio
import time
from dataclasses import dataclass
from datetime import datetime

import flet as ft
import requests

# 気象庁の予報区コード
AREA_CODES = {
    "東京": "130000",
    "札幌": "016000",
    "仙台": "040000",
    "名古屋": "230000",
    "大阪": "270000",
    "広島": "340000",
    "福岡": "400000",
    "那覇": "471000",
}

DEFAULT_REGION = "東京"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"


@dataclass(frozen=True)
class Weather:
    condition: str
    high: float | None
    low: float | None
    precipitation: int | None
    wind: str
    area_name: str
    reported_at: str
    is_sample: bool = False


SAMPLE_WEATHER: dict[str, Weather] = {
    "東京": Weather("雨 時々 くもり", 14.0, 7.0, 60, "北の風", "東京地方", "サンプル", True),
    "札幌": Weather("くもり 時々 雪", 1.0, -4.0, 40, "北西の風", "石狩地方", "サンプル", True),
    "仙台": Weather("雨 夜 くもり", 9.0, 2.0, 50, "北の風", "東部", "サンプル", True),
    "名古屋": Weather("くもり 所により 雨", 17.0, 10.0, 20, "北西の風", "西部", "サンプル", True),
    "大阪": Weather("雨 昼過ぎ から くもり", 16.0, 10.0, 60, "北の風", "大阪府", "サンプル", True),
    "広島": Weather("くもり 所により 雨", 17.0, 11.0, 30, "北の風", "南部", "サンプル", True),
    "福岡": Weather("雨 昼前 から くもり", 17.0, 13.0, 50, "北の風", "福岡地方", "サンプル", True),
    "那覇": Weather("くもり 昼過ぎ 一時 雨", 27.0, 22.0, 60, "東の風", "本島中南部", "サンプル", True),
}


def weather_style(condition: str) -> tuple[ft.IconData, tuple[str, str]]:
    """天気概況からアイコンと背景色を決める。"""
    primary = condition.split(" ", 1)[0]

    if "雷" in condition:
        return ft.Icons.THUNDERSTORM, ("#4B4E6D", "#7E73A8")
    if "雪" in primary:
        return ft.Icons.SNOWING, ("#5C7FA8", "#A6C6E4")
    if "雨" in primary:
        return ft.Icons.WATER_DROP, ("#3A6EA5", "#6C9BCF")
    if "くもり" in primary or "曇" in primary:
        return ft.Icons.CLOUD, ("#5F7D95", "#91A9BC")
    if "晴" in primary:
        return ft.Icons.WB_SUNNY, ("#1D7FE8", "#58B7FF")
    return ft.Icons.CLOUD_QUEUE, ("#4A90D9", "#80BFFF")


def fetch_weather(area_code: str) -> Weather:
    """気象庁の予報 JSON を取得して今日の天気を返す。"""
    # 連続アクセスを避ける
    time.sleep(1)

    url = FORECAST_URL.format(area_code)
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()[0]

    report_at = datetime.fromisoformat(data["reportDatetime"])
    today = report_at.date()
    series = data["timeSeries"]

    # 天気概況・風
    weather_area = series[0]["areas"][0]
    condition = " ".join(weather_area["weathers"][0].split())
    area_name = weather_area["area"]["name"]
    winds = weather_area.get("winds") or ["--"]
    wind = " ".join(winds[0].split()).split(" ")[0] or "--"

    # 今日の降水確率（最大値）
    today_pops = []
    for time_text, pop in zip(
        series[1]["timeDefines"], series[1]["areas"][0]["pops"]
    ):
        if pop and datetime.fromisoformat(time_text).date() == today:
            today_pops.append(int(pop))
    precipitation = max(today_pops) if today_pops else None

    # 今日の最高気温（9時）・最低気温（0時）
    high = None
    low = None
    for time_text, temp in zip(
        series[2]["timeDefines"], series[2]["areas"][0]["temps"]
    ):
        if not temp:
            continue
        observed = datetime.fromisoformat(time_text)
        if observed.date() != today:
            continue
        if observed.hour == 9:
            high = float(temp)
        elif observed.hour == 0:
            low = float(temp)

    return Weather(
        condition=condition,
        high=high,
        low=low,
        precipitation=precipitation,
        wind=wind,
        area_name=area_name,
        reported_at=report_at.strftime("%H:%M"),
    )


def main(page: ft.Page):
    page.title = "天気アプリ"
    page.bgcolor = "#EEF5FC"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed="#2F80ED")
    page.padding = ft.Padding.symmetric(vertical=24, horizontal=16)
    page.scroll = ft.ScrollMode.AUTO
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    white_soft = ft.Colors.with_opacity(0.78, ft.Colors.WHITE)

    region_text = ft.Text(
        DEFAULT_REGION,
        key="region-name",
        size=26,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.WHITE,
    )
    temperature_text = ft.Text(
        "",
        key="temperature",
        size=64,
        weight=ft.FontWeight.W_700,
        color=ft.Colors.WHITE,
    )
    condition_text = ft.Text(
        "",
        key="condition",
        size=16,
        weight=ft.FontWeight.W_600,
        color=ft.Colors.WHITE,
        max_lines=2,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    low_text = ft.Text("", size=13, color=white_soft)
    precipitation_text = ft.Text(
        "", size=15, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE
    )
    wind_text = ft.Text(
        "", size=15, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE
    )
    reported_text = ft.Text(
        "", size=15, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE
    )
    weather_icon = ft.Icon(ft.Icons.WB_SUNNY, size=62, color=ft.Colors.WHITE)

    def detail_tile(icon: ft.IconData, label: str, value: ft.Text) -> ft.Container:
        return ft.Container(
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.16, ft.Colors.WHITE),
            border_radius=ft.BorderRadius.all(16),
            padding=ft.Padding.symmetric(vertical=10, horizontal=8),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(icon, size=15, color=white_soft),
                            ft.Text(label, size=11, color=white_soft),
                        ],
                        spacing=4,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    value,
                ],
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    weather_card = ft.Container(
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#1D7FE8", "#58B7FF"],
        ),
        border_radius=ft.BorderRadius.all(26),
        padding=ft.Padding.symmetric(vertical=24, horizontal=22),
        shadow=ft.BoxShadow(
            blur_radius=24,
            spread_radius=0,
            color=ft.Colors.with_opacity(0.25, "#1D7FE8"),
            offset=ft.Offset(0, 10),
        ),
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.LOCATION_ON, size=20, color=white_soft),
                        region_text,
                        ft.Container(expand=True),
                        ft.Text("今日の天気", size=12, color=white_soft),
                    ],
                    spacing=4,
                ),
                ft.Container(height=14),
                ft.Row(
                    [
                        weather_icon,
                        ft.Column(
                            [
                                ft.Text("日中の最高気温", size=11, color=white_soft),
                                temperature_text,
                                condition_text,
                                low_text,
                            ],
                            spacing=2,
                            expand=True,
                        ),
                    ],
                    spacing=16,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=18),
                ft.Row(
                    [
                        detail_tile(
                            ft.Icons.UMBRELLA, "降水確率", precipitation_text
                        ),
                        detail_tile(ft.Icons.AIR, "風向", wind_text),
                        detail_tile(
                            ft.Icons.SCHEDULE, "発表", reported_text
                        ),
                    ],
                    spacing=8,
                ),
            ],
            spacing=0,
        ),
    )

    source_text = ft.Text("", size=11, color="#6B8299", text_align=ft.TextAlign.CENTER)
    loading_ring = ft.ProgressRing(
        width=14, height=14, stroke_width=2, color="#2F80ED", visible=False
    )

    def show_weather(region_name: str, weather: Weather):
        icon, colors = weather_style(weather.condition)
        region_text.value = region_name
        temperature_text.value = (
            f"{round(weather.high)}°" if weather.high is not None else "--"
        )
        condition_text.value = weather.condition
        low_text.value = (
            f"朝の最低 {round(weather.low)}°"
            if weather.low is not None
            else "朝の最低 --"
        )
        precipitation_text.value = (
            f"{weather.precipitation}%" if weather.precipitation is not None else "--"
        )
        wind_text.value = weather.wind or "--"
        reported_text.value = weather.reported_at
        weather_icon.icon = icon
        weather_card.gradient = ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=list(colors),
        )
        source_text.value = (
            "サンプルデータを表示中（通信できませんでした）"
            if weather.is_sample
            else f"{weather.area_name} ・ {weather.reported_at} 発表 ・ 気象庁"
        )

    async def load_weather(region_name: str):
        loading_ring.visible = True
        page.update()
        try:
            weather = await asyncio.to_thread(
                fetch_weather, AREA_CODES[region_name]
            )
        except Exception:
            weather = SAMPLE_WEATHER[region_name]
        # 取得中に別の地域へ切り替えられたら、古い結果は捨てる
        if dropdown.value != region_name:
            return
        show_weather(region_name, weather)
        loading_ring.visible = False
        page.update()

    def on_region_change(e: ft.Event[ft.Dropdown]):
        region_name = dropdown.value
        if region_name not in AREA_CODES:
            return
        # 待たせないように、まずサンプルデータへ切り替えてから取得する
        show_weather(region_name, SAMPLE_WEATHER[region_name])
        page.update()
        page.run_task(load_weather, region_name)

    dropdown = ft.Dropdown(
        key="region-dropdown",
        label="地域",
        value=DEFAULT_REGION,
        options=[
            ft.DropdownOption(key=name, text=name) for name in AREA_CODES
        ],
        leading_icon=ft.Icons.LOCATION_ON,
        on_select=on_region_change,
        filled=True,
        fill_color=ft.Colors.WHITE,
        border=ft.OutlineInputBorder(border_radius=ft.BorderRadius.all(14)),
        text_size=16,
    )

    header = ft.Row(
        [
            ft.Container(
                width=46,
                height=46,
                bgcolor="#2F80ED",
                border_radius=ft.BorderRadius.all(14),
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(ft.Icons.WB_SUNNY, size=26, color=ft.Colors.WHITE),
            ),
            ft.Column(
                [
                    ft.Text(
                        "天気アプリ",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color="#17324D",
                    ),
                    ft.Text(
                        "地域を選んで気象庁の予報をチェック",
                        size=12,
                        color="#6B8299",
                    ),
                ],
                spacing=2,
            ),
        ],
        spacing=12,
    )

    page.add(
        ft.ResponsiveRow(
            [
                ft.Container(
                    col={"xs": 12, "sm": 10, "md": 8, "lg": 6, "xl": 5},
                    content=ft.Column(
                        [
                            header,
                            dropdown,
                            weather_card,
                            ft.Row(
                                [loading_ring, source_text],
                                spacing=6,
                                alignment=ft.MainAxisAlignment.CENTER,
                            ),
                        ],
                        spacing=18,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )
    )

    show_weather(DEFAULT_REGION, SAMPLE_WEATHER[DEFAULT_REGION])
    page.update()
    page.run_task(load_weather, DEFAULT_REGION)


if __name__ == "__main__":
    ft.run(main)

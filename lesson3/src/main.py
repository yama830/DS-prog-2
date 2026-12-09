"""地域を選べる天気アプリ。

気象庁が公開しているエリア定義・天気予報・アメダス観測データを
requests で取得して表示します。連続アクセスを避けるため、リクエストの
間には time.sleep() を入れています。
"""

import asyncio
import threading
import time
from dataclasses import dataclass
from datetime import datetime

import flet as ft
import requests

JMA_AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
JMA_FORECAST_URL = (
    "https://www.jma.go.jp/bosai/forecast/data/forecast/{area_code}.json"
)


# 気象庁のサーバーに負荷をかけないためのリクエスト間隔（秒）
REQUEST_INTERVAL = 0.4
# area.json を再取得するまでの間隔（秒）
AREA_CACHE_SECONDS = 6 * 60 * 60


@ft.control
class Region:
    name: str
    area_code: str


# 気象庁の予報区（offices）のコード
REGIONS: dict[str, Region] = {
    region.name: region
    for region in [
        Region("東京", "130000"),
        Region("札幌", "016000"),
        Region("仙台", "040000"),
        Region("名古屋", "230000"),
        Region("大阪", "270000"),
        Region("広島", "340000"),
        Region("福岡", "400000"),
        Region("那覇", "471000"),
    ]
}

DEFAULT_REGION = "東京"


@ft.control
class Weather:
    condition: str
    temperature: float | None
    humidity: float | None
    wind_speed: float | None
    high: float | None
    low: float | None
    precipitation: int | None
    observed_at: str
    area_name: str
    office_name: str
    is_sample: bool = False
    temperature_is_forecast: bool = False


SAMPLE_WEATHER: dict[str, Weather] = {
    "東京": Weather(
        "雨 時々 くもり", 11.0, 95, 2.4, 15.0, 7.0, 60, "サンプル", "東京地方", "東京都", True
    ),
    "札幌": Weather(
        "くもり 時々 雪", -0.1, 72, 5.1, 1.0, -4.0, 40, "サンプル", "石狩地方", "石狩・空知・後志地方", True
    ),
    "仙台": Weather(
        "雨 夜 くもり", 7.3, 76, 4.1, 9.0, 2.0, 50, "サンプル", "東部", "宮城県", True
    ),
    "名古屋": Weather(
        "くもり 所により 朝 まで 雨", 16.1, 74, 3.0, 17.0, 10.0, 20, "サンプル", "西部", "愛知県", True
    ),
    "大阪": Weather(
        "雨 昼過ぎ から くもり", 15.3, 78, 2.3, 16.0, 10.0, 60, "サンプル", "大阪府", "大阪府", True
    ),
    "広島": Weather(
        "くもり 所により 雨", 17.0, 70, 3.0, 17.0, 11.0, 30, "サンプル", "南部", "広島県", True
    ),
    "福岡": Weather(
        "雨 昼前 から くもり", 16.2, 84, 3.3, 17.0, 13.0, 50, "サンプル", "福岡地方", "福岡県", True
    ),
    "那覇": Weather(
        "くもり 昼過ぎ 一時 雨", 25.5, 80, 4.0, 27.0, 22.0, 60, "サンプル", "本島中南部", "沖縄本島地方", True
    ),
}


@dataclass(frozen=True)
class WeatherStyle:
    icon: ft.IconData
    colors: tuple[str, str]


def weather_style(condition: str) -> WeatherStyle:
    """気象庁の天気概況からアイコンと背景色を決める。"""
    primary = condition.split(" ", 1)[0]

    if "雷" in condition:
        return WeatherStyle(ft.Icons.THUNDERSTORM, ("#4B4E6D", "#7E73A8"))
    if "雪" in primary:
        return WeatherStyle(ft.Icons.SNOWING, ("#5C7FA8", "#A6C6E4"))
    if "雨" in primary:
        return WeatherStyle(ft.Icons.WATER_DROP, ("#3A6EA5", "#6C9BCF"))
    if "くもり" in primary or "曇" in primary:
        return WeatherStyle(ft.Icons.CLOUD, ("#5F7D95", "#91A9BC"))
    if "晴" in primary:
        return WeatherStyle(ft.Icons.WB_SUNNY, ("#1D7FE8", "#58B7FF"))
    return WeatherStyle(ft.Icons.CLOUD_QUEUE, ("#4A90D9", "#80BFFF"))


_session = requests.Session()
_session.headers.update({"User-Agent": "flet-weather-lesson3/0.1"})

_request_lock = threading.Lock()
_last_request_at = 0.0

_area_names: dict[str, str] = {}
_area_names_at = 0.0
_area_lock = threading.Lock()


def jma_get(url: str) -> requests.Response:
    """気象庁へ一定間隔でリクエストする。"""
    global _last_request_at

    with _request_lock:
        elapsed = time.monotonic() - _last_request_at
        if elapsed < REQUEST_INTERVAL:
            time.sleep(REQUEST_INTERVAL - elapsed)
        response = _session.get(url, timeout=10)
        _last_request_at = time.monotonic()

    response.raise_for_status()
    return response


def load_area_names() -> dict[str, str]:
    """area.json から予報区コードと地域名の対応を取得する（キャッシュ付き）。"""
    global _area_names, _area_names_at

    if _area_names and time.time() - _area_names_at < AREA_CACHE_SECONDS:
        return _area_names

    with _area_lock:
        if _area_names and time.time() - _area_names_at < AREA_CACHE_SECONDS:
            return _area_names
        try:
            payload = jma_get(JMA_AREA_URL).json()
            offices = payload.get("offices", {})
            _area_names = {
                code: info.get("name", code) for code, info in offices.items()
            }
            _area_names_at = time.time()
        except Exception:
            # area.json が取れなくても予報自体は表示できるようにする
            return _area_names

    return _area_names


def _series_with(series: list[dict], key: str) -> dict | None:
    for item in series:
        areas = item.get("areas") or []
        if areas and key in areas[0]:
            return item
    return None


def _forecast_values(series: dict | None, key: str, today) -> list[tuple[datetime, float]]:
    if not series:
        return []
    areas = series.get("areas") or []
    if not areas:
        return []

    values: list[tuple[datetime, float]] = []
    for raw_time, raw_value in zip(
        series.get("timeDefines", []), areas[0].get(key, [])
    ):
        if raw_value in ("", None):
            continue
        try:
            observed = datetime.fromisoformat(raw_time)
            value = float(raw_value)
        except (TypeError, ValueError):
            continue
        if observed.date() == today:
            values.append((observed, value))
    return values


def _today_temperatures(series: dict | None, today) -> tuple[float | None, float | None]:
    """timeDefines の時刻を見て、今日の日中最高・朝の最低を取り出す。"""
    high: float | None = None
    low: float | None = None
    for observed, value in _forecast_values(series, "temps", today):
        if observed.hour == 9:
            high = value
        elif observed.hour == 0:
            low = value
    return high, low


def _observation_value(raw) -> float | None:
    if not isinstance(raw, list) or not raw or raw[0] is None:
        return None
    try:
        return float(raw[0])
    except (TypeError, ValueError):
        return None


def _fetch_current_observation(station_code: str) -> dict:
    """アメダスの最新観測値（気温・湿度・風速）を取得する。"""
    if not station_code:
        return {}
    try:
        observed_at = datetime.fromisoformat(jma_get(JMA_AMEDAS_TIME_URL).text.strip())
        stamp = observed_at.strftime("%Y%m%d%H%M%S")
        observations = jma_get(JMA_AMEDAS_MAP_URL.format(stamp=stamp)).json()
        station = observations.get(station_code) or {}
        return {
            "temperature": _observation_value(station.get("temp")),
            "humidity": _observation_value(station.get("humidity")),
            "wind_speed": _observation_value(station.get("wind")),
            "observed_at": observed_at.strftime("%H:%M 観測"),
        }
    except Exception:
        return {}


def fetch_weather(region: Region) -> Weather:
    """気象庁の予報 JSON とアメダス観測データから天気を組み立てる。"""
    area_names = load_area_names()
    office_name = area_names.get(region.area_code, region.name)

    payload = jma_get(
        JMA_FORECAST_URL.format(area_code=region.area_code)
    ).json()
    if not isinstance(payload, list) or not payload:
        raise ValueError("天気予報データが空です")

    latest = payload[0]
    report_at = datetime.fromisoformat(latest["reportDatetime"])
    today = report_at.date()
    series = latest.get("timeSeries", [])

    weather_series = _series_with(series, "weathers")
    if weather_series is None:
        raise ValueError("天気概況が見つかりません")
    weather_area = weather_series["areas"][0]
    weathers = weather_area.get("weathers") or ["不明"]
    weather_text = " ".join(weathers[0].split())
    area_name = weather_area.get("area", {}).get("name", office_name)

    pops_series = _series_with(series, "pops")
    pops = [value for _, value in _forecast_values(pops_series, "pops", today)]
    precipitation = int(max(pops)) if pops else None

    temps_series = _series_with(series, "temps")
    high, low = _today_temperatures(temps_series, today)

    station_code = ""
    if temps_series:
        areas = temps_series.get("areas") or []
        if areas:
            station_code = areas[0].get("area", {}).get("code", "")

    current = _fetch_current_observation(station_code)
    temperature = current.get("temperature")
    temperature_is_forecast = False
    if temperature is None and high is not None:
        # 観測値が欠測している場合は予想最高気温を表示する
        temperature = high
        temperature_is_forecast = True

    return Weather(
        condition=weather_text,
        temperature=temperature,
        humidity=current.get("humidity"),
        wind_speed=current.get("wind_speed"),
        high=high,
        low=low,
        precipitation=precipitation,
        observed_at=current.get("observed_at") or f"{report_at:%H:%M} 発表",
        area_name=area_name,
        office_name=office_name,
        temperature_is_forecast=temperature_is_forecast,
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
    office_text = ft.Text("", size=11, color=white_soft)
    temperature_caption = ft.Text("現在の気温", size=11, color=white_soft)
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
    high_low_text = ft.Text("", size=13, color=white_soft)
    humidity_text = ft.Text(
        "", size=15, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE
    )
    wind_text = ft.Text(
        "", size=15, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE
    )
    precipitation_text = ft.Text(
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
                        office_text,
                    ],
                    spacing=4,
                ),
                ft.Container(height=14),
                ft.Row(
                    [
                        weather_icon,
                        ft.Column(
                            [
                                temperature_caption,
                                temperature_text,
                                condition_text,
                                high_low_text,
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
                        detail_tile(ft.Icons.WATER_DROP, "湿度", humidity_text),
                        detail_tile(ft.Icons.AIR, "風速", wind_text),
                        detail_tile(
                            ft.Icons.UMBRELLA, "降水確率", precipitation_text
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

    def format_temperature(value: float | None) -> str:
        return f"{round(value)}°" if value is not None else "--"

    def show_weather(region_name: str, weather: Weather):
        style = weather_style(weather.condition)
        region_text.value = region_name
        office_text.value = weather.office_name
        temperature_caption.value = (
            "予想最高気温" if weather.temperature_is_forecast else "現在の気温"
        )
        temperature_text.value = format_temperature(weather.temperature)
        condition_text.value = weather.condition
        high_low_text.value = " / ".join(
            part
            for part in [
                f"最高 {round(weather.high)}°" if weather.high is not None else "",
                f"最低 {round(weather.low)}°" if weather.low is not None else "",
            ]
            if part
        )
        humidity_text.value = (
            f"{round(weather.humidity)}%" if weather.humidity is not None else "--"
        )
        wind_text.value = (
            f"{weather.wind_speed:.1f} m/s"
            if weather.wind_speed is not None
            else "--"
        )
        precipitation_text.value = (
            f"{weather.precipitation}%" if weather.precipitation is not None else "--"
        )
        weather_icon.icon = style.icon
        weather_card.gradient = ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=list(style.colors),
        )
        source_text.value = (
            "サンプルデータを表示中（通信できませんでした）"
            if weather.is_sample
            else f"{weather.area_name} ・ {weather.observed_at} ・ 気象庁"
        )

    async def load_weather(region: Region):
        loading_ring.visible = True
        page.update()
        try:
            weather = await asyncio.to_thread(fetch_weather, region)
        except Exception:
            weather = SAMPLE_WEATHER[region.name]
        # 取得中に別の地域へ切り替えられたら、古い結果は捨てる
        if dropdown.value != region.name:
            return
        show_weather(region.name, weather)
        loading_ring.visible = False
        page.update()

    def on_region_change(e: ft.Event[ft.Dropdown]):
        region = REGIONS.get(dropdown.value or "")
        if region is None:
            return
        # 待たせないように、まずサンプルデータへ切り替えてから取得する
        show_weather(region.name, SAMPLE_WEATHER[region.name])
        page.update()
        page.run_task(load_weather, region)

    dropdown = ft.Dropdown(
        key="region-dropdown",
        label="地域",
        value=DEFAULT_REGION,
        options=[ft.DropdownOption(key=name, text=name) for name in REGIONS],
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
    page.run_task(load_weather, REGIONS[DEFAULT_REGION])


if __name__ == "__main__":
    ft.run(main)

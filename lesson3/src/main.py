"""地域を選べる週間天気アプリ。

気象庁のエリア定義 JSON（area.json）から都道府県と地域を選び、
天気予報 JSON から今日の天気と7日間の週間天気を表示します。
"""

import time
from dataclasses import dataclass
from datetime import date, datetime

import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"

# 予報 JSON のパスだけ別コードになる予報区
FORECAST_PATH_CODES = {
    "014030": "014100",  # 十勝地方
    "460040": "460100",  # 奄美地方
}
DEFAULT_AREA = "130010"

# エリア定義が取得できないときに使う予報区
# office_code: (都道府県名, 地域コード, 地域名)
FALLBACK_REGIONS = {
    "016000": ("石狩・空知・後志地方", "016010", "石狩地方"),
    "040000": ("宮城県", "040010", "東部"),
    "130000": ("東京都", "130010", "東京地方"),
    "230000": ("愛知県", "230010", "西部"),
    "270000": ("大阪府", "270000", "大阪府"),
    "340000": ("広島県", "340010", "南部"),
    "400000": ("福岡県", "400010", "福岡地方"),
    "471000": ("沖縄本島地方", "471010", "本島中南部"),
}

# 気象庁の天気コードと天気概況の対応
WEATHER_LABELS = {
    "100": "晴れ", "101": "晴れ時々くもり", "102": "晴れ一時雨", "103": "晴れ時々雨", "104": "晴れ一時雪",
    "105": "晴れ時々雪", "106": "晴れ一時雨か雪", "107": "晴れ時々雨か雪", "108": "晴れ一時雨か雷雨", "110": "晴れ後時々くもり",
    "111": "晴れ後くもり", "112": "晴れ後一時雨", "113": "晴れ後時々雨", "114": "晴れ後雨", "115": "晴れ後一時雪",
    "116": "晴れ後時々雪", "117": "晴れ後雪", "118": "晴れ後雨か雪", "119": "晴れ後雨か雷雨", "120": "晴れ朝夕一時雨",
    "121": "晴れ朝の内一時雨", "122": "晴れ夕方一時雨", "123": "晴れ山沿い雷雨", "124": "晴れ山沿い雪", "125": "晴れ午後は雷雨",
    "126": "晴れ昼頃から雨", "127": "晴れ夕方から雨", "128": "晴れ夜は雨", "130": "朝の内霧後晴", "131": "晴れ明け方霧",
    "132": "晴れ朝夕くもり", "140": "晴れ時々雨で雷を伴う", "160": "晴れ一時雪か雨", "170": "晴れ時々雪か雨", "181": "晴れ後雪か雨",
    "200": "くもり", "201": "くもり時々晴れ", "202": "くもり一時雨", "203": "くもり時々雨", "204": "くもり一時雪",
    "205": "くもり時々雪", "206": "くもり一時雨か雪", "207": "くもり時々雨か雪", "208": "くもり一時雨か雷雨", "209": "霧",
    "210": "くもり後時々晴れ", "211": "くもり後晴れ", "212": "くもり後一時雨", "213": "くもり後時々雨", "214": "くもり後雨",
    "215": "くもり後一時雪", "216": "くもり後時々雪", "217": "くもり後雪", "218": "くもり後雨か雪", "219": "くもり後雨か雷雨",
    "220": "くもり朝夕一時雨", "221": "くもり朝の内一時雨", "222": "くもり夕方一時雨", "223": "くもり日中時々晴れ", "224": "くもり昼頃から雨",
    "225": "くもり夕方から雨", "226": "くもり夜は雨", "228": "くもり昼頃から雪", "229": "くもり夕方から雪", "230": "くもり夜は雪",
    "231": "くもり海上海岸は霧か霧雨", "240": "くもり時々雨で雷を伴う", "250": "くもり時々雪で雷を伴う", "260": "くもり一時雪か雨", "270": "くもり時々雪か雨",
    "281": "くもり後雪か雨", "300": "雨", "301": "雨時々晴れ", "302": "雨時々止む", "303": "雨時々雪",
    "304": "雨か雪", "306": "大雨", "308": "雨で暴風を伴う", "309": "雨一時雪", "311": "雨後晴れ",
    "313": "雨後くもり", "314": "雨後時々雪", "315": "雨後雪", "316": "雨か雪後晴れ", "317": "雨か雪後くもり",
    "320": "朝の内雨後晴れ", "321": "朝の内雨後くもり", "322": "雨朝晩一時雪", "323": "雨昼頃から晴れ", "324": "雨夕方から晴れ",
    "325": "雨夜は晴れ", "326": "雨夕方から雪", "327": "雨夜は雪", "328": "雨一時強く降る", "329": "雨一時みぞれ",
    "340": "雪か雨", "350": "雨で雷を伴う", "361": "雪か雨後晴れ", "371": "雪か雨後くもり", "400": "雪",
    "401": "雪時々晴れ", "402": "雪時々止む", "403": "雪時々雨", "405": "大雪", "406": "風雪強い",
    "407": "暴風雪", "409": "雪一時雨", "411": "雪後晴れ", "413": "雪後くもり", "414": "雪後雨",
    "420": "朝の内雪後晴れ", "421": "朝の内雪後くもり", "422": "雪昼頃から雨", "423": "雪夕方から雨", "425": "雪一時強く降る",
    "426": "雪後みぞれ", "427": "雪一時みぞれ", "450": "雪で雷を伴う",
}


@dataclass(frozen=True)
class DayForecast:
    date: date
    weekday: str
    weather: str
    precipitation: int | None
    high: float | None
    low: float | None


@dataclass(frozen=True)
class Forecast:
    area_name: str
    reported_at: str
    days: list[DayForecast]


def icon_for_weather(weather: str) -> ft.IconData:
    """天気概況からアイコンを決める。"""
    if "雷" in weather:
        return ft.Icons.THUNDERSTORM
    first = weather[:1]
    if first == "晴":
        return ft.Icons.WB_SUNNY
    if first == "雨":
        return ft.Icons.WATER_DROP
    if first == "雪":
        return ft.Icons.SNOWING
    if first in ("く", "曇", "霧"):
        return ft.Icons.CLOUD
    return ft.Icons.CLOUD_QUEUE


def color_for_weather(weather: str) -> str:
    """天気概況からアイコンの色を決める。"""
    if "雷" in weather:
        return "#7E73A8"
    first = weather[:1]
    if first == "晴":
        return "#F5A623"
    if first == "雨":
        return "#3A6EA5"
    if first == "雪":
        return "#5C7FA8"
    return "#7A8FA6"


def load_area_data() -> tuple[dict, dict]:
    """area.json から都道府県（offices）と地域（class10s）を取得する。"""
    try:
        payload = requests.get(AREA_URL, timeout=10).json()
        offices = payload.get("offices") or {}
        class10s = payload.get("class10s") or {}
        if offices and class10s:
            return offices, class10s
    except Exception:
        pass

    offices: dict = {}
    class10s: dict = {}
    for office_code, (office_name, area_code, area_name) in FALLBACK_REGIONS.items():
        offices[office_code] = {"name": office_name, "children": [area_code]}
        class10s[area_code] = {"name": area_name}
    return offices, class10s


def pick_area(series: dict | None, area_code: str) -> tuple[int, dict | None]:
    """timeSeries から地域コードに合うエリアを探す。見つからなければ先頭を使う。"""
    areas = (series or {}).get("areas") or []
    for index, area in enumerate(areas):
        if area.get("area", {}).get("code") == area_code:
            return index, area
    if areas:
        return 0, areas[0]
    return -1, None


def to_number(raw) -> float | None:
    if raw in ("", None):
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def fetch_forecast(office_code: str, area_code: str) -> Forecast:
    """気象庁の予報 JSON から週間天気を組み立てる。"""
    # 連続アクセスを避ける
    time.sleep(1)

    path_code = FORECAST_PATH_CODES.get(office_code, office_code)
    response = requests.get(FORECAST_URL.format(path_code), timeout=10)
    response.raise_for_status()
    blocks = response.json()
    if len(blocks) < 2:
        raise ValueError("週間天気のデータがありません")

    short, weekly = blocks[0], blocks[1]
    report_at = datetime.fromisoformat(short["reportDatetime"])
    short_series = short.get("timeSeries") or []

    # --- 週間天気を補完するための短期予報 ---
    index, weather_area = pick_area(
        short_series[0] if short_series else None, area_code
    )
    if weather_area is None:
        raise ValueError("天気概況が見つかりません")

    area_name = weather_area.get("area", {}).get("name", area_code)

    short_weather_by_date: dict[date, str] = {}
    for raw_time, raw_weather in zip(
        (short_series[0] if short_series else {}).get("timeDefines") or [],
        weather_area.get("weathers") or [],
    ):
        if raw_weather:
            short_weather_by_date[datetime.fromisoformat(raw_time).date()] = " ".join(
                raw_weather.split()
            )

    short_pops_by_date: dict[date, int] = {}
    if len(short_series) > 1:
        _, pops_area = pick_area(short_series[1], area_code)
        for raw_time, pop in zip(
            short_series[1].get("timeDefines") or [],
            (pops_area or {}).get("pops") or [],
        ):
            if not pop:
                continue
            observed = datetime.fromisoformat(raw_time).date()
            value = int(pop)
            short_pops_by_date[observed] = max(
                short_pops_by_date.get(observed, value), value
            )

    short_high_by_date: dict[date, float] = {}
    short_low_by_date: dict[date, float] = {}
    if len(short_series) > 2:
        temp_areas = short_series[2].get("areas") or []
        temp_area = (
            temp_areas[index]
            if 0 <= index < len(temp_areas)
            else (temp_areas[0] if temp_areas else None)
        )
        for raw_time, temp in zip(
            short_series[2].get("timeDefines") or [],
            (temp_area or {}).get("temps") or [],
        ):
            value = to_number(temp)
            if value is None:
                continue
            observed = datetime.fromisoformat(raw_time)
            if observed.hour == 9:
                short_high_by_date[observed.date()] = value
            elif observed.hour == 0:
                short_low_by_date[observed.date()] = value

    # --- 週間天気 ---
    weekly_series = weekly.get("timeSeries") or []
    week_weather_series = weekly_series[0] if weekly_series else None
    week_index, week_area = pick_area(week_weather_series, area_code)
    week_times = (week_weather_series or {}).get("timeDefines") or []

    week_temp_series = weekly_series[1] if len(weekly_series) > 1 else None
    week_temp_areas = (week_temp_series or {}).get("areas") or []
    week_temp_area = (
        week_temp_areas[week_index]
        if 0 <= week_index < len(week_temp_areas)
        else (week_temp_areas[0] if week_temp_areas else None)
    )

    codes = (week_area or {}).get("weatherCodes") or []
    week_pops = (week_area or {}).get("pops") or []
    week_highs = (week_temp_area or {}).get("tempsMax") or []
    week_lows = (week_temp_area or {}).get("tempsMin") or []

    days: list[DayForecast] = []
    for i, raw_time in enumerate(week_times):
        day = datetime.fromisoformat(raw_time).date()
        code = codes[i] if i < len(codes) else ""
        weather = WEATHER_LABELS.get(code)
        if weather is None:
            weather = short_weather_by_date.get(day, "—")

        day_precipitation = (
            int(week_pops[i])
            if i < len(week_pops) and week_pops[i] not in ("", None)
            else short_pops_by_date.get(day)
        )
        day_high = to_number(week_highs[i]) if i < len(week_highs) else None
        if day_high is None:
            day_high = short_high_by_date.get(day)
        day_low = to_number(week_lows[i]) if i < len(week_lows) else None
        if day_low is None:
            day_low = short_low_by_date.get(day)

        days.append(
            DayForecast(
                date=day,
                weekday="月火水木金土日"[day.weekday()],
                weather=weather,
                precipitation=day_precipitation,
                high=day_high,
                low=day_low,
            )
        )

    return Forecast(
        area_name=area_name,
        reported_at=report_at.strftime("%H:%M"),
        days=days,
    )


def main(page: ft.Page):
    page.title = "週間天気アプリ"
    page.bgcolor = "#EEF5FC"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed="#2F80ED")
    page.padding = ft.Padding.symmetric(vertical=24, horizontal=16)
    page.scroll = ft.ScrollMode.AUTO
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    offices, class10s = load_area_data()

    # 北海道・鹿児島県・沖縄県は気象庁の予報区が複数に分かれているため、
    # 都道府県として1つにまとめる。
    special_groups = {
        "北海道": [
            code for code, info in offices.items() if info.get("parent") == "010100"
        ],
        "鹿児島県": [code for code in ("460100", "460040") if code in offices],
        "沖縄県": [
            code for code, info in offices.items() if info.get("parent") == "011100"
        ],
    }
    grouped_codes = {code for codes in special_groups.values() for code in codes}

    prefectures: list[tuple[str, list[str]]] = []
    for code, info in offices.items():
        if code in grouped_codes:
            name = next(
                (
                    name
                    for name, codes in special_groups.items()
                    if code in codes
                ),
                None,
            )
            if name and all(existing != name for existing, _ in prefectures):
                prefectures.append((name, special_groups[name]))
        else:
            prefectures.append((info.get("name", code), [code]))

    def area_options(
        office_codes: list[str],
    ) -> tuple[list[ft.DropdownOption], dict[str, tuple[str, str]]]:
        options: list[ft.DropdownOption] = []
        index: dict[str, tuple[str, str]] = {}
        for office_code in office_codes:
            children = offices.get(office_code, {}).get("children") or [
                office_code
            ]
            for class10_code in children:
                if class10_code not in class10s:
                    continue
                key = f"{office_code}:{class10_code}"
                options.append(
                    ft.DropdownOption(
                        key=key,
                        text=class10s[class10_code].get("name", class10_code),
                    )
                )
                index[key] = (office_code, class10_code)
        return options, index

    prefecture_names = [name for name, _ in prefectures]
    initial_prefecture = (
        "東京都" if "東京都" in prefecture_names else prefectures[0][0]
    )
    initial_areas, area_index = area_options(dict(prefectures)[initial_prefecture])
    initial_area = next(
        (
            option.key
            for option in initial_areas
            if option.key.endswith(f":{DEFAULT_AREA}")
        ),
        initial_areas[0].key if initial_areas else None,
    )

    area_text = ft.Text(
        "",
        key="region-name",
        size=26,
        weight=ft.FontWeight.BOLD,
        color="#17324D",
    )
    prefecture_text = ft.Text("", size=12, color="#6B8299")
    reported_text = ft.Text("", size=12, color="#6B8299")
    weekly_row = ft.Row(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

    def day_card(day: DayForecast) -> ft.Container:
        if day.weekday == "土":
            weekday_color = "#2F80ED"
        elif day.weekday == "日":
            weekday_color = "#E4572E"
        else:
            weekday_color = "#17324D"

        return ft.Container(
            width=112,
            height=186,
            bgcolor="#F3F8FE",
            border_radius=ft.BorderRadius.all(16),
            padding=ft.Padding.symmetric(vertical=12, horizontal=8),
            content=ft.Column(
                [
                    ft.Text(
                        f"{day.date.month}/{day.date.day}",
                        size=12,
                        color="#6B8299",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        day.weekday,
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=weekday_color,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Icon(
                        icon_for_weather(day.weather),
                        size=32,
                        color=color_for_weather(day.weather),
                    ),
                    ft.Text(
                        day.weather,
                        size=11,
                        height=30,
                        color="#17324D",
                        width=96,
                        max_lines=2,
                        text_align=ft.TextAlign.CENTER,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Row(
                        [
                            ft.Icon(
                                ft.Icons.UMBRELLA, size=12, color="#2F80ED"
                            ),
                            ft.Text(
                                (
                                    f"{day.precipitation}%"
                                    if day.precipitation is not None
                                    else "--"
                                ),
                                size=12,
                                color="#2F80ED",
                            ),
                        ],
                        spacing=2,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Row(
                        [
                            ft.Text(
                                (
                                    f"{round(day.high)}°"
                                    if day.high is not None
                                    else "--"
                                ),
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color="#E4572E",
                            ),
                            ft.Text("/", size=12, color="#9AAFC2"),
                            ft.Text(
                                (
                                    f"{round(day.low)}°"
                                    if day.low is not None
                                    else "--"
                                ),
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color="#2F80ED",
                            ),
                        ],
                        spacing=3,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    weekly_card = ft.Container(
        bgcolor=ft.Colors.WHITE,
        border_radius=ft.BorderRadius.all(26),
        padding=ft.Padding.symmetric(vertical=20, horizontal=20),
        shadow=ft.BoxShadow(
            blur_radius=26,
            spread_radius=0,
            color=ft.Colors.with_opacity(0.16, "#17324D"),
            offset=ft.Offset(0, 10),
        ),
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Icon(
                                            ft.Icons.CALENDAR_MONTH,
                                            size=16,
                                            color="#2F80ED",
                                        ),
                                        ft.Text(
                                            "週間天気",
                                            size=12,
                                            weight=ft.FontWeight.BOLD,
                                            color="#2F80ED",
                                        ),
                                    ],
                                    spacing=4,
                                ),
                                area_text,
                            ],
                            spacing=2,
                        ),
                        ft.Container(expand=True),
                        ft.Column(
                            [
                                prefecture_text,
                                reported_text,
                            ],
                            spacing=2,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
                weekly_row,
            ],
            spacing=16,
        ),
    )

    source_text = ft.Text("", size=11, color="#6B8299", text_align=ft.TextAlign.CENTER)

    def show_forecast(forecast: Forecast, prefecture_name: str):
        area_text.value = forecast.area_name
        prefecture_text.value = prefecture_name
        reported_text.value = f"{forecast.reported_at} 発表"
        weekly_row.controls = [day_card(day) for day in forecast.days]
        source_text.value = "データ: 気象庁"

    prefecture_dropdown = ft.Dropdown(
        key="prefecture-dropdown",
        label="都道府県",
        value=initial_prefecture,
        options=[
            ft.DropdownOption(key=name, text=name) for name in prefecture_names
        ],
        leading_icon=ft.Icons.MAP,
        filled=True,
        fill_color=ft.Colors.WHITE,
        border=ft.OutlineInputBorder(border_radius=ft.BorderRadius.all(14)),
        text_size=15,
        expand=True,
        menu_height=420,
    )
    area_dropdown = ft.Dropdown(
        key="area-dropdown",
        label="地域",
        value=initial_area,
        options=initial_areas,
        leading_icon=ft.Icons.LOCATION_ON,
        filled=True,
        fill_color=ft.Colors.WHITE,
        border=ft.OutlineInputBorder(border_radius=ft.BorderRadius.all(14)),
        text_size=15,
        expand=True,
        menu_height=420,
    )

    def update_forecast():
        area_key = area_dropdown.value
        if area_key not in area_index:
            return
        office_code, area_code = area_index[area_key]
        prefecture_name = prefecture_dropdown.value

        source_text.value = "天気を取得しています..."
        page.update()
        try:
            forecast = fetch_forecast(office_code, area_code)
        except Exception as exc:
            source_text.value = f"天気を取得できませんでした: {exc}"
            page.update()
            return

        show_forecast(forecast, prefecture_name or area_code)
        page.update()

    def on_prefecture_change(e: ft.Event[ft.Dropdown]):
        codes = dict(prefectures).get(prefecture_dropdown.value)
        if not codes:
            return
        options, new_index = area_options(codes)
        area_index.clear()
        area_index.update(new_index)
        area_dropdown.options = options
        area_dropdown.value = options[0].key if options else None
        page.update()
        update_forecast()

    def on_area_change(e: ft.Event[ft.Dropdown]):
        update_forecast()

    prefecture_dropdown.on_select = on_prefecture_change
    area_dropdown.on_select = on_area_change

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
                        "週間天気",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color="#17324D",
                    ),
                    ft.Text(
                        "都道府県と地域を選んで7日間の予報をチェック",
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
                    col={"xs": 12, "sm": 11, "md": 10, "lg": 8, "xl": 7},
                    content=ft.Column(
                        [
                            header,
                            ft.Row(
                                [prefecture_dropdown, area_dropdown],
                                spacing=10,
                            ),
                            weekly_card,
                            source_text,
                        ],
                        spacing=18,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )
    )

    update_forecast()


if __name__ == "__main__":
    ft.run(main)

"""地域を選べる週間天気アプリ。

気象庁の area.json で都道府県・地域を選び、予報 JSON から
明日から7日間の週間天気を表示します。
"""

import time
from dataclasses import dataclass
from datetime import date, datetime

import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"
ICON_URL = "https://www.jma.go.jp/bosai/forecast/img/{}.svg"
DEFAULT_AREA = "130010"

# 予報 JSON のパスだけ別コードになる予報区
PATH_CODES = {"014030": "014100", "460040": "460100"}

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

# 天気コードとアイコンコードが異なる場合の対応（気象庁の予報ページと同じ）
ICON_ALIASES = {
    "103": "102", "105": "104", "106": "102", "107": "102", "108": "102", "111": "110",
    "113": "112", "114": "112", "116": "115", "117": "115", "118": "112", "119": "112",
    "120": "102", "121": "102", "122": "112", "123": "100", "124": "100", "125": "112",
    "126": "112", "127": "112", "128": "112", "130": "100", "131": "100", "132": "101",
    "140": "102", "160": "104", "170": "104", "181": "115", "203": "202", "205": "204",
    "206": "202", "207": "202", "208": "202", "209": "200", "211": "210", "213": "212",
    "214": "212", "216": "215", "217": "215", "218": "212", "219": "212", "220": "202",
    "221": "202", "222": "212", "223": "201", "224": "212", "225": "212", "226": "212",
    "228": "215", "229": "215", "230": "215", "231": "200", "240": "202", "250": "204",
    "260": "204", "270": "204", "281": "215", "304": "300", "306": "300", "309": "303",
    "315": "314", "316": "311", "317": "313", "320": "311", "321": "313", "322": "303",
    "323": "311", "324": "311", "325": "311", "326": "314", "327": "314", "328": "300",
    "329": "300", "340": "400", "350": "300", "361": "411", "371": "413", "405": "400",
    "407": "406", "409": "403", "420": "411", "421": "413", "422": "414", "423": "414",
    "425": "400", "426": "400", "427": "400", "450": "400",
}


@dataclass(frozen=True)
class DayForecast:
    date: date
    weekday: str
    weather: str
    icon_url: str | None
    high: float | None
    low: float | None


@dataclass(frozen=True)
class Forecast:
    area_name: str
    reported_at: str
    days: list[DayForecast]


def load_area_data() -> tuple[dict, dict]:
    """area.json から都道府県（offices）と地域（class10s）を取得する。"""
    try:
        payload = requests.get(AREA_URL, timeout=10).json()
        if payload.get("offices") and payload.get("class10s"):
            return payload["offices"], payload["class10s"]
    except Exception:
        pass

    offices = {
        code: {"name": name, "children": [area_code]}
        for code, (name, area_code, _) in FALLBACK_REGIONS.items()
    }
    class10s = {
        area_code: {"name": area_name}
        for _, area_code, area_name in FALLBACK_REGIONS.values()
    }
    return offices, class10s


def pick_area(series: dict | None, area_code: str) -> tuple[int, dict | None]:
    """timeSeries から地域コードに合うエリアを探す。見つからなければ先頭を使う。"""
    areas = (series or {}).get("areas") or []
    for index, area in enumerate(areas):
        if area.get("area", {}).get("code") == area_code:
            return index, area
    return (0, areas[0]) if areas else (-1, None)


def to_number(raw) -> float | None:
    if raw in ("", None):
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def fetch_forecast(office_code: str, area_code: str) -> Forecast:
    """予報 JSON から明日から7日間の週間天気を返す。"""
    # 連続アクセスを避ける
    time.sleep(0.5)

    response = requests.get(
        FORECAST_URL.format(PATH_CODES.get(office_code, office_code)), timeout=10
    )
    response.raise_for_status()
    blocks = response.json()
    if len(blocks) < 2:
        raise ValueError("週間天気のデータがありません")

    short, weekly = blocks[0], blocks[1]
    short_series = short.get("timeSeries") or []
    report_at = datetime.fromisoformat(short["reportDatetime"])

    # 短期予報（週間天気の先頭日の空欄を補完する）
    index, short_area = pick_area(
        short_series[0] if short_series else None, area_code
    )
    if short_area is None:
        raise ValueError("天気概況が見つかりません")

    weathers = {
        datetime.fromisoformat(t).date(): " ".join(w.split())
        for t, w in zip(
            short_series[0].get("timeDefines") or [],
            short_area.get("weathers") or [],
        )
        if w
    }

    highs: dict[date, float] = {}
    lows: dict[date, float] = {}
    if len(short_series) > 2:
        areas = short_series[2].get("areas") or []
        area = areas[index] if index < len(areas) else (areas[0] if areas else None)
        for t, temp in zip(
            short_series[2].get("timeDefines") or [],
            (area or {}).get("temps") or [],
        ):
            value = to_number(temp)
            if value is not None:
                d = datetime.fromisoformat(t)
                (highs if d.hour == 9 else lows)[d.date()] = value

    # 週間天気
    series = weekly.get("timeSeries") or []
    week_series = series[0] if series else None
    week_index, week_area = pick_area(week_series, area_code)
    times = (week_series or {}).get("timeDefines") or []

    temp_areas = (series[1] if len(series) > 1 else {}).get("areas") or []
    temp_area = (
        temp_areas[week_index]
        if 0 <= week_index < len(temp_areas)
        else (temp_areas[0] if temp_areas else {})
    )

    codes = (week_area or {}).get("weatherCodes") or []
    week_highs = temp_area.get("tempsMax") or []
    week_lows = temp_area.get("tempsMin") or []

    def value_at(values: list, i: int):
        return values[i] if i < len(values) else None

    days: list[DayForecast] = []
    for i, t in enumerate(times):
        d = datetime.fromisoformat(t).date()
        code = value_at(codes, i) or ""
        icon_code = ICON_ALIASES.get(code, code)
        high = to_number(value_at(week_highs, i))
        low = to_number(value_at(week_lows, i))
        days.append(
            DayForecast(
                date=d,
                weekday="月火水木金土日"[d.weekday()],
                weather=WEATHER_LABELS.get(code) or weathers.get(d, "—"),
                icon_url=ICON_URL.format(icon_code) if icon_code else None,
                high=high if high is not None else highs.get(d),
                low=low if low is not None else lows.get(d),
            )
        )

    return Forecast(
        area_name=short_area["area"]["name"],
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

    # 北海道・鹿児島県・沖縄県は予報区が複数あるので都道府県としてまとめる
    groups = {
        "北海道": [
            c for c, i in offices.items() if i.get("parent") == "010100"
        ],
        "鹿児島県": [c for c in ("460100", "460040") if c in offices],
        "沖縄県": [
            c for c, i in offices.items() if i.get("parent") == "011100"
        ],
    }
    group_of = {c: name for name, codes in groups.items() for c in codes}

    prefectures: list[tuple[str, list[str]]] = []
    seen: set[str] = set()
    for code, info in offices.items():
        name = group_of.get(code)
        if name is None:
            prefectures.append((info["name"], [code]))
        elif name not in seen:
            seen.add(name)
            prefectures.append((name, groups[name]))

    def area_options(
        office_codes: list[str],
    ) -> tuple[list[ft.DropdownOption], dict[str, tuple[str, str]]]:
        options: list[ft.DropdownOption] = []
        index: dict[str, tuple[str, str]] = {}
        for office_code in office_codes:
            children = offices[office_code].get("children") or [office_code]
            for area_code in children:
                if area_code in class10s:
                    key = f"{office_code}:{area_code}"
                    options.append(
                        ft.DropdownOption(
                            key=key, text=class10s[area_code]["name"]
                        )
                    )
                    index[key] = (office_code, area_code)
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
        initial_areas[0].key,
    )

    area_text = ft.Text(size=26, weight=ft.FontWeight.BOLD, color="#17324D")
    prefecture_text = ft.Text(size=12, color="#6B8299")
    reported_text = ft.Text(size=12, color="#6B8299")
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

        high = f"{round(day.high)}°" if day.high is not None else "--"
        low = f"{round(day.low)}°" if day.low is not None else "--"
        icon = (
            ft.Image(
                src=day.icon_url,
                width=46,
                height=46,
                fit=ft.BoxFit.CONTAIN,
                error_content=ft.Icon(
                    ft.Icons.CLOUD_QUEUE, size=32, color="#7A8FA6"
                ),
            )
            if day.icon_url
            else ft.Icon(ft.Icons.CLOUD_QUEUE, size=32, color="#7A8FA6")
        )

        return ft.Container(
            width=112,
            height=172,
            bgcolor="#F3F8FE",
            border_radius=ft.BorderRadius.all(16),
            padding=10,
            content=ft.Column(
                [
                    ft.Text(
                        f"{day.date.month}/{day.date.day}",
                        size=12,
                        color="#6B8299",
                    ),
                    ft.Text(
                        day.weekday,
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=weekday_color,
                    ),
                    icon,
                    ft.Text(
                        day.weather,
                        size=11,
                        height=30,
                        width=96,
                        max_lines=2,
                        text_align=ft.TextAlign.CENTER,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Row(
                        [
                            ft.Text(
                                high,
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color="#E4572E",
                            ),
                            ft.Text("/", size=12, color="#9AAFC2"),
                            ft.Text(
                                low,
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
            color=ft.Colors.with_opacity(0.16, "#17324D"),
            offset=ft.Offset(0, 10),
        ),
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    "週間天気",
                                    size=12,
                                    weight=ft.FontWeight.BOLD,
                                    color="#2F80ED",
                                ),
                                area_text,
                            ],
                            spacing=2,
                        ),
                        ft.Container(expand=True),
                        ft.Column(
                            [prefecture_text, reported_text],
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

    source_text = ft.Text(
        "", size=11, color="#6B8299", text_align=ft.TextAlign.CENTER
    )

    def show_forecast(forecast: Forecast, prefecture_name: str):
        area_text.value = forecast.area_name
        prefecture_text.value = prefecture_name
        reported_text.value = f"{forecast.reported_at} 発表"
        weekly_row.controls = [day_card(day) for day in forecast.days]
        source_text.value = "データ: 気象庁"

    dropdown_style = dict(
        filled=True,
        fill_color=ft.Colors.WHITE,
        border=ft.OutlineInputBorder(border_radius=ft.BorderRadius.all(14)),
        text_size=15,
        expand=True,
        menu_height=420,
    )
    prefecture_dropdown = ft.Dropdown(
        label="都道府県",
        value=initial_prefecture,
        options=[
            ft.DropdownOption(key=name, text=name) for name in prefecture_names
        ],
        leading_icon=ft.Icons.MAP,
        **dropdown_style,
    )
    area_dropdown = ft.Dropdown(
        label="地域",
        value=initial_area,
        options=initial_areas,
        leading_icon=ft.Icons.LOCATION_ON,
        **dropdown_style,
    )

    def update_forecast():
        key = area_dropdown.value
        if key not in area_index:
            return
        office_code, area_code = area_index[key]

        source_text.value = "天気を取得しています..."
        page.update()
        try:
            forecast = fetch_forecast(office_code, area_code)
        except Exception as exc:
            source_text.value = f"天気を取得できませんでした: {exc}"
        else:
            show_forecast(forecast, prefecture_dropdown.value)
        page.update()

    def on_prefecture_change(e: ft.Event[ft.Dropdown]):
        codes = dict(prefectures).get(prefecture_dropdown.value)
        if not codes:
            return
        options, new_index = area_options(codes)
        area_index.clear()
        area_index.update(new_index)
        area_dropdown.options = options
        area_dropdown.value = options[0].key
        page.update()
        update_forecast()

    def on_area_change(e: ft.Event[ft.Dropdown]):
        update_forecast()

    prefecture_dropdown.on_select = on_prefecture_change
    area_dropdown.on_select = on_area_change

    header = ft.Column(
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

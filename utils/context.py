import time
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

JST = ZoneInfo("Asia/Tokyo")
LOCATION_NAME = "東京"
LATITUDE = 35.6895
LONGITUDE = 139.6917

_WEATHER_CACHE_TTL_SECONDS = 1800  # 30分ごとに再取得
_weather_cache = {"text": "不明", "fetched_at": 0.0}

_WEATHER_CODES = {
    0: "快晴", 1: "晴れ", 2: "薄曇り", 3: "曇り",
    45: "霧", 48: "霧氷",
    51: "小雨", 53: "雨", 55: "強い霧雨",
    56: "着氷性の霧雨", 57: "強い着氷性の霧雨",
    61: "小雨", 63: "雨", 65: "強い雨",
    66: "着氷性の雨", 67: "強い着氷性の雨",
    71: "小雪", 73: "雪", 75: "大雪", 77: "霧雪",
    80: "にわか雨", 81: "にわか雨", 82: "激しいにわか雨",
    85: "にわか雪", 86: "激しいにわか雪",
    95: "雷雨", 96: "雷雨(雹を伴う)", 99: "激しい雷雨(雹を伴う)",
}


def _fetch_weather_text() -> str:
    response = httpx.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "current": "temperature_2m,weather_code",
            "timezone": "Asia/Tokyo",
        },
        timeout=5.0,
    )
    response.raise_for_status()
    current = response.json()["current"]
    condition = _WEATHER_CODES.get(current["weather_code"], "不明")
    return f"{condition} 気温{current['temperature_2m']}°C"


def _get_weather_text() -> str:
    now = time.monotonic()
    if now - _weather_cache["fetched_at"] > _WEATHER_CACHE_TTL_SECONDS:
        # 失敗時もfetched_atは更新し、次のTTL経過まで無駄なリトライをしない
        _weather_cache["fetched_at"] = now
        try:
            _weather_cache["text"] = _fetch_weather_text()
        except httpx.HTTPError:
            pass
        except (KeyError, ValueError):
            pass
    return _weather_cache["text"]


def get_realtime_context() -> str:
    """現在時刻と天気を1行のテキストにして返す。"""
    now = datetime.now(JST)
    weekday = ["月", "火", "水", "木", "金", "土", "日"][now.weekday()]
    time_str = now.strftime(f"%Y年%m月%d日({weekday}) %H:%M")
    weather_str = _get_weather_text()
    return f"現在時刻: {time_str} / {LOCATION_NAME}の天気: {weather_str}"

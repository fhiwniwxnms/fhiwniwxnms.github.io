"""
Получение прогноза погоды на завтра через OpenWeatherMap One Call API.
"""
import os
import datetime
import requests
from zoneinfo import ZoneInfo


def get_tomorrow_weather():
    """
    Возвращает dict: {temp_min, temp_max, description, will_rain, will_snow, wind_speed}
    """
    api_key = os.environ["OPENWEATHER_API_KEY"]
    lat = os.environ["OPENWEATHER_LAT"]
    lon = os.environ["OPENWEATHER_LON"]

    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {
        "lat": lat,
        "lon": lon,
        "appid": api_key,
        "units": "metric",
        "lang": "ru",
    }

    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    tz = ZoneInfo(os.environ.get("TIMEZONE", "Europe/Moscow"))
    tomorrow = (datetime.datetime.now(tz).date() + datetime.timedelta(days=1))

    # forecast отдаёт данные каждые 3 часа, фильтруем на завтрашний день
    day_slots = [
        item
        for item in data["list"]
        if datetime.datetime.fromtimestamp(item["dt"], tz).date() == tomorrow
    ]

    if not day_slots:
        return None

    temps = [s["main"]["temp"] for s in day_slots]
    descriptions = [s["weather"][0]["description"] for s in day_slots]
    will_rain = any("rain" in s for s in [s["weather"][0]["main"].lower() for s in day_slots])
    will_snow = any("snow" in s for s in [s["weather"][0]["main"].lower() for s in day_slots])
    wind = max(s["wind"]["speed"] for s in day_slots)

    return {
        "temp_min": round(min(temps)),
        "temp_max": round(max(temps)),
        "description": max(set(descriptions), key=descriptions.count),
        "will_rain": will_rain,
        "will_snow": will_snow,
        "wind_speed": round(wind),
    }


def clothing_advice(weather):
    if weather is None:
        return "Не удалось получить прогноз погоды."

    advice = []

    if weather["temp_max"] <= 0:
        advice.append("тепло одеться, зимняя куртка")
    elif weather["temp_max"] <= 10:
        advice.append("куртка/пальто потеплее")
    elif weather["temp_max"] <= 18:
        advice.append("лёгкая куртка или свитер")
    else:
        advice.append("лёгкая одежда")

    if weather["will_rain"]:
        advice.append("зонт")
    if weather["will_snow"]:
        advice.append("непромокаемая обувь")
    if weather["wind_speed"] >= 8:
        advice.append("что-то от ветра")

    return ", ".join(advice)

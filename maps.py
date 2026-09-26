"""
Расчёт времени в пути через 2ГИС API (Geocoder + Public Transport).

Не требует привязки банковской карты — достаточно бесплатного демо-ключа
из личного кабинета 2ГИС (см. README).
"""
import os
import datetime
import requests

GEOCODE_URL = "https://catalog.api.2gis.com/3.0/items/geocode"
PUBLIC_TRANSPORT_URL = "https://routing.api.2gis.com/public_transport/2.0"

# Виды транспорта, которые учитываем при mode=transit.
# Полный список типов см. в документации 2ГИС Public Transport API.
DEFAULT_TRANSPORT_TYPES = [
    "bus",
    "trolleybus",
    "tram",
    "metro",
    "shuttle_bus",
    "suburban_train",
    "mcc",
    "mcd",
    "light_rail",
    "premetro",
]


def get_travel_minutes(destination, arrival_time):
    """
    Считает время в пути (в минутах) от HOME_ADDRESS до destination
    (текстовый адрес) к моменту arrival_time (datetime с tz).

    Возвращает None при любой ошибке или нехватке данных (нет адреса,
    нет ключа, не удалось геокодировать, маршрут не построен) — тогда
    main.py использует запасной вариант (TRAVEL_BUFFER_MINUTES).
    """
    api_key = os.environ.get("TWOGIS_API_KEY")
    origin_address = os.environ.get("HOME_ADDRESS")
    mode = os.environ.get("TRAVEL_MODE", "transit")  # transit / walking

    if not api_key or not origin_address or not destination:
        return None

    origin_point = _geocode(origin_address, api_key)
    dest_point = _geocode(destination, api_key)
    if not origin_point or not dest_point:
        return None

    # У 2ГИС Public Transport API "pedestrian" — тоже допустимый вид
    # маршрута в том же эндпоинте, отдельный API для пешеходов не нужен
    transport_types = ["pedestrian"] if mode == "walking" else DEFAULT_TRANSPORT_TYPES

    # У общественного транспорта есть расписание, но 2ГИС принимает только
    # start_time (время отправления), а не время прибытия. Поэтому, как и
    # с автомобильным трафиком у Google, действуем в два прохода:
    # 1) грубая оценка (от текущего момента) — чтобы понять примерное
    #    время выезда;
    rough = _query_public_transport(origin_point, dest_point, api_key, transport_types)
    if rough is None:
        return None

    rough_departure = arrival_time - datetime.timedelta(seconds=rough)

    # 2) уточняем, задав start_time на найденное время выезда — так расчёт
    #    учитывает расписание ближе к нужному моменту (не идеально точно,
    #    но точнее, чем фиксированный запас времени)
    precise = _query_public_transport(
        origin_point, dest_point, api_key, transport_types, start_time=rough_departure
    )

    duration = precise if precise is not None else rough
    return round(duration / 60)


def _geocode(address, api_key):
    """Адрес → (lat, lon) через 2ГИС Geocoder API."""
    params = {
        "q": address,
        "fields": "items.point",
        "key": api_key,
    }
    try:
        resp = requests.get(GEOCODE_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("result", {}).get("items", [])
        if not items:
            return None
        point = items[0]["point"]
        return point["lat"], point["lon"]
    except (requests.RequestException, KeyError, IndexError):
        return None


def _query_public_transport(
    origin, destination, api_key, transport_types, start_time=None
):
    o_lat, o_lon = origin
    d_lat, d_lon = destination

    body = {
        "source": {"point": {"lat": o_lat, "lon": o_lon}},
        "target": {"point": {"lat": d_lat, "lon": d_lon}},
        "transport": transport_types,
        "locale": "ru",
    }
    if start_time is not None:
        body["start_time"] = int(start_time.timestamp())

    try:
        resp = requests.post(
            PUBLIC_TRANSPORT_URL,
            params={"key": api_key},
            json=body,
            timeout=15,
        )
        if resp.status_code == 204:
            return None  # маршрут построить не удалось
        resp.raise_for_status()
        routes = resp.json()
        if not routes:
            return None
        # Берём самый быстрый из предложенных вариантов маршрута
        return min(r["total_duration"] for r in routes)
    except (requests.RequestException, KeyError, ValueError):
        return None

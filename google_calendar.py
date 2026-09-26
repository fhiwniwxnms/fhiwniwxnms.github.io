"""
Получение завтрашних событий из Google Calendar через Service Account.
"""
import os
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from zoneinfo import ZoneInfo

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


def get_calendar_service():
    creds_file = os.environ["GOOGLE_SERVICE_ACCOUNT_FILE"]
    credentials = service_account.Credentials.from_service_account_file(
        creds_file, scopes=SCOPES
    )
    return build("calendar", "v3", credentials=credentials)


def get_tomorrow_events():
    """
    Возвращает список событий на завтра, отсортированных по времени начала.
    Каждое событие — dict с ключами: summary, start (datetime), end (datetime), location.
    """
    tz = ZoneInfo(os.environ.get("TIMEZONE", "Europe/Moscow"))
    now = datetime.datetime.now(tz)
    tomorrow = now.date() + datetime.timedelta(days=1)

    time_min = datetime.datetime.combine(tomorrow, datetime.time.min, tzinfo=tz)
    time_max = datetime.datetime.combine(tomorrow, datetime.time.max, tzinfo=tz)

    service = get_calendar_service()
    calendar_id = os.environ["GOOGLE_CALENDAR_ID"]

    events_result = (
        service.events()
        .list(
            calendarId=calendar_id,
            timeMin=time_min.isoformat(),
            timeMax=time_max.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    raw_events = events_result.get("items", [])
    events = []

    for e in raw_events:
        start_raw = e["start"].get("dateTime", e["start"].get("date"))
        end_raw = e["end"].get("dateTime", e["end"].get("date"))

        # События на весь день (без времени) пропускаем при расчёте подъёма,
        # но показываем в сводке
        is_all_day = "date" in e["start"] and "dateTime" not in e["start"]

        start_dt = (
            datetime.datetime.fromisoformat(start_raw) if not is_all_day else None
        )
        end_dt = datetime.datetime.fromisoformat(end_raw) if not is_all_day else None

        events.append(
            {
                "summary": e.get("summary", "Без названия"),
                "start": start_dt,
                "end": end_dt,
                "location": e.get("location", ""),
                "all_day": is_all_day,
            }
        )

    return events

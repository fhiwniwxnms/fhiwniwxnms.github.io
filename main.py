"""
Вечерний бот-сводка.

Запуск вручную:      python main.py
Запуск с планировщиком: python scheduler.py
"""
import os
import asyncio
import datetime
from dotenv import load_dotenv
from telegram import Bot

from google_calendar import get_tomorrow_events
from weather import get_tomorrow_weather, clothing_advice
from maps import get_travel_minutes

load_dotenv()


def build_summary():
    events = get_tomorrow_events()
    weather = get_tomorrow_weather()

    timed_events = [e for e in events if not e["all_day"]]
    all_day_events = [e for e in events if e["all_day"]]

    getting_ready = int(os.environ.get("GETTING_READY_MINUTES", 60))
    travel_buffer = int(os.environ.get("TRAVEL_BUFFER_MINUTES", 20))

    lines = ["🌙 *Сводка на завтра*\n"]

    if timed_events:
        first_event = timed_events[0]

        travel_minutes = None
        if first_event["location"]:
            travel_minutes = get_travel_minutes(
                first_event["location"], first_event["start"]
            )

        if travel_minutes is not None:
            leave_time = first_event["start"] - datetime.timedelta(minutes=travel_minutes)
            travel_note = f"🚗 В пути: ~{travel_minutes} мин"
        else:
            # запасной вариант, если нет адреса, ключа или API недоступен
            leave_time = first_event["start"] - datetime.timedelta(minutes=travel_buffer)
            travel_note = None

        wake_time = leave_time - datetime.timedelta(minutes=getting_ready)

        lines.append(f"⏰ Подъём: *{wake_time.strftime('%H:%M')}*")
        lines.append(f"🚪 Выход из дома: *{leave_time.strftime('%H:%M')}*")
        if travel_note:
            lines.append(travel_note)
        lines.append(
            f"📅 Первое событие: {first_event['summary']} в {first_event['start'].strftime('%H:%M')}"
        )
        if first_event["location"]:
            lines.append(f"📍 {first_event['location']}")
    else:
        lines.append("Завтра нет событий с точным временем — можно не спешить 🙂")

    if all_day_events:
        lines.append("\n📌 Весь день:")
        for e in all_day_events:
            lines.append(f"  • {e['summary']}")

    if len(timed_events) > 1:
        lines.append("\n🗓 Остальные события:")
        for e in timed_events[1:]:
            t = e["start"].strftime("%H:%M")
            lines.append(f"  • {t} — {e['summary']}")

    if weather:
        lines.append(
            f"\n🌤 Погода: {weather['description']}, "
            f"{weather['temp_min']}°..{weather['temp_max']}°C"
        )
        lines.append(f"👕 Что надеть: {clothing_advice(weather)}")
    else:
        lines.append("\n🌤 Погода: не удалось получить прогноз")

    return "\n".join(lines)


async def send_summary():
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    text = build_summary()

    bot = Bot(token=token)
    await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")


if __name__ == "__main__":
    asyncio.run(send_summary())

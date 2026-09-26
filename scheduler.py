"""
Держит процесс запущенным и вызывает отправку сводки каждый день
в заданное время. Альтернатива — использовать системный cron
и просто запускать main.py по расписанию (см. README).
"""
import os
import asyncio
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from main import send_summary

load_dotenv()


def job():
    asyncio.run(send_summary())


if __name__ == "__main__":
    tz = os.environ.get("TIMEZONE", "Europe/Moscow")
    hour = int(os.environ.get("SEND_HOUR", 21))
    minute = int(os.environ.get("SEND_MINUTE", 0))

    scheduler = BlockingScheduler(timezone=tz)
    scheduler.add_job(job, CronTrigger(hour=hour, minute=minute))

    print(f"Планировщик запущен. Отправка каждый день в {hour:02d}:{minute:02d} ({tz})")
    scheduler.start()

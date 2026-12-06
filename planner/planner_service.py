# Geliştirici: Yağmur
"""Gunluk planlayici gorev yonetimi servis katmani."""

from datetime import date, timedelta
from typing import Optional, Union

from storage.database import DatabaseManager
from storage.models import PlannerTask


def _to_iso(day: Union[date, str]) -> str:
    return day.isoformat() if isinstance(day, date) else str(day)


class PlannerService:
    """Tarih bazli gorev listeleme, filtreleme ve ilerleme hesaplama servisi."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def get_daily_tasks(
        self,
        day: Union[date, str],
        status_filter: str = "Tümü",
    ) -> list[PlannerTask]:
        tasks = self.db.get_tasks_by_date(_to_iso(day))
        if status_filter == "Bekleyen":
            return [t for t in tasks if not t.is_done]
        if status_filter == "Tamamlanan":
            return [t for t in tasks if t.is_done]
        return tasks

    def add_daily_task(
        self,
        day: Union[date, str],
        title: str,
        category: str = "Ders",
        priority: str = "Orta",
        course_id: Optional[int] = None,
    ) -> PlannerTask:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Görev başlığı boş olamaz.")
        return self.db.add_task(
            task_date=_to_iso(day),
            title=clean_title,
            category=category,
            priority=priority,
            course_id=course_id,
        )

    def toggle_task(self, task_id: int, is_done: bool) -> None:
        self.db.toggle_task(task_id, is_done)

    def remove_task(self, task_id: int) -> None:
        self.db.delete_task(task_id)

    def get_daily_progress(self, day: Union[date, str]) -> dict:
        tasks = self.db.get_tasks_by_date(_to_iso(day))
        total = len(tasks)
        completed = sum(1 for t in tasks if t.is_done)
        ratio = (completed / total) if total > 0 else 0.0
        return {
            "completed": completed,
            "total": total,
            "ratio": round(ratio, 3),
        }

    def get_week_overview(self, start_day: Union[date, str]) -> list[dict]:
        base = date.fromisoformat(start_day) if isinstance(start_day, str) else start_day
        end = base + timedelta(days=6)
        tasks = self.db.get_tasks_between(base.isoformat(), end.isoformat())

        overview: list[dict] = []
        for offset in range(7):
            current = base + timedelta(days=offset)
            iso = current.isoformat()
            day_tasks = [t for t in tasks if t.task_date == iso]
            overview.append({
                "date": iso,
                "total": len(day_tasks),
                "completed": sum(1 for t in day_tasks if t.is_done),
            })
        return overview

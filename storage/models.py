# Yazar: Beray
"""Uygulamanin temel veri yapilari (dataclasses)."""

from dataclasses import dataclass, field
from typing import Optional

VALID_COMPONENT_KINDS = ("vize", "quiz", "odev", "lab", "final")


@dataclass
class Term:
    """Bir akademik donemi temsil eder (orn. 1. Sinif Guz)."""

    id: Optional[int]
    year_number: int
    semester_name: str
    academic_year: str

    @property
    def label(self) -> str:
        return f"{self.year_number}. Sınıf {self.semester_name} ({self.academic_year})"


@dataclass
class ExamComponent:
    """Bir dersin sinav, quiz, odev veya final kalemini tutar."""

    id: Optional[int]
    course_id: int
    kind: str  # "vize", "quiz", "odev", "lab", "final"
    title: str
    weight: float
    score: Optional[float] = None


@dataclass
class Course:
    """Bir dersi, kredisini ve degerlendirme kalemlerini temsil eder."""

    id: Optional[int]
    term_id: int
    code: str
    name: str
    credits: float
    components: list[ExamComponent] = field(default_factory=list)


@dataclass
class PlannerTask:
    """Gunluk planlayicida yer alan gorev kaydi."""

    id: Optional[int]
    task_date: str  # YYYY-MM-DD
    title: str
    category: str = "Ders"
    priority: str = "Orta"
    is_done: bool = False
    course_id: Optional[int] = None

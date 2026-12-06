# Yazar: Beray
"""SQLite tabanli kalici veri erisim katmani."""

from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
import sqlite3
from typing import Iterator, Optional

from storage.curricula import CURRICULA
from storage.models import Course, ExamComponent, PlannerTask, Term


def _tr_lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower().strip()


class DatabaseManager:
    """Tum donem, ders, sinav bileseni ve planlayici gorevlerini yonetir."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        if db_path is None:
            project_root = Path(__file__).resolve().parent.parent
            data_dir = project_root / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            self.db_path = str(data_dir / "gazi_assistant.db")
        else:
            parent = Path(db_path).resolve().parent
            parent.mkdir(parents=True, exist_ok=True)
            self.db_path = str(db_path)

        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS terms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year_number INTEGER NOT NULL,
                    semester_name TEXT NOT NULL,
                    academic_year TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS courses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    term_id INTEGER NOT NULL,
                    code TEXT NOT NULL,
                    name TEXT NOT NULL,
                    credits REAL NOT NULL,
                    FOREIGN KEY (term_id) REFERENCES terms(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS exam_components (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    course_id INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    weight REAL NOT NULL,
                    score REAL,
                    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS planner_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Ders',
                    priority TEXT NOT NULL DEFAULT 'Orta',
                    is_done INTEGER NOT NULL DEFAULT 0,
                    course_id INTEGER,
                    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    # ---- Uygulama Ayarlari ve Mufredat ----

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM settings WHERE key = ?",
                (key,),
            ).fetchone()
        return row["value"] if row is not None else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )

    def load_curriculum_profile(self, profile_key: str) -> None:
        """Secili bolum mufredatini yukler (planlayici gorevlerini korur)."""
        if profile_key not in CURRICULA:
            raise ValueError(f"Bilinmeyen müfredat profili: {profile_key}")

        profile = CURRICULA[profile_key]
        with self._connect() as conn:
            conn.execute("DELETE FROM terms")
            for year_number, semester_name, academic_year, course_defs in profile["terms"]:
                t_cur = conn.execute(
                    "INSERT INTO terms (year_number, semester_name, academic_year) VALUES (?, ?, ?)",
                    (int(year_number), semester_name, academic_year),
                )
                term_id = t_cur.lastrowid
                for code, name, credits in course_defs:
                    c_cur = conn.execute(
                        "INSERT INTO courses (term_id, code, name, credits) VALUES (?, ?, ?, ?)",
                        (term_id, code.strip().upper(), name.strip(), float(credits)),
                    )
                    course_id = c_cur.lastrowid
                    conn.execute(
                        "INSERT INTO exam_components (course_id, kind, title, weight, score) "
                        "VALUES (?, 'vize', 'Vize', 40.0, NULL)",
                        (course_id,),
                    )
                    conn.execute(
                        "INSERT INTO exam_components (course_id, kind, title, weight, score) "
                        "VALUES (?, 'final', 'Final', 60.0, NULL)",
                        (course_id,),
                    )
            conn.execute(
                "INSERT INTO settings (key, value) VALUES ('active_curriculum', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (profile_key,),
            )

    # ---- Donem Islemleri ----

    def get_terms(self) -> list[Term]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, year_number, semester_name, academic_year "
                "FROM terms ORDER BY year_number ASC, id ASC"
            ).fetchall()
        return [
            Term(
                id=row["id"],
                year_number=row["year_number"],
                semester_name=row["semester_name"],
                academic_year=row["academic_year"],
            )
            for row in rows
        ]

    def add_term(self, year_number: int, semester_name: str, academic_year: str) -> Term:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO terms (year_number, semester_name, academic_year) VALUES (?, ?, ?)",
                (int(year_number), semester_name.strip(), academic_year.strip()),
            )
            term_id = cur.lastrowid
        return Term(
            id=term_id,
            year_number=int(year_number),
            semester_name=semester_name.strip(),
            academic_year=academic_year.strip(),
        )

    def delete_term(self, term_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM terms WHERE id = ?", (term_id,))

    # ---- Ders Islemleri ----

    def _hydrate_courses(self, conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[Course]:
        courses: list[Course] = []
        for row in rows:
            comp_rows = conn.execute(
                "SELECT id, course_id, kind, title, weight, score "
                "FROM exam_components WHERE course_id = ? ORDER BY id ASC",
                (row["id"],),
            ).fetchall()
            components = [
                ExamComponent(
                    id=c["id"],
                    course_id=c["course_id"],
                    kind=c["kind"],
                    title=c["title"],
                    weight=float(c["weight"]),
                    score=float(c["score"]) if c["score"] is not None else None,
                )
                for c in comp_rows
            ]
            courses.append(
                Course(
                    id=row["id"],
                    term_id=row["term_id"],
                    code=row["code"],
                    name=row["name"],
                    credits=float(row["credits"]),
                    components=components,
                )
            )
        return courses

    def get_courses_by_term(self, term_id: int) -> list[Course]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, term_id, code, name, credits FROM courses WHERE term_id = ? ORDER BY id ASC",
                (term_id,),
            ).fetchall()
            return self._hydrate_courses(conn, rows)

    def get_all_courses(self) -> list[Course]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, term_id, code, name, credits FROM courses ORDER BY term_id ASC, id ASC"
            ).fetchall()
            return self._hydrate_courses(conn, rows)

    def get_course(self, course_id: int) -> Optional[Course]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, term_id, code, name, credits FROM courses WHERE id = ?",
                (course_id,),
            ).fetchall()
            hydrated = self._hydrate_courses(conn, rows)
            return hydrated[0] if hydrated else None

    def find_course_by_name(self, query: str) -> Optional[Course]:
        target = _tr_lower(query)
        if not target:
            return None
        all_courses = self.get_all_courses()
        # Once tam eslesme, sonra icerme kontrolu
        for course in all_courses:
            if _tr_lower(course.name) == target or _tr_lower(course.code) == target:
                return course
        for course in all_courses:
            if target in _tr_lower(course.name) or _tr_lower(course.name) in target:
                return course
        return None

    def add_course(self, term_id: int, code: str, name: str, credits: float) -> Course:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO courses (term_id, code, name, credits) VALUES (?, ?, ?, ?)",
                (term_id, code.strip().upper(), name.strip(), float(credits)),
            )
            course_id = cur.lastrowid
        return Course(
            id=course_id,
            term_id=term_id,
            code=code.strip().upper(),
            name=name.strip(),
            credits=float(credits),
            components=[],
        )

    def update_course(self, course_id: int, code: str, name: str, credits: float) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE courses SET code = ?, name = ?, credits = ? WHERE id = ?",
                (code.strip().upper(), name.strip(), float(credits), course_id),
            )

    def delete_course(self, course_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))

    # ---- Sinav ve Quiz Bilesenleri ----

    def get_components(self, course_id: int) -> list[ExamComponent]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, course_id, kind, title, weight, score "
                "FROM exam_components WHERE course_id = ? ORDER BY id ASC",
                (course_id,),
            ).fetchall()
        return [
            ExamComponent(
                id=r["id"],
                course_id=r["course_id"],
                kind=r["kind"],
                title=r["title"],
                weight=float(r["weight"]),
                score=float(r["score"]) if r["score"] is not None else None,
            )
            for r in rows
        ]

    def replace_components(self, course_id: int, components: list[dict | ExamComponent]) -> list[ExamComponent]:
        with self._connect() as conn:
            conn.execute("DELETE FROM exam_components WHERE course_id = ?", (course_id,))
            inserted: list[ExamComponent] = []
            for item in components:
                if isinstance(item, ExamComponent):
                    kind, title, weight, score = item.kind, item.title, item.weight, item.score
                else:
                    kind = item["kind"]
                    title = item["title"]
                    weight = float(item["weight"])
                    score = float(item["score"]) if item.get("score") is not None else None
                cur = conn.execute(
                    "INSERT INTO exam_components (course_id, kind, title, weight, score) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (course_id, kind, title.strip(), float(weight), score),
                )
                inserted.append(
                    ExamComponent(
                        id=cur.lastrowid,
                        course_id=course_id,
                        kind=kind,
                        title=title.strip(),
                        weight=float(weight),
                        score=score,
                    )
                )
        return inserted

    def add_component(
        self,
        course_id: int,
        kind: str,
        title: str,
        weight: float,
        score: Optional[float] = None,
    ) -> ExamComponent:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO exam_components (course_id, kind, title, weight, score) "
                "VALUES (?, ?, ?, ?, ?)",
                (course_id, kind, title.strip(), float(weight), score),
            )
            comp_id = cur.lastrowid
        return ExamComponent(
            id=comp_id,
            course_id=course_id,
            kind=kind,
            title=title.strip(),
            weight=float(weight),
            score=score,
        )

    def update_component_score(self, component_id: int, score: Optional[float]) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE exam_components SET score = ? WHERE id = ?",
                (float(score) if score is not None else None, component_id),
            )

    # ---- Planlayici Gorev Islemleri ----

    def _row_to_task(self, row: sqlite3.Row) -> PlannerTask:
        return PlannerTask(
            id=row["id"],
            task_date=row["task_date"],
            title=row["title"],
            category=row["category"],
            priority=row["priority"],
            is_done=bool(row["is_done"]),
            course_id=row["course_id"],
        )

    def get_tasks_by_date(self, task_date: str) -> list[PlannerTask]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, task_date, title, category, priority, is_done, course_id "
                "FROM planner_tasks WHERE task_date = ? ORDER BY is_done ASC, id ASC",
                (task_date,),
            ).fetchall()
        return [self._row_to_task(r) for r in rows]

    def get_tasks_between(self, start_date: str, end_date: str) -> list[PlannerTask]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, task_date, title, category, priority, is_done, course_id "
                "FROM planner_tasks WHERE task_date BETWEEN ? AND ? "
                "ORDER BY task_date ASC, is_done ASC, id ASC",
                (start_date, end_date),
            ).fetchall()
        return [self._row_to_task(r) for r in rows]

    def add_task(
        self,
        task_date: str,
        title: str,
        category: str = "Ders",
        priority: str = "Orta",
        course_id: Optional[int] = None,
    ) -> PlannerTask:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO planner_tasks (task_date, title, category, priority, is_done, course_id) "
                "VALUES (?, ?, ?, ?, 0, ?)",
                (task_date, title.strip(), category, priority, course_id),
            )
            task_id = cur.lastrowid
        return PlannerTask(
            id=task_id,
            task_date=task_date,
            title=title.strip(),
            category=category,
            priority=priority,
            is_done=False,
            course_id=course_id,
        )

    def toggle_task(self, task_id: int, is_done: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE planner_tasks SET is_done = ? WHERE id = ?",
                (1 if is_done else 0, task_id),
            )

    def delete_task(self, task_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM planner_tasks WHERE id = ?", (task_id,))

    # ---- Ornek Baslangic Verisi ----

    def seed_sample_data_if_empty(self) -> None:
        """Veritabani bossa Gazi Universitesi muhendislik ornek verilerini yukler."""
        if self.get_setting("active_curriculum") is None:
            self.set_setting("active_curriculum", "custom")
        if self.get_terms():
            return

        # 1. Sinif Guz (Tamamlanmis donem)
        t1 = self.add_term(1, "Güz", "2024-2025")
        c11 = self.add_course(t1.id, "BM101", "Algoritmalar ve Programlama I", 5.0)
        self.replace_components(c11.id, [
            {"kind": "quiz", "title": "Quiz 1", "weight": 10, "score": 85},
            {"kind": "quiz", "title": "Quiz 2", "weight": 10, "score": 90},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 82},
            {"kind": "final", "title": "Final", "weight": 50, "score": 88},
        ])
        c12 = self.add_course(t1.id, "MAT101", "Matematik I", 5.0)
        self.replace_components(c12.id, [
            {"kind": "vize", "title": "Vize", "weight": 40, "score": 70},
            {"kind": "final", "title": "Final", "weight": 60, "score": 76},
        ])
        c13 = self.add_course(t1.id, "FIZ101", "Fizik I", 4.0)
        self.replace_components(c13.id, [
            {"kind": "lab", "title": "Lab", "weight": 20, "score": 85},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 62},
            {"kind": "final", "title": "Final", "weight": 50, "score": 68},
        ])

        # 1. Sinif Bahar (Tamamlanmis donem - Sene Sonu Ortalamasi icin)
        t2 = self.add_term(1, "Bahar", "2024-2025")
        c21 = self.add_course(t2.id, "BM102", "Algoritmalar ve Programlama II", 5.0)
        self.replace_components(c21.id, [
            {"kind": "quiz", "title": "Quiz 1", "weight": 15, "score": 90},
            {"kind": "vize", "title": "Vize", "weight": 35, "score": 84},
            {"kind": "final", "title": "Final", "weight": 50, "score": 92},
        ])
        c22 = self.add_course(t2.id, "MAT102", "Matematik II", 5.0)
        self.replace_components(c22.id, [
            {"kind": "vize", "title": "Vize", "weight": 40, "score": 58},
            {"kind": "final", "title": "Final", "weight": 60, "score": 64},
        ])
        c23 = self.add_course(t2.id, "BM104", "Ayrık Matematik", 4.0)
        self.replace_components(c23.id, [
            {"kind": "quiz", "title": "Quiz 1", "weight": 10, "score": 75},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 74},
            {"kind": "final", "title": "Final", "weight": 60, "score": 80},
        ])

        # 2. Sinif Guz (Aktif donem - Final notlari henuz girilmemis)
        t3 = self.add_term(2, "Güz", "2025-2026")
        c31 = self.add_course(t3.id, "BM201", "Veri Yapıları", 5.0)
        self.replace_components(c31.id, [
            {"kind": "quiz", "title": "Quiz 1", "weight": 10, "score": 80},
            {"kind": "quiz", "title": "Quiz 2", "weight": 10, "score": 70},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 65},
            {"kind": "final", "title": "Final", "weight": 50, "score": None},
        ])
        c32 = self.add_course(t3.id, "BM203", "Nesneye Yönelik Programlama", 4.0)
        self.replace_components(c32.id, [
            {"kind": "odev", "title": "Proje Ödevi", "weight": 20, "score": 90},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 74},
            {"kind": "final", "title": "Final", "weight": 50, "score": None},
        ])
        c33 = self.add_course(t3.id, "MAT201", "Lineer Cebir", 4.0)
        self.replace_components(c33.id, [
            {"kind": "vize", "title": "Vize", "weight": 40, "score": 52},
            {"kind": "final", "title": "Final", "weight": 60, "score": None},
        ])

        today = date.today()
        today_str = today.isoformat()
        tomorrow_str = (today + timedelta(days=1)).isoformat()

        self.add_task(today_str, "Veri Yapıları ağaçlar konusunu tekrar et", "Ders", "Yüksek", c31.id)
        self.add_task(today_str, "NYP proje arayüz taslağını hazırla", "Ödev", "Orta", c32.id)
        self.add_task(today_str, "Lineer Cebir matris soruları çöz", "Quiz", "Yüksek", c33.id)
        task4 = self.add_task(today_str, "Gazi Öğrenci Bilgi Sistemi ders programını kontrol et", "Kişisel", "Düşük")
        self.toggle_task(task4.id, True)
        self.add_task(tomorrow_str, "Veri Yapıları laboratuvar raporu teslimi", "Ödev", "Yüksek", c31.id)

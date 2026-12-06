# Gazi Öğrenci Asistanı — Birim Testleri
"""Veritabani, Gazi not motoru, sesli komut ayristirici ve planlayici testleri."""

from datetime import date
import os
import tempfile
import unittest

from core.calculator import (
    calculate_cumulative_gpa,
    calculate_required_final,
    calculate_term_summaries,
    calculate_yearly_summaries,
)
from core.gazi_rules import is_conditional_passed, score_to_grade_info
from planner.planner_service import PlannerService
from storage.curricula import CURRICULA, CURRICULUM_PROFILES
from storage.database import DatabaseManager
from storage.models import ExamComponent
from voice.command_parser import parse_voice_command


class TestDatabaseManager(unittest.TestCase):
    def setUp(self) -> None:
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = DatabaseManager(db_path=self.db_path)

    def tearDown(self) -> None:
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_seed_and_crud(self) -> None:
        self.db.seed_sample_data_if_empty()
        terms = self.db.get_terms()
        self.assertEqual(len(terms), 3)

        courses = self.db.get_all_courses()
        self.assertGreaterEqual(len(courses), 9)

        found = self.db.find_course_by_name("veri yapıları")
        self.assertIsNotNone(found)
        self.assertEqual(found.code, "BM201")

        new_course = self.db.add_course(terms[0].id, "BM999", "Test Dersi", 3.0)
        self.db.add_component(new_course.id, "final", "Final", 100.0, 80.0)
        fetched = self.db.get_course(new_course.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(len(fetched.components), 1)
        self.db.delete_course(new_course.id)
        self.assertIsNone(self.db.get_course(new_course.id))


class TestGaziRulesAndCalculator(unittest.TestCase):
    def test_letter_boundaries(self) -> None:
        self.assertEqual(score_to_grade_info(40)["letter"], "FF")
        self.assertEqual(score_to_grade_info(41)["letter"], "FD")
        self.assertEqual(score_to_grade_info(50)["letter"], "DD")
        self.assertEqual(score_to_grade_info(60)["letter"], "CC")
        self.assertEqual(score_to_grade_info(90)["letter"], "AA")
        self.assertTrue(is_conditional_passed("DC", 2.10))
        self.assertFalse(is_conditional_passed("DC", 1.85))

    def test_dno_yearly_and_gano(self) -> None:
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            db = DatabaseManager(db_path=db_path)
            t1 = db.add_term(1, "Güz", "2024-2025")
            t2 = db.add_term(1, "Bahar", "2024-2025")

            c1 = db.add_course(t1.id, "D1", "Ders 1", 4.0)
            db.replace_components(c1.id, [{"kind": "final", "title": "Final", "weight": 100, "score": 90}])  # AA (4.0)

            c2 = db.add_course(t2.id, "D2", "Ders 2", 4.0)
            db.replace_components(c2.id, [{"kind": "final", "title": "Final", "weight": 100, "score": 70}])  # BB (3.0)

            terms = db.get_terms()
            courses = db.get_all_courses()
            term_sums = calculate_term_summaries(terms, courses)
            self.assertEqual(term_sums[0]["gpa"], 4.0)
            self.assertEqual(term_sums[1]["gpa"], 3.0)

            year_sums = calculate_yearly_summaries(terms, courses)
            self.assertEqual(len(year_sums), 1)
            self.assertEqual(year_sums[0]["gpa"], 3.5)
            self.assertEqual(year_sums[0]["total_credits"], 8.0)

            gano = calculate_cumulative_gpa(courses)
            self.assertEqual(gano["gpa"], 3.5)
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)

    def test_required_final_statuses(self) -> None:
        # 50% vize 100 => 50 puan toplanmis; DD (50) icin 0 (Garanti), CC (60) icin 20 (Ulasilabilir)
        comps = [
            ExamComponent(1, 1, "vize", "Vize", 50.0, 100.0),
            ExamComponent(2, 1, "final", "Final", 50.0, None),
        ]
        res = calculate_required_final(comps, custom_target=95.0)
        self.assertTrue(res["has_final"])
        by_letter = {t["letter"]: t for t in res["targets"]}
        self.assertEqual(by_letter["DD"]["status"], "Garanti")
        self.assertEqual(by_letter["DD"]["required_final"], 0.0)
        self.assertEqual(by_letter["CC"]["required_final"], 20.0)
        self.assertEqual(by_letter["CC"]["status"], "Ulaşılabilir")
        self.assertEqual(by_letter["AA"]["required_final"], 80.0)
        self.assertEqual(by_letter["AA"]["status"], "Zorlayıcı")

        # 50 + 0.5*x = 100 -> 95 icin 90 gerekir; dusuk vizeyle imkansiz testi:
        low_comps = [
            ExamComponent(1, 1, "vize", "Vize", 50.0, 20.0),
            ExamComponent(2, 1, "final", "Final", 50.0, None),
        ]
        low_res = calculate_required_final(low_comps)
        low_by = {t["letter"]: t for t in low_res["targets"]}
        self.assertEqual(low_by["AA"]["status"], "İmkânsız")
        self.assertGreater(low_by["AA"]["required_final"], 100.0)

        # Final kalemi yoksa
        no_final = calculate_required_final([ExamComponent(1, 1, "vize", "Vize", 100.0, 80.0)])
        self.assertFalse(no_final["has_final"])


class TestVoiceCommandParser(unittest.TestCase):
    def test_structure_with_turkish_numbers(self) -> None:
        cmd = parse_voice_command("Veri Yapıları dersinde iki quiz bir vize bir final var")
        self.assertEqual(cmd.intent, "set_structure")
        self.assertEqual(cmd.course_name, "Veri Yapıları")
        self.assertEqual(len(cmd.components), 4)
        self.assertAlmostEqual(sum(c["weight"] for c in cmd.components), 100.0, places=1)

    def test_structure_with_explicit_percentages(self) -> None:
        cmd = parse_voice_command("vize yüzde 30 iki quiz yüzde 20 final yüzde 50")
        self.assertEqual(cmd.intent, "set_structure")
        self.assertEqual(len(cmd.components), 4)
        self.assertAlmostEqual(sum(c["weight"] for c in cmd.components), 100.0, places=1)
        quizzes = [c for c in cmd.components if c["kind"] == "quiz"]
        self.assertEqual(len(quizzes), 2)
        self.assertEqual(quizzes[0]["weight"], 10.0)

    def test_score_entry_command(self) -> None:
        cmd = parse_voice_command("vize 70 quiz 1 85")
        self.assertEqual(cmd.intent, "set_scores")
        self.assertEqual(len(cmd.score_updates), 2)
        self.assertEqual(cmd.score_updates[0]["kind"], "vize")
        self.assertEqual(cmd.score_updates[0]["score"], 70.0)
        self.assertEqual(cmd.score_updates[1]["kind"], "quiz")
        self.assertEqual(cmd.score_updates[1]["index"], 1)
        self.assertEqual(cmd.score_updates[1]["score"], 85.0)

    def test_planner_task_command(self) -> None:
        cmd = parse_voice_command("bugüne fizik ödevini ekle")
        self.assertEqual(cmd.intent, "add_task")
        self.assertEqual(cmd.task_date, date.today().isoformat())
        self.assertIn("fizik", cmd.task_title.lower())


class TestPlannerService(unittest.TestCase):
    def test_planner_crud_and_progress(self) -> None:
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            db = DatabaseManager(db_path=db_path)
            svc = PlannerService(db)
            today = date.today()

            t1 = svc.add_daily_task(today, "Algoritma çalış", "Ders", "Yüksek")
            t2 = svc.add_daily_task(today, "Quiz tekrar", "Quiz", "Orta")
            self.assertEqual(len(svc.get_daily_tasks(today, "Tümü")), 2)

            svc.toggle_task(t1.id, True)
            self.assertEqual(len(svc.get_daily_tasks(today, "Bekleyen")), 1)
            self.assertEqual(len(svc.get_daily_tasks(today, "Tamamlanan")), 1)

            prog = svc.get_daily_progress(today)
            self.assertEqual(prog["completed"], 1)
            self.assertEqual(prog["total"], 2)
            self.assertEqual(prog["ratio"], 0.5)

            svc.remove_task(t2.id)
            self.assertEqual(len(svc.get_daily_tasks(today)), 1)
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)


class TestCurricula(unittest.TestCase):
    def test_all_profiles_and_ects_totals(self) -> None:
        keys = [k for k, _ in CURRICULUM_PROFILES]
        self.assertEqual(keys, ["custom", "eem_100", "eem_30", "makine", "endustri"])

        for key in ("eem_100", "eem_30", "makine", "endustri"):
            terms = CURRICULA[key]["terms"]
            self.assertEqual(len(terms), 8, f"{key} 8 dönem içermeli")
            total_ects = 0.0
            for _, _, _, courses in terms:
                term_ects = sum(c[2] for c in courses)
                self.assertEqual(term_ects, 30.0, f"{key} dönem AKTS toplamı 30 olmalı")
                total_ects += term_ects
            self.assertEqual(total_ects, 240.0)

    def test_load_curriculum_preserves_tasks(self) -> None:
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            db = DatabaseManager(db_path=db_path)
            db.add_task(date.today().isoformat(), "Kişisel görev korunmalı")

            db.load_curriculum_profile("eem_100")
            self.assertEqual(db.get_setting("active_curriculum"), "eem_100")
            self.assertEqual(len(db.get_terms()), 8)
            courses_100 = db.get_all_courses()
            self.assertGreaterEqual(len(courses_100), 40)
            self.assertIsNotNone(db.find_course_by_name("EEE221"))

            db.load_curriculum_profile("eem_30")
            self.assertEqual(db.get_setting("active_curriculum"), "eem_30")
            self.assertEqual(len(db.get_terms()), 8)
            self.assertIsNotNone(db.find_course_by_name("EEM222"))

            # Planlayici gorevleri korunmus olmali
            tasks = db.get_tasks_by_date(date.today().isoformat())
            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0].title, "Kişisel görev korunmalı")
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)


if __name__ == "__main__":
    unittest.main()

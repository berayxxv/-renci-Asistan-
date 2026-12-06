# @author: Ali
"""Donemlik (DNO), yillik (Sene Sonu), genel (GANO) ve final hedef hesaplamalari."""

from collections import defaultdict
from typing import Optional

from core.gazi_rules import get_passing_targets, score_to_grade_info
from storage.models import Course, ExamComponent, Term


def evaluate_course(course: Course) -> dict:
    """Bir dersin agirlikli puanini, harf notunu ve tamamlanma durumunu hesaplar."""
    components = course.components or []
    total_weight = sum(c.weight for c in components)
    entered_weight = sum(c.weight for c in components if c.score is not None)
    earned_points = sum(
        (c.score * c.weight) / 100.0 for c in components if c.score is not None
    )

    is_complete = (
        len(components) > 0
        and abs(total_weight - 100.0) <= 0.01
        and all(c.score is not None for c in components)
    )

    current_average = (
        round((earned_points / entered_weight) * 100.0, 2)
        if entered_weight > 0
        else None
    )
    final_score = round(earned_points, 2) if is_complete else None

    if final_score is not None:
        grade = score_to_grade_info(final_score)
        letter = grade["letter"]
        point = grade["point"]
        status = grade["status"]
    else:
        letter = "-"
        point = None
        status = "Devam Ediyor"

    return {
        "course_id": course.id,
        "total_weight": round(total_weight, 2),
        "entered_weight": round(entered_weight, 2),
        "earned_points": round(earned_points, 2),
        "is_complete": is_complete,
        "current_average": current_average,
        "final_score": final_score,
        "letter": letter,
        "point": point,
        "status": status,
    }


def calculate_gpa(courses: list[Course]) -> dict:
    """Verilen ders listesi icin kredi agirlikli not ortalamasi (4.00 uzerinden) uretir."""
    weighted_sum = 0.0
    total_credits = 0.0
    completed_courses = 0

    for course in courses:
        ev = evaluate_course(course)
        if ev["is_complete"] and ev["point"] is not None and course.credits > 0:
            weighted_sum += ev["point"] * course.credits
            total_credits += course.credits
            completed_courses += 1

    gpa = round(weighted_sum / total_credits, 2) if total_credits > 0 else 0.0
    return {
        "gpa": gpa,
        "total_credits": round(total_credits, 2),
        "completed_courses": completed_courses,
        "total_courses": len(courses),
    }


def calculate_term_summaries(terms: list[Term], all_courses: list[Course]) -> list[dict]:
    """Her akademik donem icin DNO ozetini dondurur."""
    by_term: dict[int, list[Course]] = defaultdict(list)
    for course in all_courses:
        by_term[course.term_id].append(course)

    summaries: list[dict] = []
    for term in terms:
        term_courses = by_term.get(term.id, [])
        stats = calculate_gpa(term_courses)
        summaries.append({
            "term": term,
            "label": term.label,
            "gpa": stats["gpa"],
            "total_credits": stats["total_credits"],
            "completed_courses": stats["completed_courses"],
            "total_courses": stats["total_courses"],
        })
    return summaries


def calculate_yearly_summaries(terms: list[Term], all_courses: list[Course]) -> list[dict]:
    """Guz ve Bahar donemlerini birlestirerek Sene Sonu Ortalamasini hesaplar."""
    term_map = {t.id: t for t in terms if t.id is not None}
    by_year: dict[tuple[int, str], list[Course]] = defaultdict(list)

    for term in terms:
        key = (term.year_number, term.academic_year)
        by_year.setdefault(key, [])

    for course in all_courses:
        term = term_map.get(course.term_id)
        if term is not None:
            by_year[(term.year_number, term.academic_year)].append(course)

    summaries: list[dict] = []
    for (year_number, academic_year), courses in sorted(by_year.items()):
        stats = calculate_gpa(courses)
        summaries.append({
            "year_number": year_number,
            "academic_year": academic_year,
            "label": f"{year_number}. Sınıf Sene Sonu ({academic_year})",
            "gpa": stats["gpa"],
            "total_credits": stats["total_credits"],
            "completed_courses": stats["completed_courses"],
            "total_courses": stats["total_courses"],
        })
    return summaries


def calculate_cumulative_gpa(all_courses: list[Course]) -> dict:
    """Tum tamamlanan dersler uzerinden Genel Agirlikli Not Ortalamasini (GANO) hesaplar."""
    return calculate_gpa(all_courses)


def _classify_required_score(needed: float) -> str:
    if needed <= 0:
        return "Garanti"
    if needed <= 75:
        return "Ulaşılabilir"
    if needed <= 100:
        return "Zorlayıcı"
    return "İmkânsız"


def calculate_required_final(
    components: list[ExamComponent],
    custom_target: Optional[float] = None,
) -> dict:
    """Ilk notlara gore finalden alinmasi gereken minimum notlari hesaplar."""
    final_comps = [c for c in components if c.kind == "final"]
    final_weight = sum(c.weight for c in final_comps)

    non_final_comps = [c for c in components if c.kind != "final"]
    earned_points = sum(
        (c.score * c.weight) / 100.0 for c in non_final_comps if c.score is not None
    )
    missing_non_final_weight = sum(
        c.weight for c in non_final_comps if c.score is None
    )

    if final_weight <= 0:
        return {
            "has_final": False,
            "final_weight": 0.0,
            "earned_points": round(earned_points, 2),
            "missing_non_final_weight": round(missing_non_final_weight, 2),
            "targets": [],
            "custom_result": None,
        }

    factor = final_weight / 100.0
    targets: list[dict] = []
    for band in get_passing_targets():
        raw_needed = (band["min_score"] - earned_points) / factor
        needed = round(max(0.0, raw_needed), 2) if raw_needed <= 0 else round(raw_needed, 2)
        targets.append({
            "letter": band["letter"],
            "point": band["point"],
            "min_total": band["min_score"],
            "required_final": needed,
            "status": _classify_required_score(raw_needed),
        })

    custom_result: Optional[dict] = None
    if custom_target is not None:
        raw_custom = (float(custom_target) - earned_points) / factor
        needed_custom = round(max(0.0, raw_custom), 2) if raw_custom <= 0 else round(raw_custom, 2)
        grade_info = score_to_grade_info(float(custom_target))
        custom_result = {
            "target_score": round(float(custom_target), 2),
            "letter": grade_info["letter"],
            "required_final": needed_custom,
            "status": _classify_required_score(raw_custom),
        }

    return {
        "has_final": True,
        "final_weight": round(final_weight, 2),
        "earned_points": round(earned_points, 2),
        "missing_non_final_weight": round(missing_non_final_weight, 2),
        "targets": targets,
        "custom_result": custom_result,
    }

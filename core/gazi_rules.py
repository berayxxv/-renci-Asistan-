# @author: Ali
"""Gazi Universitesi On Lisans ve Lisans Egitim-Ogretim Yonetmeligi mutlak not olcegi."""

from typing import TypedDict


class GradeBand(TypedDict):
    letter: str
    point: float
    min_score: int
    max_score: int
    status: str


GAZI_GRADE_SCALE: list[GradeBand] = [
    {"letter": "AA", "point": 4.00, "min_score": 90, "max_score": 100, "status": "Başarılı"},
    {"letter": "BA", "point": 3.50, "min_score": 80, "max_score": 89, "status": "Başarılı"},
    {"letter": "BB", "point": 3.00, "min_score": 70, "max_score": 79, "status": "Başarılı"},
    {"letter": "CB", "point": 2.50, "min_score": 65, "max_score": 69, "status": "Başarılı"},
    {"letter": "CC", "point": 2.00, "min_score": 60, "max_score": 64, "status": "Başarılı"},
    {"letter": "DC", "point": 1.50, "min_score": 55, "max_score": 59, "status": "Koşullu Geçer*"},
    {"letter": "DD", "point": 1.00, "min_score": 50, "max_score": 54, "status": "Koşullu Geçer*"},
    {"letter": "FD", "point": 0.50, "min_score": 41, "max_score": 49, "status": "Başarısız"},
    {"letter": "FF", "point": 0.00, "min_score": 0, "max_score": 40, "status": "Başarısız"},
]


def score_to_grade_info(score: float) -> dict:
    """100 uzerinden ham puani Gazi harf notu ve 4'luk katsayiya cevirir."""
    normalized = round(max(0.0, min(100.0, float(score))), 2)
    for band in GAZI_GRADE_SCALE:
        if normalized >= band["min_score"]:
            return {
                "letter": band["letter"],
                "point": band["point"],
                "status": band["status"],
                "min_score": band["min_score"],
                "max_score": band["max_score"],
            }
    fallback = GAZI_GRADE_SCALE[-1]
    return {
        "letter": fallback["letter"],
        "point": fallback["point"],
        "status": fallback["status"],
        "min_score": fallback["min_score"],
        "max_score": fallback["max_score"],
    }


def get_passing_targets() -> list[dict]:
    """Final hedef hesabinda kullanilan gecme barajlarini (DD -> AA) dondurur."""
    passing_letters = {"DD", "DC", "CC", "CB", "BB", "BA", "AA"}
    targets = [dict(band) for band in GAZI_GRADE_SCALE if band["letter"] in passing_letters]
    targets.sort(key=lambda item: item["min_score"])
    return targets


def is_conditional_passed(letter: str, reference_gpa: float) -> bool:
    """DC/DD notlarinin 2.00 ortalama kosuluyla gecer sayilip sayilmadigini kontrol eder."""
    code = letter.strip().upper()
    if code in {"AA", "BA", "BB", "CB", "CC"}:
        return True
    if code in {"DC", "DD"}:
        return float(reference_gpa) >= 2.00
    return False

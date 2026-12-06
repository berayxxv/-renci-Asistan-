# @author: Ali
"""Gazi Universitesi not kurallari ve ortalama hesaplama motoru."""

from core.calculator import (
    calculate_cumulative_gpa,
    calculate_gpa,
    calculate_required_final,
    calculate_term_summaries,
    calculate_yearly_summaries,
    evaluate_course,
)
from core.gazi_rules import (
    GAZI_GRADE_SCALE,
    get_passing_targets,
    is_conditional_passed,
    score_to_grade_info,
)

__all__ = [
    "GAZI_GRADE_SCALE",
    "score_to_grade_info",
    "get_passing_targets",
    "is_conditional_passed",
    "evaluate_course",
    "calculate_gpa",
    "calculate_term_summaries",
    "calculate_yearly_summaries",
    "calculate_cumulative_gpa",
    "calculate_required_final",
]

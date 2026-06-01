"""Competitiveness scoring engine: 0-100 score for student vs university."""
from dataclasses import dataclass

@dataclass
class ScoreInput:
    student_gpa: float
    gpa_scale: float = 4.0
    gpa_25: float = 3.5
    gpa_75: float = 4.0
    student_sat: int = None
    sat_25: int = None
    sat_75: int = None
    student_act: int = None
    act_25: int = None
    act_75: int = None
    student_ielts: float = None
    ielts_min: float = None
    student_toefl: int = None
    toefl_min: int = None
    ap_count: int = 0
    ap_avg_score: float = 0
    typical_ap_count: int = 8
    course_match_pct: float = 0.0
    acceptance_rate: float = 0.10
    ranking_tier: int = 1


def _score_range(value, low, high, weight):
    """Score a value against a 25-75 range. Above 75% = full weight, in range = interpolated, below 25% = 0."""
    if value is None or low is None or high is None:
        return weight * 0.5
    if high <= low:
        return weight * 0.5
    if value >= high:
        return weight
    if value <= low:
        return 0
    return weight * (value - low) / (high - low)


def compute_competitiveness_score(inp: ScoreInput) -> float:
    """Compute a 0-100 competitiveness score for a student against a university."""

    # Hard language check: below minimum = instant zero
    if inp.ielts_min is not None and inp.student_ielts is not None:
        if inp.student_ielts < inp.ielts_min:
            return 0.0
    if inp.toefl_min is not None and inp.student_toefl is not None:
        if inp.student_toefl < inp.toefl_min:
            return 0.0

    # GPA score (30%)
    gpa_score = _score_range(inp.student_gpa, inp.gpa_25, inp.gpa_75, 30)

    # Test score (25%) — SAT or ACT
    test_score = 0
    if inp.student_sat and inp.sat_25 and inp.sat_75:
        test_score = _score_range(inp.student_sat, inp.sat_25, inp.sat_75, 25)
    elif inp.student_act and inp.act_25 and inp.act_75:
        test_score = _score_range(inp.student_act, inp.act_25, inp.act_75, 25)
    else:
        test_score = 12.5

    # Course rigor (15%)
    ap_ratio = min(inp.ap_count / max(inp.typical_ap_count, 1), 1.5)
    ap_quality = (inp.ap_avg_score / 5.0) if inp.ap_avg_score else 0.5
    rigor_score = 15 * (ap_ratio * 0.6 + ap_quality * 0.4)
    rigor_score = min(rigor_score, 15)

    # Course match (15%)
    match_score = 15 * inp.course_match_pct

    # Ranking tier (15%) — lower tier = higher base score (easier to get in)
    tier_scores = {1: 5, 2: 8, 3: 11, 4: 13, 5: 15}
    tier_score = tier_scores.get(inp.ranking_tier, 15)

    total = gpa_score + test_score + rigor_score + match_score + tier_score
    return round(min(max(total, 0), 100), 1)

"""Tests for competitiveness scorer."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from engine.scorer import ScoreInput, compute_competitiveness_score

def make_input(**overrides):
    defaults = {
        'student_gpa': 3.8, 'gpa_scale': 4.0,
        'gpa_25': 3.6, 'gpa_75': 3.95,
        'student_sat': 1500, 'sat_25': 1450, 'sat_75': 1550,
        'student_act': None, 'act_25': None, 'act_75': None,
        'student_ielts': 7.5, 'ielts_min': 7.0,
        'student_toefl': 105, 'toefl_min': 100,
        'ap_count': 5, 'ap_avg_score': 4.5,
        'typical_ap_count': 8,
        'course_match_pct': 0.9,
        'acceptance_rate': 0.12,
        'ranking_tier': 1,
    }
    defaults.update(overrides)
    return ScoreInput(**defaults)

def test_perfect_score_when_above_all_medians():
    inp = make_input(student_gpa=4.0, student_sat=1580)
    score = compute_competitiveness_score(inp)
    assert score > 80

def test_low_score_when_below_25th():
    inp = make_input(student_gpa=3.2, gpa_25=3.6, gpa_75=3.95,
                     student_sat=1350, sat_25=1450, sat_75=1550)
    score = compute_competitiveness_score(inp)
    assert score < 40

def test_score_range_valid():
    inp = make_input()
    score = compute_competitiveness_score(inp)
    assert 0 <= score <= 100

def test_ielts_below_min_returns_zero():
    inp = make_input(student_ielts=6.0, ielts_min=7.0)
    score = compute_competitiveness_score(inp)
    assert score == 0

def test_toefl_below_min_returns_zero():
    inp = make_input(student_toefl=85, toefl_min=100)
    score = compute_competitiveness_score(inp)
    assert score == 0

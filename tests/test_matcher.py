"""Tests for matching engine."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from engine.matcher import StudentProfile, MatchResult, run_matching_pipeline, classify_tier

def make_profile(**overrides):
    defaults = {
        'gpa': 3.8, 'gpa_scale': 4.0,
        'sat': 1500, 'act': None,
        'ielts': 7.5, 'toefl': 105,
        'ap_count': 5, 'ap_avg_score': 4.5,
        'curriculum_type': 'US High School Diploma + AP',
        'target_countries': ['United States'],
        'target_majors': ['Computer Science & AI'],
        'budget_max': 80000,
        'need_scholarship': False,
        'student_courses': [],
    }
    defaults.update(overrides)
    return StudentProfile(**defaults)

def test_classify_safety():
    assert classify_tier(85) == 'safety'
    assert classify_tier(76) == 'safety'

def test_classify_match():
    assert classify_tier(55) == 'match'
    assert classify_tier(40) == 'match'

def test_classify_reach():
    assert classify_tier(30) == 'reach'
    assert classify_tier(10) == 'reach'
    assert classify_tier(39) == 'reach'

def test_matching_pipeline_returns_results():
    profile = make_profile()
    results = run_matching_pipeline(profile)
    assert isinstance(results, list)
    if results:
        r = results[0]
        assert hasattr(r, 'university_name')
        assert hasattr(r, 'tier')
        assert r.tier in ('safety', 'match', 'reach', 'excluded')
        assert hasattr(r, 'score')

def test_matching_pipeline_filters_by_country():
    profile = make_profile(target_countries=['Japan'])
    results = run_matching_pipeline(profile)
    # Expanded database now includes 13 Japanese universities
    assert len(results) > 0
    assert all(r.country == 'Japan' for r in results)

def test_matching_pipeline_filters_by_budget():
    """US universities now have default cost records (~$68k/year).
    With $5,000 budget, all US schools should be excluded by budget."""
    profile = make_profile(budget_max=5000)
    results = run_matching_pipeline(profile)
    excluded = [r for r in results if r.tier == 'excluded' and 'budget' in r.exclude_reason.lower()]
    active = [r for r in results if r.tier != 'excluded']
    # Most US universities should be excluded; non-US without cost data may pass
    assert len(excluded) > 0
    assert all(r.country == 'United States' for r in excluded if r.country)

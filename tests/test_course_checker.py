"""Tests for course requirement checker."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from engine.course_checker import (
    CourseRequirement, StudentCourse, CheckResult,
    check_a_g_requirements, UC_AG_REQUIREMENTS
)

def make_courses(subjects_with_years):
    """Helper: {'English':4, 'Math':3} -> [StudentCourse]"""
    return [StudentCourse(subject=s, years=y) for s, y in subjects_with_years.items()]

def test_pass_when_all_requirements_met():
    reqs = [
        CourseRequirement('English', 4, 4),
        CourseRequirement('Mathematics', 3, 4),
        CourseRequirement('Laboratory Science', 2, 3),
        CourseRequirement('Foreign Language', 2, 3),
    ]
    student = make_courses({'English': 4, 'Mathematics': 4, 'Laboratory Science': 3, 'Foreign Language': 3})
    result = check_a_g_requirements(reqs, student)
    assert result.passed == True
    assert len(result.failures) == 0

def test_fail_when_missing_required_course():
    reqs = [
        CourseRequirement('Visual & Performing Arts', 1, 1),
        CourseRequirement('English', 4, 4),
    ]
    student = make_courses({'English': 4})
    result = check_a_g_requirements(reqs, student)
    assert result.passed == False
    assert any('Visual & Performing Arts' in f['subject'] for f in result.failures)

def test_warning_when_below_recommended():
    reqs = [
        CourseRequirement('Mathematics', 3, 4),
    ]
    student = make_courses({'Mathematics': 3})
    result = check_a_g_requirements(reqs, student)
    assert result.passed == True
    assert len(result.warnings) > 0

def test_partial_year_detected():
    reqs = [CourseRequirement('English', 4, 4)]
    student = make_courses({'English': 3.5})
    result = check_a_g_requirements(reqs, student)
    assert result.passed == False

def test_empty_student_fails_all():
    reqs = [CourseRequirement('English', 4, 4), CourseRequirement('Mathematics', 3, 4)]
    student = []
    result = check_a_g_requirements(reqs, student)
    assert result.passed == False
    assert len(result.failures) == 2

def test_uc_ag_requirements_is_list():
    assert len(UC_AG_REQUIREMENTS) == 7
    assert all(isinstance(r, CourseRequirement) for r in UC_AG_REQUIREMENTS)

def test_fuzzy_subject_matching():
    reqs = [CourseRequirement('English / Language Arts', 4, 4)]
    student = make_courses({'English/Language Arts': 4})
    result = check_a_g_requirements(reqs, student)
    assert result.passed == True

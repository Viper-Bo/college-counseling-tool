"""Course requirement compliance checker for university admissions."""
from dataclasses import dataclass, field
from typing import List

@dataclass
class CourseRequirement:
    subject: str
    required_years: float
    recommended_years: float = 0.0

@dataclass
class StudentCourse:
    subject: str
    years: float
    grade_levels: List[int] = field(default_factory=list)
    course_names: List[str] = field(default_factory=list)

@dataclass
class CheckResult:
    passed: bool
    failures: List[dict] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    details: List[dict] = field(default_factory=list)

    def __bool__(self):
        return self.passed


def _match_subject(student_subject: str, req_subject: str) -> bool:
    """Fuzzy match subject names, handling slashes and spaces."""
    s = student_subject.lower().replace(' ', '').replace('/', '').replace('&', 'and')
    r = req_subject.lower().replace(' ', '').replace('/', '').replace('&', 'and')
    return s == r or r in s


def check_a_g_requirements(
    requirements: List[CourseRequirement],
    student_courses: List[StudentCourse]
) -> CheckResult:
    """Check student courses against A-G style requirements."""
    failures = []
    warnings = []
    details = []

    for req in requirements:
        matched = None
        for sc in student_courses:
            if _match_subject(sc.subject, req.subject):
                matched = sc
                break

        detail = {
            'subject': req.subject,
            'required': req.required_years,
            'recommended': req.recommended_years,
            'student_years': matched.years if matched else 0.0,
            'status': 'ok'
        }

        if matched is None:
            detail['status'] = 'missing'
            failures.append({
                'subject': req.subject,
                'reason': f'Missing: {req.subject} (requires {req.required_years} years)'
            })
        elif matched.years < req.required_years:
            detail['status'] = 'insufficient'
            failures.append({
                'subject': req.subject,
                'reason': f'Insufficient: {req.subject} has {matched.years} years, needs {req.required_years}'
            })
        elif matched.years < req.recommended_years:
            detail['status'] = 'warning'
            warnings.append(
                f'{req.subject}: {matched.years} years meets minimum but below recommended {req.recommended_years} years'
            )
        else:
            detail['status'] = 'ok'

        details.append(detail)

    passed = len(failures) == 0
    return CheckResult(passed=passed, failures=failures, warnings=warnings, details=details)


# Pre-defined A-G requirements for UC system
UC_AG_REQUIREMENTS = [
    CourseRequirement('English / Language Arts', 4, 4),
    CourseRequirement('Mathematics', 3, 4),
    CourseRequirement('Laboratory Science', 2, 3),
    CourseRequirement('Social Studies / History', 2, 2),
    CourseRequirement('Foreign Language', 2, 3),
    CourseRequirement('Visual & Performing Arts', 1, 1),
    CourseRequirement('College Prep Elective', 1, 1),
]

# Common US university recommendations (Ivy League / Top 20)
IVY_COURSE_RECOMMENDATIONS = [
    CourseRequirement('English / Language Arts', 4, 4),
    CourseRequirement('Mathematics', 4, 4),
    CourseRequirement('Laboratory Science', 3, 4),
    CourseRequirement('Social Studies / History', 3, 4),
    CourseRequirement('Foreign Language', 3, 4),
]

# Engineering-specific extra requirements
ENGINEERING_COURSE_EXTRAS = [
    CourseRequirement('Mathematics', 4, 4),
    CourseRequirement('Laboratory Science', 3, 4),
]

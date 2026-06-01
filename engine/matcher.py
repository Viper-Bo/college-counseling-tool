"""Matching and recommendation engine."""
from dataclasses import dataclass, field
from typing import List, Optional
from engine.db import query_all
from engine.scorer import ScoreInput, compute_competitiveness_score
from engine.course_checker import (
    StudentCourse, CourseRequirement, check_a_g_requirements,
    UC_AG_REQUIREMENTS, IVY_COURSE_RECOMMENDATIONS, ENGINEERING_COURSE_EXTRAS
)

@dataclass
class StudentProfile:
    gpa: float
    gpa_scale: float = 4.0
    sat: Optional[int] = None
    act: Optional[int] = None
    ielts: Optional[float] = None
    toefl: Optional[int] = None
    duolingo: Optional[int] = None
    ap_count: int = 0
    ap_avg_score: float = 0.0
    ib_total: Optional[int] = None
    ib_hl_scores: Optional[str] = None
    alevel_grades: Optional[str] = None
    curriculum_type: str = ''
    target_countries: List[str] = field(default_factory=list)
    target_majors: List[str] = field(default_factory=list)
    budget_max: float = 200000
    need_scholarship: bool = False
    preferred_region: Optional[str] = None
    preferred_size: Optional[str] = None
    preferred_climate: Optional[str] = None
    student_courses: List[dict] = field(default_factory=list)


@dataclass
class MatchResult:
    university_id: int
    university_name: str
    country: str
    city: str = ''
    lat: float = 0.0
    lon: float = 0.0
    tier: str = ''
    score: float = 0.0
    acceptance_rate: float = 0.0
    gpa_25_75: str = ''
    sat_25_75: str = ''
    act_25_75: str = ''
    ielts_min: float = 0.0
    toefl_min: int = 0
    test_policy: str = ''
    tuition_year: float = 0.0
    living_expenses_year: float = 0.0
    currency: str = 'USD'
    qs_rank: Optional[int] = None
    usnews_rank: Optional[int] = None
    course_check_result: Optional[dict] = None
    gap_details: dict = field(default_factory=dict)
    program_matches: List[dict] = field(default_factory=list)
    exclude_reason: str = ''
    application_deadline: str = ''
    essay_count: int = 1
    website: str = ''


def classify_tier(score: float) -> str:
    """Classify a competitiveness score into safety/match/reach."""
    if score >= 76:
        return 'safety'
    elif score >= 40:
        return 'match'
    else:
        return 'reach'


def _parse_range(range_str):
    """Parse '1500-1570' into (1500, 1570)."""
    if not range_str or range_str == 'N/A':
        return (None, None)
    parts = str(range_str).replace('~', '').replace(',', '').split('-')
    if len(parts) == 2:
        try:
            return (int(parts[0].strip()), int(parts[1].strip()))
        except ValueError:
            try:
                return (float(parts[0].strip()), float(parts[1].strip()))
            except ValueError:
                return (None, None)
    return (None, None)


def _get_course_requirements(country: str, program_category: str) -> List[CourseRequirement]:
    """Get appropriate course requirements based on country and program."""
    if country == 'United States':
        reqs = list(UC_AG_REQUIREMENTS)
        if program_category and 'Engineering' in program_category:
            reqs = [r for r in reqs if r.subject not in ('Mathematics', 'Laboratory Science')]
            reqs.extend(ENGINEERING_COURSE_EXTRAS)
        return reqs
    return []


def run_matching_pipeline(profile: StudentProfile) -> List[MatchResult]:
    """Run the full matching pipeline."""

    conditions = ["1=1"]
    params = []

    if profile.target_countries:
        placeholders = ','.join('?' for _ in profile.target_countries)
        conditions.append(f"u.country IN ({placeholders})")
        params.extend(profile.target_countries)

    query_sql = f"""
        SELECT u.*, ao.*,
               c.tuition_year, c.living_expenses_year, c.currency,
               c.scholarship_available, c.need_blind_international,
               ai.application_system, ai.rd_deadline, ai.essay_count,
               ai.interview_required, ai.application_fee,
               (SELECT r.rank FROM rankings r WHERE r.university_id = u.id AND r.source = 'QS World' LIMIT 1) as qs_rank,
               (SELECT r.rank FROM rankings r WHERE r.university_id = u.id AND r.source = 'US News' LIMIT 1) as usnews_rank
        FROM universities u
        LEFT JOIN admission_overall ao ON ao.university_id = u.id
        LEFT JOIN costs c ON c.university_id = u.id
        LEFT JOIN application_info ai ON ai.university_id = u.id
        WHERE {' AND '.join(conditions)}
        ORDER BY u.name
    """

    universities = query_all(query_sql, params)
    results = []

    for uni in universities:
        # Budget check
        tuition = uni.get('tuition_year') or 0
        living = uni.get('living_expenses_year') or 0
        total_cost = tuition + living
        scholarship_avail = uni.get('scholarship_available', 0)

        if total_cost > 0 and total_cost > profile.budget_max:
            if not scholarship_avail or profile.need_scholarship:
                results.append(MatchResult(
                    university_id=uni['id'], university_name=uni['name'],
                    country=uni['country'], tier='excluded',
                    exclude_reason=f'Over budget: ${total_cost:,.0f}/year > ${profile.budget_max:,.0f}',
                    city=uni.get('city', '') or '', lat=uni.get('lat') or 0, lon=uni.get('lon') or 0,
                    website=uni.get('website', '')
                ))
                continue

        # Course check (for US universities)
        course_check = None
        if profile.student_courses and uni['country'] == 'United States':
            student_courses = [StudentCourse(**sc) for sc in profile.student_courses]
            primary_major = profile.target_majors[0] if profile.target_majors else ''
            requirements = _get_course_requirements(uni['country'], primary_major)
            if requirements:
                course_check = check_a_g_requirements(requirements, student_courses)
                if not course_check.passed:
                    results.append(MatchResult(
                        university_id=uni['id'], university_name=uni['name'],
                        country=uni['country'], tier='excluded',
                        exclude_reason='Course requirements not met: ' +
                            '; '.join(f['reason'] for f in course_check.failures),
                        course_check_result={
                            'passed': False, 'failures': course_check.failures,
                            'warnings': course_check.warnings, 'details': course_check.details
                        },
                        city=uni.get('city', '') or '', lat=uni.get('lat') or 0, lon=uni.get('lon') or 0,
                        website=uni.get('website', '')
                    ))
                    continue

        # Parse ranges
        gpa_25, gpa_75 = _parse_range(uni.get('gpa_25_75', ''))
        sat_25, sat_75 = _parse_range(uni.get('sat_25_75', ''))
        act_25, act_75 = _parse_range(uni.get('act_25_75', ''))

        # Ranking tier
        qs_rank = uni.get('qs_rank')
        tier_num = 5
        if qs_rank:
            if qs_rank <= 10: tier_num = 1
            elif qs_rank <= 30: tier_num = 2
            elif qs_rank <= 50: tier_num = 3
            elif qs_rank <= 100: tier_num = 4

        # Course match percentage
        course_match_pct = 1.0
        if course_check:
            total_details = len(course_check.details)
            ok_count = sum(1 for d in course_check.details if d['status'] == 'ok')
            course_match_pct = ok_count / max(total_details, 1)

        # Compute score
        score_input = ScoreInput(
            student_gpa=profile.gpa,
            gpa_scale=profile.gpa_scale,
            gpa_25=gpa_25 or 3.0,
            gpa_75=gpa_75 or 4.0,
            student_sat=profile.sat,
            sat_25=sat_25,
            sat_75=sat_75,
            student_act=profile.act,
            act_25=act_25,
            act_75=act_75,
            student_ielts=profile.ielts,
            ielts_min=uni.get('ielts_min'),
            student_toefl=profile.toefl,
            toefl_min=uni.get('toefl_min'),
            ap_count=profile.ap_count,
            ap_avg_score=profile.ap_avg_score,
            course_match_pct=course_match_pct,
            acceptance_rate=uni.get('acceptance_rate') or 0.10,
            ranking_tier=tier_num,
        )
        score = compute_competitiveness_score(score_input)
        tier_label = classify_tier(score)

        # Build gap details
        gaps = {}
        if gpa_25 is not None and gpa_75 is not None:
            gaps['gpa'] = {
                'student': profile.gpa,
                'range_25_75': f'{gpa_25}-{gpa_75}',
                'status': 'above' if profile.gpa >= gpa_75 else ('below' if profile.gpa < gpa_25 else 'within')
            }
        if profile.sat and sat_25 and sat_75:
            gaps['sat'] = {
                'student': profile.sat,
                'range_25_75': f'{sat_25}-{sat_75}',
                'status': 'above' if profile.sat >= sat_75 else ('below' if profile.sat < sat_25 else 'within')
            }
        if profile.ielts and uni.get('ielts_min'):
            gaps['ielts'] = {
                'student': profile.ielts,
                'min_required': uni['ielts_min'],
                'status': 'met' if profile.ielts >= uni['ielts_min'] else 'not_met'
            }

        # Program matches
        program_matches = []
        if profile.target_majors:
            major_placeholders = ','.join('?' for _ in profile.target_majors)
            program_matches = query_all(
                f"""SELECT * FROM admission_by_program
                    WHERE university_id = ? AND program_category IN ({major_placeholders})
                    LIMIT 5""",
                [uni['id']] + profile.target_majors
            )

        results.append(MatchResult(
            university_id=uni['id'],
            university_name=uni['name'],
            country=uni['country'],
            city=uni.get('city', '') or '',
            lat=uni.get('lat') or 0.0,
            lon=uni.get('lon') or 0.0,
            tier=tier_label,
            score=score,
            acceptance_rate=uni.get('acceptance_rate') or 0.0,
            gpa_25_75=uni.get('gpa_25_75', ''),
            sat_25_75=uni.get('sat_25_75', ''),
            act_25_75=uni.get('act_25_75', ''),
            ielts_min=uni.get('ielts_min') or 0.0,
            toefl_min=uni.get('toefl_min') or 0,
            test_policy=uni.get('test_policy', ''),
            tuition_year=tuition,
            living_expenses_year=living,
            currency=uni.get('currency', 'USD'),
            qs_rank=qs_rank,
            usnews_rank=uni.get('usnews_rank'),
            course_check_result={
                'passed': course_check.passed if course_check else True,
                'failures': course_check.failures if course_check else [],
                'warnings': course_check.warnings if course_check else [],
                'details': course_check.details if course_check else []
            } if course_check else None,
            gap_details=gaps,
            program_matches=[dict(pm) for pm in program_matches],
            application_deadline=uni.get('rd_deadline', ''),
            essay_count=uni.get('essay_count', 1),
            website=uni.get('website', ''),
        ))

    tier_order = {'safety': 0, 'match': 1, 'reach': 2, 'excluded': 3}
    results.sort(key=lambda r: (tier_order.get(r.tier, 99), -r.score))
    return results

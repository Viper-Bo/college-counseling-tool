"""Student profile input form builder for Streamlit."""
import streamlit as st
from config import (
    COUNTRIES, MAJOR_CATEGORIES, CURRICULUM_TYPES, SUBJECT_AREAS,
    BUDGET_RANGES, SCHOOL_SIZES, LOCATION_TYPES, CLIMATE_TYPES
)
from engine.matcher import StudentProfile


def render_course_matrix(curriculum_type: str):
    """Render a course-by-grade-level input matrix."""
    st.markdown("#### 📚 高中选课记录 (如有)")
    st.caption("仅填写已修或计划修读的课程，空白项会被忽略")

    grade_levels = ['9年级', '10年级', '11年级', '12年级(规划)']
    if 'IBDP' in curriculum_type:
        grade_levels = ['Pre-IB/10年级', 'IBDP Year 1', 'IBDP Year 2']
    elif 'A-Level' in curriculum_type:
        grade_levels = ['IGCSE/10年级', 'AS Year', 'A2 Year']

    subject_rows = SUBJECT_AREAS.copy()
    if 'A-Level' in curriculum_type:
        subject_rows = ['Mathematics', 'Physics', 'Chemistry', 'Biology',
                       'Economics', 'Business', 'Computer Science',
                       'English Literature', 'History', 'Geography',
                       'Psychology', 'Art & Design', 'Foreign Language']

    courses_data = []
    for subject in subject_rows:
        cols = st.columns([1.5] + [2] * len(grade_levels) + [0.8])
        cols[0].markdown(f"**{subject}**")
        total_years = 0
        row_courses = []
        for i, grade in enumerate(grade_levels):
            course = cols[i + 1].text_input(
                f"{subject} {grade}",
                key=f"course_{subject}_{grade}",
                value="",
                placeholder="—",
                label_visibility="collapsed"
            )
            if course and course.strip() not in ('', '—', '-'):
                row_courses.append(course.strip())
                total_years += 1
        cols[-1].markdown(f"*{total_years}年*")

        if row_courses or total_years > 0:
            courses_data.append({
                'subject': subject,
                'years': total_years,
                'courses': row_courses
            })

    return courses_data


def render_profile_form() -> tuple:
    """Render the complete student profile input form. ALL FIELDS OPTIONAL. Returns (profile_data dict, submitted bool)."""
    profile_data = {}

    with st.sidebar:
        st.title("🎓 学生画像")
        st.caption("所有字段均为选填，根据已有信息填写即可")

        # ── Section 1: Basic Info ──
        st.header("基本信息")
        profile_data['student_name'] = st.text_input("学生姓名/代号 (可选)", value="", placeholder="如: Jerry")

        col1, col2 = st.columns(2)
        with col1:
            profile_data['current_grade'] = st.selectbox(
                "当前年级",
                ['(未指定)', '9年级', '10年级', '11年级', '12年级'],
                index=0
            )
        with col2:
            profile_data['graduation_year'] = st.selectbox(
                "毕业年份",
                ['(未指定)', '2026', '2027', '2028', '2029', '2030'],
                index=0
            )

        # ── Section 2: Target ──
        st.header("🌍 目标方向")
        profile_data['target_countries'] = st.multiselect(
            "目标国家/地区 (留空=不限)", COUNTRIES,
            default=[]
        )
        profile_data['target_majors'] = st.multiselect(
            "目标专业方向 (留空=不限)", MAJOR_CATEGORIES,
            default=[]
        )

        # ── Section 3: Curriculum ──
        st.header("📖 课程体系")
        profile_data['curriculum_type'] = st.selectbox(
            "高中课程体系",
            ['(未指定)'] + CURRICULUM_TYPES,
            index=0
        )

        # Course matrix (collapsible)
        with st.expander("📋 高中选课详情 (可选，点击展开)", expanded=False):
            if profile_data['curriculum_type'] != '(未指定)':
                profile_data['student_courses'] = render_course_matrix(profile_data['curriculum_type'])
            else:
                st.caption("请先选择课程体系")
                profile_data['student_courses'] = []

        # ── Section 4: Academic ──
        st.header("📊 学术成绩")
        col1, col2 = st.columns(2)
        with col1:
            gpa_val = st.text_input("GPA (可选)", value="", placeholder="如: 3.8")
            try:
                profile_data['gpa'] = float(gpa_val) if gpa_val else None
            except ValueError:
                st.caption("请输入有效数字")
                profile_data['gpa'] = None
        with col2:
            profile_data['gpa_scale'] = st.selectbox(
                "GPA体系",
                ['(未指定)', 4.0, 4.3, 5.0, 100.0],
                index=0
            )

        profile_data['class_rank'] = st.text_input("年级排名 (可选)", value="", placeholder="如: 5/200 或 top 5%")

        # ── Section 5: Standardized Tests ──
        st.header("📝 标化考试")
        st.caption("填写已有成绩或预估成绩")

        # SAT/ACT (relevant for US/Canada)
        col1, col2 = st.columns(2)
        with col1:
            sat_val = st.text_input("SAT Total (可选)", value="", placeholder="如: 1500")
            try:
                profile_data['sat'] = int(sat_val) if sat_val else None
            except ValueError:
                profile_data['sat'] = None
        with col2:
            act_val = st.text_input("ACT Composite (可选)", value="", placeholder="如: 34")
            try:
                profile_data['act'] = int(act_val) if act_val else None
            except ValueError:
                profile_data['act'] = None

        # AP
        st.markdown("**AP考试 (如有)**")
        col1, col2 = st.columns(2)
        with col1:
            ap_count_val = st.text_input("AP科目数量", value="", placeholder="如: 5")
            try:
                profile_data['ap_count'] = int(ap_count_val) if ap_count_val else 0
            except ValueError:
                profile_data['ap_count'] = 0
        with col2:
            avg_val = st.text_input("AP平均分", value="", placeholder="如: 4.5")
            try:
                profile_data['ap_avg_score'] = float(avg_val) if avg_val else 0.0
            except ValueError:
                profile_data['ap_avg_score'] = 0.0

        profile_data['ap_subjects'] = st.text_area(
            "AP科目及分数 (每行: 科目-分数)",
            value="",
            placeholder="Calculus BC-5\nPhysics C Mechanics-5\nComputer Science A-5",
            height=80
        )

        # A-Level
        st.markdown("**A-Level (如有)**")
        profile_data['alevel_grades'] = st.text_input(
            "A-Level 成绩/预估", value="",
            placeholder="如: A*A*A (Math, Physics, Chemistry)"
        )
        profile_data['alevel_subjects'] = st.text_input(
            "A-Level 科目 (逗号分隔)", value="",
            placeholder="Mathematics, Physics, Chemistry"
        )

        # IBDP
        st.markdown("**IBDP (如有)**")
        col1, col2 = st.columns(2)
        with col1:
            ib_val = st.text_input("IBDP 总分", value="", placeholder="如: 40")
            try:
                profile_data['ib_total'] = int(ib_val) if ib_val else None
            except ValueError:
                profile_data['ib_total'] = None
        with col2:
            profile_data['ib_hl_scores'] = st.text_input(
                "HL科目及分数", value="",
                placeholder="Math AA-7, Physics-7, Chem-6"
            )

        # ── Section 6: Language ──
        st.header("🗣 语言成绩")
        col1, col2, col3 = st.columns(3)
        with col1:
            ielts_val = st.text_input("IELTS (可选)", value="", placeholder="如: 7.5")
            try:
                profile_data['ielts'] = float(ielts_val) if ielts_val else None
            except ValueError:
                profile_data['ielts'] = None
        with col2:
            toefl_val = st.text_input("TOEFL iBT (可选)", value="", placeholder="如: 105")
            try:
                profile_data['toefl'] = int(toefl_val) if toefl_val else None
            except ValueError:
                profile_data['toefl'] = None
        with col3:
            duo_val = st.text_input("Duolingo (可选)", value="", placeholder="如: 130")
            try:
                profile_data['duolingo'] = int(duo_val) if duo_val else None
            except ValueError:
                profile_data['duolingo'] = None

        # ── Section 7: Budget ──
        st.header("💰 预算")
        budget_val = st.text_input("年度预算上限 USD (可选，留空=不限)", value="", placeholder="如: 80000")
        try:
            profile_data['budget_max'] = float(budget_val) if budget_val else 999999
        except ValueError:
            profile_data['budget_max'] = 999999

        profile_data['need_scholarship'] = st.checkbox("需要奖学金/助学金", value=False)

        # ── Section 8: Preferences ──
        st.header("🎯 偏好 (可选)")
        profile_data['preferred_size'] = st.selectbox("学校规模偏好", ['(无偏好)'] + SCHOOL_SIZES, index=0)
        profile_data['preferred_location'] = st.selectbox("地理位置偏好", ['(无偏好)'] + LOCATION_TYPES, index=0)
        profile_data['preferred_climate'] = st.selectbox("气候偏好", ['(无偏好)'] + CLIMATE_TYPES, index=0)

        # ── Submit ──
        st.markdown("---")
        submitted = st.button("🔍 开始匹配", type="primary", use_container_width=True)
        if submitted:
            st.caption("提示：未填写的条件将不会用作筛选，匹配范围会更广")

    return profile_data, submitted


def build_student_profile(form_data: dict) -> StudentProfile:
    """Convert form data dict into a StudentProfile object. Handles missing data gracefully."""
    def _get_float(val):
        if val is None: return 0.0
        try: return float(val)
        except (ValueError, TypeError): return 0.0

    def _get_int(val):
        if val is None: return None
        try: return int(val)
        except (ValueError, TypeError): return None

    # Filter out placeholder values
    gpa_scale_raw = form_data.get('gpa_scale', '(未指定)')
    gpa_scale = gpa_scale_raw if gpa_scale_raw != '(未指定)' else 4.0

    target_countries = form_data.get('target_countries', [])
    target_majors = form_data.get('target_majors', [])

    curriculum_type = form_data.get('curriculum_type', '')
    if curriculum_type == '(未指定)':
        curriculum_type = ''

    preferred_size = form_data.get('preferred_size', '')
    if preferred_size in ('(无偏好)', 'No preference', '(未指定)'):
        preferred_size = ''

    preferred_location = form_data.get('preferred_location', '')
    if preferred_location in ('(无偏好)', 'No preference', '(未指定)'):
        preferred_location = ''

    preferred_climate = form_data.get('preferred_climate', '')
    if preferred_climate in ('(无偏好)', 'No preference', '(未指定)'):
        preferred_climate = ''

    return StudentProfile(
        gpa=form_data.get('gpa') or 0.0,
        gpa_scale=gpa_scale,
        sat=form_data.get('sat'),
        act=form_data.get('act'),
        ielts=form_data.get('ielts'),
        toefl=form_data.get('toefl'),
        duolingo=form_data.get('duolingo'),
        ap_count=form_data.get('ap_count', 0),
        ap_avg_score=form_data.get('ap_avg_score', 0.0) or 0.0,
        ib_total=form_data.get('ib_total'),
        ib_hl_scores=form_data.get('ib_hl_scores') or None,
        alevel_grades=form_data.get('alevel_grades') or None,
        curriculum_type=curriculum_type,
        target_countries=target_countries,
        target_majors=target_majors,
        budget_max=form_data.get('budget_max', 999999),
        need_scholarship=form_data.get('need_scholarship', False),
        preferred_region=preferred_location,
        preferred_size=preferred_size,
        preferred_climate=preferred_climate,
        student_courses=form_data.get('student_courses', []),
    )

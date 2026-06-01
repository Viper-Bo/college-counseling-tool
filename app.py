"""College Counseling Tool v1.0 — Streamlit Main App."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from engine.matcher import run_matching_pipeline, StudentProfile
from engine.db import init_db, query_all
from ui.profile_form import render_profile_form, build_student_profile
from ui.results_display import render_results_table
from ui.map_view import render_map_view

st.set_page_config(
    page_title="升学规划工具 v1.0",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Session State Init ---
if 'results' not in st.session_state:
    st.session_state.results = None
if 'student' not in st.session_state:
    st.session_state.student = None
if 'has_searched' not in st.session_state:
    st.session_state.has_searched = False

@st.cache_resource
def ensure_db():
    init_db()

ensure_db()

# --- Sidebar: Student Profile ---
profile_data, submitted = render_profile_form()

# Show update button if we already have results and user changes something
show_update = st.session_state.has_searched and not submitted
if show_update:
    with st.sidebar:
        st.markdown("---")
        st.caption("⚠️ 左侧条件已修改，点击下方更新结果")
        update_clicked = st.button("🔄 更新匹配结果", type="secondary", use_container_width=True)
        if update_clicked:
            submitted = True  # Force re-run matching

# --- Main Content ---
st.title("🎓 升学规划推荐系统")
st.caption(f"368所大学 · 365条专业记录 · 23个国家 | 数据来源: 各大学官网 + QS/US News")

# Determine what to show
if submitted:
    # Build student profile and run matching
    student = build_student_profile(profile_data)
    with st.spinner("🔍 正在匹配大学..."):
        results = run_matching_pipeline(student)

    st.session_state.results = results
    st.session_state.student = student
    st.session_state.has_searched = True
elif st.session_state.has_searched and st.session_state.results is not None:
    # Use cached results
    results = st.session_state.results
else:
    results = None

# --- Display ---
if results is None:
    # Initial state: show welcome page
    st.info("👈 请在左侧填写学生画像，然后点击 **开始匹配** 按钮。")

    st.markdown("### 📊 当前数据库概况")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        unis = query_all("SELECT COUNT(*) as cnt FROM universities")
        st.metric("收录大学", unis[0]['cnt'] if unis else 0)
    with col2:
        programs = query_all("SELECT COUNT(*) as cnt FROM admission_by_program")
        st.metric("收录专业", programs[0]['cnt'] if programs else 0)
    with col3:
        rankings = query_all("SELECT COUNT(*) as cnt FROM rankings")
        st.metric("排名数据", rankings[0]['cnt'] if rankings else 0)
    with col4:
        countries = query_all("SELECT COUNT(DISTINCT country) as cnt FROM universities")
        st.metric("覆盖国家", countries[0]['cnt'] if countries else 0)

    st.markdown("### 🚀 快速开始")
    st.markdown("""
    1. 在左侧边栏填写学生基本信息（全部选填）
    2. 选择目标国家和专业方向（留空=不限）
    3. 输入已有的学术成绩和标化考试分数
    4. (可选) 展开"高中选课详情"填写各年级课程
    5. 点击 **🔍 开始匹配** 查看推荐结果
    """)
elif not results:
    st.warning("未找到匹配的大学。请调整筛选条件。")
else:
    # Show results persistently
    active_count = sum(1 for r in results if r.tier != 'excluded')
    excluded_count = sum(1 for r in results if r.tier == 'excluded')

    st.markdown(f"### 📊 匹配结果: {active_count} 所大学 (🔴 排除 {excluded_count} 所)")

    tab1, tab2, tab3 = st.tabs(["📊 推荐列表 & 详情", "🗺 地图视图", "📋 选课检查报告"])

    with tab1:
        render_results_table(results)

    with tab2:
        st.markdown("## 🗺 大学分布地图")
        render_map_view(results)

    with tab3:
        st.markdown("## 📋 选课合规检查报告")
        active = [r for r in results if r.tier != 'excluded']
        excluded_courses = [r for r in results if r.tier == 'excluded' and 'Course' in (r.exclude_reason or '')]

        if excluded_courses:
            st.error(f"🚫 以下 {len(excluded_courses)} 所大学因选课不达标被排除:")
            for r in excluded_courses:
                with st.expander(f"🔴 {r.university_name} — {r.exclude_reason}"):
                    if r.course_check_result:
                        for d in r.course_check_result.get('details', []):
                            icon = '✅' if d['status'] == 'ok' else ('⚠️' if d['status'] == 'warning' else '❌')
                            st.markdown(f"{icon} **{d['subject']}**: {d['student_years']}年 / 需要{d['required']}年 (推荐{d['recommended']}年)")

        if active:
            st.markdown("### 所有学校选课检查")
            for r in active:
                if r.course_check_result and (r.course_check_result.get('warnings') or r.course_check_result.get('failures')):
                    with st.expander(f"{r.university_name} - 选课详情"):
                        for d in r.course_check_result.get('details', []):
                            icon = '✅' if d['status'] == 'ok' else ('⚠️' if d['status'] == 'warning' else '❌')
                            st.markdown(f"{icon} **{d['subject']}**: {d['student_years']}年 / 需要{d['required']}年 (推荐{d['recommended']}年)")

        if not excluded_courses and not active:
            st.info("未进行选课检查。(需要填写高中选课矩阵并匹配美国大学)")

st.markdown("---")
st.caption("升学规划工具 v1.0 | 368所大学 · 23国 | 数据来源: 各大学官网 + QS/US News/Niche | 仅供升学规划参考")

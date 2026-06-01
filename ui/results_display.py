"""Results table with filtering and sorting."""
import streamlit as st
import pandas as pd
from ui.detail_card import render_detail_card

def render_results_table(results, key_prefix="main"):
    """Render filterable, sortable results table with detail view."""
    if not results:
        st.warning("暂无匹配结果，请调整筛选条件或学生画像。")
        return []

    st.markdown("## 🏫 推荐结果")

    active_results = [r for r in results if r.tier != 'excluded']
    excluded_results = [r for r in results if r.tier == 'excluded']
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🟢 安全", sum(1 for r in active_results if r.tier == 'safety'))
    with col2:
        st.metric("🟡 匹配", sum(1 for r in active_results if r.tier == 'match'))
    with col3:
        st.metric("🔴 冲刺", sum(1 for r in active_results if r.tier == 'reach'))
    with col4:
        st.metric("⚫ 排除", len(excluded_results))

    st.markdown("### 🔍 筛选与排序")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        tier_filter = st.multiselect(
            "推荐等级", ['safety', 'match', 'reach', 'excluded'],
            default=['safety', 'match', 'reach'],
            format_func=lambda x: {'safety':'🟢 安全','match':'🟡 匹配','reach':'🔴 冲刺','excluded':'⚫ 排除'}[x],
            key=f"{key_prefix}_tier"
        )
    with col2:
        countries = sorted(set(r.country for r in results))
        country_filter = st.multiselect("国家", countries, default=countries, key=f"{key_prefix}_country")
    with col3:
        sort_by = st.selectbox("排序依据", ['匹配度 ↓', 'QS排名 ↓', '学费 ↓', '录取率 ↓'], key=f"{key_prefix}_sort")
    with col4:
        show_excluded = st.checkbox("显示排除结果", value=False, key=f"{key_prefix}_excl")

    filtered = [r for r in results if r.tier in tier_filter and r.country in country_filter]
    if not show_excluded:
        filtered = [r for r in filtered if r.tier != 'excluded']

    if sort_by == '匹配度 ↓':
        filtered.sort(key=lambda r: -r.score)
    elif sort_by == 'QS排名 ↓':
        filtered.sort(key=lambda r: r.qs_rank or 999)
    elif sort_by == '学费 ↓':
        filtered.sort(key=lambda r: r.tuition_year + r.living_expenses_year)
    elif sort_by == '录取率 ↓':
        filtered.sort(key=lambda r: -(r.acceptance_rate or 0))

    table_data = []
    for i, r in enumerate(filtered):
        tier_emoji = {'safety': '🟢', 'match': '🟡', 'reach': '🔴', 'excluded': '⚫'}.get(r.tier, '')
        total_cost = r.tuition_year + r.living_expenses_year
        row = {
            '': tier_emoji,
            '大学': r.university_name,
            '国家': r.country,
            '匹配度': f"{r.score:.0f}",
            'QS排名': f"#{r.qs_rank}" if r.qs_rank else '-',
            '录取率': f"{r.acceptance_rate:.1f}%" if r.acceptance_rate else '-',
            '学费/年': f"${total_cost:,.0f}" if total_cost > 0 else '-',
            'IELTS': f"{r.ielts_min:.1f}" if r.ielts_min else '-',
            '_idx': i,
        }
        # Add program count
        prog_count = len(r.program_matches) if r.program_matches else 0
        row['专业数'] = f"{prog_count}个" if prog_count > 0 else '-'
        table_data.append(row)

    if table_data:
        df = pd.DataFrame(table_data)
        display_cols = ['', '大学', '国家', '匹配度', 'QS排名', '录取率', '专业数', '学费/年', 'IELTS']

        event = st.dataframe(
            df[display_cols],
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            height=min(35 * len(df) + 38, 600),
        )

        st.markdown("---")
        st.markdown("### 📋 详细信息")
        if event.selection and len(event.selection.rows) > 0:
            selected_idx = event.selection.rows[0]
            if selected_idx < len(filtered):
                render_detail_card(filtered[selected_idx])
        else:
            st.info("👆 点击表格中的大学查看详细对比信息")
    else:
        st.info("没有符合条件的大学，请调整筛选条件。")

    return filtered

"""University detail comparison card with improvement suggestions."""
import streamlit as st


def render_detail_card(result):
    """Render an expanded detail card for a matched university."""
    if not result:
        st.info("Select a university to see details")
        return

    tier_emoji = {'safety': '🟢', 'match': '🟡', 'reach': '🔴', 'excluded': '⚫'}
    emoji = tier_emoji.get(result.tier, '⚪')

    st.markdown(f"## {emoji} {result.university_name}")
    st.markdown(f"*{result.city}, {result.country}*")

    if result.website:
        st.markdown(f"[🌐 官方网站]({result.website})")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("匹配度", f"{result.score}/100")
    with col2:
        tier_label = {'safety': '安全 🟢', 'match': '匹配 🟡', 'reach': '冲刺 🔴'}.get(result.tier, result.tier)
        st.metric("推荐等级", tier_label)
    with col3:
        if result.acceptance_rate:
            st.metric("录取率", f"{result.acceptance_rate:.1f}%")
    with col4:
        if result.qs_rank:
            st.metric("QS排名", f"#{result.qs_rank}")
        elif result.usnews_rank:
            st.metric("US News", f"#{result.usnews_rank}")

    # Gap analysis
    st.markdown("### 📊 差距分析")
    if result.gap_details:
        for key, gap in result.gap_details.items():
            if key == 'gpa':
                icon = '✅' if gap['status'] == 'above' else ('⚠️' if gap['status'] == 'within' else '❌')
                st.markdown(f"{icon} **GPA**: 你的 {gap['student']} vs 录取区间 {gap['range_25_75']}")
            elif key == 'sat':
                icon = '✅' if gap['status'] == 'above' else ('⚠️' if gap['status'] == 'within' else '❌')
                st.markdown(f"{icon} **SAT**: 你的 {gap['student']} vs 录取区间 {gap['range_25_75']}")
            elif key == 'act':
                icon = '✅' if gap['status'] == 'above' else ('⚠️' if gap['status'] == 'within' else '❌')
                st.markdown(f"{icon} **ACT**: 你的 {gap['student']} vs 录取区间 {gap['range_25_75']}")
            elif key == 'ielts':
                icon = '✅' if gap['status'] == 'met' else '❌'
                st.markdown(f"{icon} **IELTS**: 你的 {gap['student']} vs 要求 {gap['min_required']}+")
            elif key == 'toefl':
                icon = '✅' if gap['status'] == 'met' else '❌'
                st.markdown(f"{icon} **TOEFL**: 你的 {gap['student']} vs 要求 {gap['min_required']}+")
    else:
        st.caption("*暂无对比数据（学校侧数据不完整）*")

    if result.test_policy:
        st.markdown(f"**标化政策**: {result.test_policy}")

    # --- IMPROVEMENT SUGGESTIONS ---
    suggestions = generate_improvement_suggestions(result)
    if suggestions:
        st.markdown("### 🎯 如何提升匹配度")
        for s in suggestions:
            icon_map = {'critical': '🔴', 'important': '🟡', 'nice': '🟢', 'tip': '💡'}
            icon = icon_map.get(s.get('priority', 'tip'), '💡')
            st.markdown(f"{icon} {s['text']}")

    # Program-specific requirements
    if result.program_matches:
        st.markdown("### 🎯 相关专业录取要求")
        for pm in result.program_matches:
            stars = '⭐' * min(pm.get('competitiveness', 3), 5)
            with st.expander(f"{pm.get('program_name', 'Program')} ({stars})"):
                _show_if(pm, 'alevel_offer', 'A-Level Offer')
                _show_if(pm, 'ib_offer', 'IB Offer')
                _show_if(pm, 'ib_hl_requirements', 'IB HL要求')
                _show_if(pm, 'ap_requirements', 'AP要求')
                _show_if(pm, 'sat_recommendation', 'SAT建议')
                _show_if(pm, 'act_recommendation', 'ACT建议')
                _show_if(pm, 'prerequisites', '必修/推荐科目')
                _show_if(pm, 'admissions_test', '入学考试')
                _show_if(pm, 'notes', '备注')
    else:
        st.info("💡 在侧边栏选择目标专业方向，可以查看该学校的专业录取要求")

    # Cost
    st.markdown("### 💰 费用")
    total_cost = result.tuition_year + result.living_expenses_year
    if total_cost > 0:
        st.markdown(f"- 学费: **${result.tuition_year:,.0f}**/年")
        st.markdown(f"- 生活费: **${result.living_expenses_year:,.0f}**/年")
        st.markdown(f"- 合计: **${total_cost:,.0f}**/年")
    else:
        st.markdown("*费用数据待补充*")

    # Application info
    if result.application_deadline or result.essay_count:
        st.markdown("### 📝 申请信息")
        if result.application_deadline:
            st.markdown(f"- 常规截止: **{result.application_deadline}**")
        if result.essay_count:
            st.markdown(f"- 补充文书: **{result.essay_count}** 篇")

    # Course check
    if result.course_check_result:
        st.markdown("### 📋 选课检查")
        cr = result.course_check_result
        if cr.get('failures'):
            st.error("❌ 以下选课不满足要求:")
            for f in cr['failures']:
                st.markdown(f"- {f['reason']}")
        if cr.get('warnings'):
            st.warning("⚠️ 以下选课需注意:")
            for w in cr['warnings']:
                st.markdown(f"- {w}")
        if not cr.get('failures') and not cr.get('warnings'):
            st.success("✅ 所有选课要求已满足")

    # Exclusion reason
    if result.tier == 'excluded' and result.exclude_reason:
        st.error(f"🚫 排除原因: {result.exclude_reason}")


def _show_if(pm, key, label):
    """Show a field if it exists and has a value."""
    val = pm.get(key, '')
    if val and str(val).strip():
        st.markdown(f"- **{label}**: {val}")


def generate_improvement_suggestions(result):
    """Generate actionable improvement suggestions based on gap analysis."""
    suggestions = []

    # GPA suggestions
    gpa_gap = result.gap_details.get('gpa')
    if gpa_gap:
        parts = gpa_gap.get('range_25_75', '').split('-')
        if len(parts) == 2:
            try:
                gpa_25 = float(parts[0])
                gpa_75 = float(parts[1])
                student_gpa = float(gpa_gap.get('student', 0))
                if student_gpa < gpa_25:
                    suggestions.append({
                        'priority': 'critical',
                        'text': f'**GPA是关键短板**: 当前 {student_gpa} 低于录取区间下限 {gpa_25}。建议将GPA提升至 {gpa_25}+ 以进入录取竞争区间，达到 {gpa_75} 可大幅增加录取概率。'
                    })
                elif student_gpa < gpa_75:
                    suggestions.append({
                        'priority': 'important',
                        'text': f'**GPA可进一步提升**: 当前 {student_gpa} 在录取区间内 ({gpa_25}-{gpa_75})，提升至 {gpa_75}+ 可进入安全区。'
                    })
            except (ValueError, TypeError):
                pass

    # SAT suggestions
    sat_gap = result.gap_details.get('sat')
    if sat_gap:
        parts = sat_gap.get('range_25_75', '').split('-')
        if len(parts) == 2:
            try:
                sat_25 = int(parts[0])
                sat_75 = int(parts[1])
                student_sat = int(sat_gap.get('student', 0))
                if student_sat < sat_25:
                    diff = sat_25 - student_sat
                    suggestions.append({
                        'priority': 'critical',
                        'text': f'**SAT分数不足**: 当前 {student_sat} 低于录取区间 {sat_25}-{sat_75}。建议提升 **{diff}+ 分** 至 {sat_25}+。可重点突破弱项section，考虑SAT备考课程或多次刷分。'
                    })
                elif student_sat < sat_75:
                    diff = sat_75 - student_sat
                    suggestions.append({
                        'priority': 'important',
                        'text': f'**SAT可进一步提升**: 当前 {student_sat} 在录取区间内，提升 **{diff} 分** 至 {sat_75}+ 可达到竞争优势。'
                    })
                elif student_sat > sat_75:
                    suggestions.append({
                        'priority': 'nice',
                        'text': f'**SAT已达竞争优势区**: {student_sat} 超过录取75%分位 {sat_75}，继续保持即可。'
                    })
            except (ValueError, TypeError):
                pass

    # IELTS suggestions
    ielts_gap = result.gap_details.get('ielts')
    if ielts_gap:
        try:
            student_ielts = float(ielts_gap.get('student', 0))
            ielts_min = float(ielts_gap.get('min_required', 0))
            if student_ielts < ielts_min:
                diff = ielts_min - student_ielts
                suggestions.append({
                    'priority': 'critical',
                    'text': f'**IELTS未达标**: 当前 {student_ielts} 低于最低要求 {ielts_min}。需要提升 **{diff:.1f}+ 分**。建议重点提升弱项单项（写作/口语通常是短板），考虑复议或重考。'
                })
            elif student_ielts < ielts_min + 0.5:
                suggestions.append({
                    'priority': 'important',
                    'text': f'**IELTS刚好达标**: {student_ielts} 达到最低要求 {ielts_min} 但竞争力不足。冲刺院校建议 **{ielts_min + 0.5}+**。'
                })
        except (ValueError, TypeError):
            pass

    # TOEFL suggestions
    toefl_gap = result.gap_details.get('toefl')
    if toefl_gap:
        try:
            student_toefl = int(toefl_gap.get('student', 0))
            toefl_min = int(toefl_gap.get('min_required', 0))
            if student_toefl < toefl_min:
                diff = toefl_min - student_toefl
                suggestions.append({
                    'priority': 'critical',
                    'text': f'**TOEFL未达标**: 当前 {student_toefl} 低于最低要求 {toefl_min}。需要提升 **{diff}+ 分**。'
                })
        except (ValueError, TypeError):
            pass

    # Course requirement suggestions
    if result.course_check_result:
        cr = result.course_check_result
        for f in cr.get('failures', []):
            suggestions.append({
                'priority': 'critical',
                'text': f'**选课缺失**: {f.get("reason", "")}。请在12年级加修相关课程或考虑暑期课程补救。'
            })
        for w in cr.get('warnings', []):
            suggestions.append({
                'priority': 'important',
                'text': f'**选课建议加强**: {w}'
            })

    # Test policy note
    if result.test_policy and 'BLIND' in result.test_policy.upper():
        suggestions.append({
            'priority': 'tip',
            'text': f'该校采用 **Test-Blind** 政策 ({result.test_policy})，SAT/ACT分数不会被考量。建议将精力集中在GPA、课程难度和课外活动上。'
        })
    elif result.test_policy and 'OPTIONAL' in result.test_policy.upper():
        suggestions.append({
            'priority': 'tip',
            'text': f'该校目前 **Test-Optional** ({result.test_policy})，不提交SAT/ACT不影响录取。但如果你的分数有竞争力，建议提交。'
        })

    # Budget note
    total_cost = result.tuition_year + result.living_expenses_year
    if total_cost > 70000:
        suggestions.append({
            'priority': 'tip',
            'text': f'年费用约 **${total_cost:,.0f}**，较高。建议关注该校的奖学金/助学金政策，或考虑同档次费用更低的公立大学。'
        })

    # Acceptance rate context
    if result.acceptance_rate and result.acceptance_rate < 10:
        suggestions.append({
            'priority': 'tip',
            'text': f'该校录取率仅 **{result.acceptance_rate:.1f}%**，属于极高竞争。即使条件达标也需要出色的文书和课外活动支撑。强烈建议增加安全校数量。'
        })

    # Sort by priority
    priority_order = {'critical': 0, 'important': 1, 'nice': 2, 'tip': 3}
    suggestions.sort(key=lambda s: priority_order.get(s.get('priority', 'tip'), 99))

    return suggestions

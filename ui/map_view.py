"""Interactive map visualization using Folium."""
import folium
from streamlit_folium import st_folium
import streamlit as st

TIER_COLORS = {
    'safety': 'green',
    'match': 'orange',
    'reach': 'red',
    'excluded': 'gray'
}

def render_map_view(results):
    """Render a Folium map with university markers."""
    if not results:
        st.info("No results to display on map.")
        return

    active = [r for r in results if r.tier != 'excluded']
    if not active:
        st.info("No active results to display on map.")
        return

    lats = [r.lat for r in active if r.lat != 0]
    lons = [r.lon for r in active if r.lon != 0]

    if not lats:
        center_lat, center_lon = 30, 0
    else:
        center_lat = sum(lats) / len(lats)
        center_lon = sum(lons) / len(lons)

    m = folium.Map(location=[center_lat, center_lon], zoom_start=2, tiles='CartoDB positron')

    for r in active:
        if r.lat == 0 and r.lon == 0:
            continue

        tier_emoji = {'safety': '🟢', 'match': '🟡', 'reach': '🔴'}.get(r.tier, '')
        total_cost = r.tuition_year + r.living_expenses_year
        cost_str = f"${total_cost:,.0f}/year" if total_cost > 0 else "N/A"

        popup_html = f"""
        <div style="font-family: sans-serif; width: 250px;">
            <b style="font-size: 14px;">{tier_emoji} {r.university_name}</b><br>
            <small>{r.city}, {r.country}</small><br>
            <hr style="margin: 5px 0;">
            <b>Match:</b> {r.score:.0f}/100<br>
            <b>Accept Rate:</b> {r.acceptance_rate:.1f}%<br>
            <b>QS Rank:</b> #{r.qs_rank if r.qs_rank else '-'}<br>
            <b>Cost:</b> {cost_str}<br>
            {f'<b>SAT:</b> {r.sat_25_75}<br>' if r.sat_25_75 else ''}
        </div>
        """

        color = TIER_COLORS.get(r.tier, 'blue')

        folium.Marker(
            location=[r.lat, r.lon],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{r.university_name} ({r.tier.upper()})",
            icon=folium.Icon(color=color, icon='university', prefix='fa'),
        ).add_to(m)

    st_folium(m, width=1100, height=550, returned_objects=[])

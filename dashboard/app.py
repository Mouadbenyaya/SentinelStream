"""
SentinelStream — Real-Time Sentiment Intelligence Dashboard

A premium Streamlit dashboard with:
  • KPI metric cards
  • Sentiment distribution donut chart
  • Sentiment trend line chart
  • Message volume timeline
  • Live post feed with colour-coded labels
  • Word cloud
  • Multi-keyword comparison
  • Anomaly alerts

Run:  streamlit run dashboard/app.py
"""

import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
from io import BytesIO

from config.settings import Settings
from database.db_manager import DatabaseManager
from analytics.analytics_engine import AnalyticsEngine

# ─── Page Configuration ─────────────────────────────────────
st.set_page_config(
    page_title="SentinelStream — Sentiment Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS for Premium Styling ─────────────────────────
st.markdown("""
<style>
    /* ---------- Global ---------- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    .stApp {
        font-family: 'Inter', sans-serif;
    }

    /* ---------- Sidebar ---------- */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    }
    [data-testid="stSidebar"] .stMarkdown {
        color: #e0e0e0;
    }

    /* ---------- KPI Cards ---------- */
    .kpi-card {
        background: linear-gradient(135deg, #1e1e2f 0%, #2d2d44 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        text-align: center;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(79, 70, 229, 0.2);
    }
    .kpi-value {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #818cf8, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 4px;
    }
    .kpi-label {
        font-size: 0.85rem;
        color: #9ca3af;
        text-transform: uppercase;
        letter-spacing: 1px;
        font-weight: 500;
    }

    /* ---------- Section Headers ---------- */
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #e0e0e0;
        margin: 1rem 0 0.5rem 0;
        padding-bottom: 8px;
        border-bottom: 2px solid rgba(129, 140, 248, 0.3);
    }

    /* ---------- Post Feed ---------- */
    .post-card {
        background: rgba(30, 30, 47, 0.6);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 10px;
        transition: border-color 0.2s ease;
    }
    .post-card:hover {
        border-color: rgba(129, 140, 248, 0.4);
    }
    .post-text {
        font-size: 0.92rem;
        color: #d1d5db;
        margin-bottom: 8px;
        line-height: 1.5;
    }
    .post-meta {
        font-size: 0.78rem;
        color: #6b7280;
    }

    /* ---------- Sentiment Badge ---------- */
    .badge-positive {
        background: linear-gradient(135deg, #059669, #10b981);
        color: white;
        padding: 3px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-negative {
        background: linear-gradient(135deg, #dc2626, #ef4444);
        color: white;
        padding: 3px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-neutral {
        background: linear-gradient(135deg, #4b5563, #6b7280);
        color: white;
        padding: 3px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    /* ---------- Alert Box ---------- */
    .anomaly-alert {
        background: linear-gradient(135deg, rgba(220, 38, 38, 0.15), rgba(239, 68, 68, 0.1));
        border: 1px solid rgba(239, 68, 68, 0.3);
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 10px;
    }
    .anomaly-alert.positive {
        background: linear-gradient(135deg, rgba(5, 150, 105, 0.15), rgba(16, 185, 129, 0.1));
        border-color: rgba(16, 185, 129, 0.3);
    }

    /* ---------- Title ---------- */
    .main-title {
        font-size: 2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #818cf8, #c084fc, #f472b6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    .sub-title {
        font-size: 0.95rem;
        color: #9ca3af;
        margin-top: 0;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ─── Initialise Backend ─────────────────────────────────────
@st.cache_resource
def get_analytics_engine():
    settings = Settings()
    db = DatabaseManager(settings.database_path)
    db.initialize()
    return AnalyticsEngine(db)


engine = get_analytics_engine()

# ─── Sidebar ────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🛡️ SentinelStream")
    st.markdown("*Real-Time Sentiment Intelligence*")
    st.markdown("---")

    # Keyword filter
    available_keywords = engine.db.get_keywords()
    keyword_options = ["All Keywords"] + available_keywords
    selected_keyword = st.selectbox(
        "🔍 Filter by Keyword",
        keyword_options,
        index=0,
    )
    filter_keyword = None if selected_keyword == "All Keywords" else selected_keyword

    st.markdown("---")

    # Auto-refresh
    auto_refresh = st.toggle("⚡ Auto-Refresh", value=True)
    refresh_interval = st.slider(
        "Refresh Interval (sec)", min_value=2, max_value=30, value=5
    )

    st.markdown("---")

    # System health
    health = engine.get_health_summary()
    st.markdown("### 📊 System Status")
    st.metric("Total Posts Analysed", f"{health['total_posts']:,}")
    st.markdown(f"**Status:** `{health['status']}`")
    if health["tracked_keywords"]:
        st.markdown("**Keywords:** " + ", ".join(
            f"`{k}`" for k in health["tracked_keywords"]
        ))

    st.markdown("---")
    st.markdown(
        '<p style="color:#6b7280;font-size:0.75rem;text-align:center;">'
        "SentinelStream v1.0 • M2 Data Science & AI</p>",
        unsafe_allow_html=True,
    )

# ─── Fetch Data ─────────────────────────────────────────────
data = engine.get_dashboard_data(filter_keyword)

# ─── Header ─────────────────────────────────────────────────
st.markdown('<p class="main-title">🛡️ SentinelStream</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-title">Real-Time Sentiment Intelligence Dashboard '
    f'• Last refresh: {datetime.now().strftime("%H:%M:%S")}</p>',
    unsafe_allow_html=True,
)

# ─── KPI Cards ──────────────────────────────────────────────
st.markdown('<p class="section-header">📈 Key Metrics</p>', unsafe_allow_html=True)
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    st.markdown(f"""<div class="kpi-card">
        <div class="kpi-value">{data['total_posts']:,}</div>
        <div class="kpi-label">Total Posts</div>
    </div>""", unsafe_allow_html=True)

with kpi2:
    avg = data["avg_sentiment"]
    color = "#10b981" if avg > 0.05 else "#ef4444" if avg < -0.05 else "#6b7280"
    st.markdown(f"""<div class="kpi-card">
        <div class="kpi-value" style="-webkit-text-fill-color:{color};">{avg:+.3f}</div>
        <div class="kpi-label">Avg Sentiment</div>
    </div>""", unsafe_allow_html=True)

with kpi3:
    dist = data["sentiment_distribution"]
    pos = dist.get("positive", 0)
    total = sum(dist.values()) if dist else 1
    pos_pct = (pos / total * 100) if total > 0 else 0
    st.markdown(f"""<div class="kpi-card">
        <div class="kpi-value" style="-webkit-text-fill-color:#10b981;">{pos_pct:.1f}%</div>
        <div class="kpi-label">Positive Rate</div>
    </div>""", unsafe_allow_html=True)

with kpi4:
    vol = data["volume_per_minute"]
    latest_volume = vol[-1]["volume"] if vol else 0
    st.markdown(f"""<div class="kpi-card">
        <div class="kpi-value">{latest_volume}</div>
        <div class="kpi-label">Posts / Min</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─── Row 1: Distribution + Trend ────────────────────────────
col_dist, col_trend = st.columns([1, 2])

with col_dist:
    st.markdown('<p class="section-header">🎯 Sentiment Distribution</p>', unsafe_allow_html=True)
    dist = data["sentiment_distribution"]
    if dist:
        colors = {"positive": "#10b981", "neutral": "#6366f1", "negative": "#ef4444"}
        fig_dist = go.Figure(data=[go.Pie(
            labels=list(dist.keys()),
            values=list(dist.values()),
            hole=0.55,
            marker=dict(colors=[colors.get(k, "#6b7280") for k in dist.keys()]),
            textfont=dict(size=13, color="white"),
            hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
        )])
        fig_dist.update_layout(
            showlegend=True,
            legend=dict(font=dict(color="#9ca3af", size=12)),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=20, r=20, t=20, b=20),
            height=340,
        )
        st.plotly_chart(fig_dist, use_container_width=True)
    else:
        st.info("No data available yet. Start the pipeline to see results.")

with col_trend:
    st.markdown('<p class="section-header">📉 Sentiment Trend Over Time</p>', unsafe_allow_html=True)
    trend = data["sentiment_trend"]
    if trend:
        df_trend = pd.DataFrame(trend)
        fig_trend = go.Figure()

        # Sentiment line
        fig_trend.add_trace(go.Scatter(
            x=df_trend["minute"],
            y=df_trend["avg_score"],
            mode="lines+markers",
            name="Avg Sentiment",
            line=dict(color="#818cf8", width=2.5),
            marker=dict(size=5),
            fill="tozeroy",
            fillcolor="rgba(129, 140, 248, 0.1)",
            hovertemplate="<b>%{x}</b><br>Score: %{y:.3f}<extra></extra>",
        ))

        # Zero line
        fig_trend.add_hline(
            y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)"
        )

        fig_trend.update_layout(
            xaxis_title="",
            yaxis_title="Sentiment Score",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)", color="#9ca3af"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)", color="#9ca3af",
                       range=[-1, 1]),
            margin=dict(l=40, r=20, t=20, b=40),
            height=340,
            showlegend=False,
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("Waiting for sentiment data…")

# ─── Row 2: Volume + Word Cloud ─────────────────────────────
col_vol, col_wc = st.columns([1, 1])

with col_vol:
    st.markdown('<p class="section-header">📊 Message Volume / Minute</p>', unsafe_allow_html=True)
    vol = data["volume_per_minute"]
    if vol:
        df_vol = pd.DataFrame(vol)
        fig_vol = go.Figure()
        fig_vol.add_trace(go.Bar(
            x=df_vol["minute"],
            y=df_vol["volume"],
            marker=dict(
                color=df_vol["volume"],
                colorscale=[[0, "#312e81"], [0.5, "#6366f1"], [1, "#c084fc"]],
            ),
            hovertemplate="<b>%{x}</b><br>Posts: %{y}<extra></extra>",
        ))
        fig_vol.update_layout(
            xaxis_title="",
            yaxis_title="Posts",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)", color="#9ca3af"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)", color="#9ca3af"),
            margin=dict(l=40, r=20, t=20, b=40),
            height=320,
        )
        st.plotly_chart(fig_vol, use_container_width=True)
    else:
        st.info("Waiting for volume data…")

with col_wc:
    st.markdown('<p class="section-header">☁️ Trending Words</p>', unsafe_allow_html=True)
    word_freq = data["word_frequencies"]
    if word_freq:
        try:
            from wordcloud import WordCloud
            import matplotlib.pyplot as plt

            wc = WordCloud(
                width=800,
                height=400,
                background_color=None,
                mode="RGBA",
                colormap="plasma",
                max_words=80,
                prefer_horizontal=0.7,
                min_font_size=10,
            ).generate_from_frequencies(word_freq)

            fig_wc, ax = plt.subplots(figsize=(10, 5))
            ax.imshow(wc, interpolation="bilinear")
            ax.axis("off")
            fig_wc.patch.set_alpha(0.0)
            st.pyplot(fig_wc, use_container_width=True)
            plt.close(fig_wc)
        except ImportError:
            st.warning("Install `wordcloud` for word cloud visualisation.")
    else:
        st.info("Waiting for word data…")

# ─── Row 3: Keyword Comparison ──────────────────────────────
st.markdown('<p class="section-header">🔀 Keyword Sentiment Comparison</p>', unsafe_allow_html=True)
kw_comp = data["keyword_comparison"]
if kw_comp and len(kw_comp) > 1:
    df_kw = pd.DataFrame(kw_comp)
    fig_kw = go.Figure()

    fig_kw.add_trace(go.Bar(
        name="Positive", x=df_kw["keyword"], y=df_kw["positive"],
        marker_color="#10b981",
    ))
    fig_kw.add_trace(go.Bar(
        name="Neutral", x=df_kw["keyword"], y=df_kw["neutral"],
        marker_color="#6366f1",
    ))
    fig_kw.add_trace(go.Bar(
        name="Negative", x=df_kw["keyword"], y=df_kw["negative"],
        marker_color="#ef4444",
    ))

    fig_kw.update_layout(
        barmode="group",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(color="#9ca3af"),
        yaxis=dict(color="#9ca3af", title="Count",
                   gridcolor="rgba(255,255,255,0.05)"),
        legend=dict(font=dict(color="#9ca3af")),
        margin=dict(l=40, r=20, t=20, b=40),
        height=300,
    )
    st.plotly_chart(fig_kw, use_container_width=True)
elif kw_comp:
    st.info("Add more keywords to see comparison. Currently tracking: " +
            ", ".join(f"`{k['keyword']}`" for k in kw_comp))
else:
    st.info("No keyword data available yet.")

# ─── Row 4: Anomaly Alerts + Live Feed ──────────────────────
col_alert, col_feed = st.columns([1, 2])

with col_alert:
    st.markdown('<p class="section-header">🚨 Anomaly Alerts</p>', unsafe_allow_html=True)
    anomalies = data["anomalies"]
    if anomalies:
        for a in anomalies[-10:]:
            css_class = "positive" if a["type"] == "positive_spike" else ""
            icon = "📈" if a["type"] == "positive_spike" else "📉"
            st.markdown(f"""
            <div class="anomaly-alert {css_class}">
                <strong>{icon} {a['type'].replace('_', ' ').title()}</strong><br>
                <span style="color:#9ca3af;">Time: {a['minute']}</span><br>
                <span>Score: <strong>{a['avg_score']:+.3f}</strong> (z={a['z_score']:+.1f})</span>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align:center;padding:40px;color:#6b7280;">
            <p style="font-size:2rem;">✅</p>
            <p>No anomalies detected.<br>Sentiment is stable.</p>
        </div>""", unsafe_allow_html=True)

with col_feed:
    st.markdown('<p class="section-header">📝 Live Post Feed</p>', unsafe_allow_html=True)
    posts = data["recent_posts"]
    if posts:
        for post in posts[:15]:
            label = post["sentiment_label"]
            badge_class = f"badge-{label}"
            score = post["sentiment_score"]
            source_icon = "🟠" if post.get("source") == "reddit" else "🐦" if post.get("source") == "twitter" else "🤖"

            st.markdown(f"""
            <div class="post-card">
                <div class="post-text">{post['text'][:280]}</div>
                <div class="post-meta">
                    {source_icon} {post.get('source', 'N/A')} •
                    <span class="{badge_class}">{label}</span>
                    ({score:+.3f}) •
                    🏷️ {post.get('keyword', 'N/A')} •
                    🕐 {post.get('timestamp', '')[:16]}
                </div>
            </div>""", unsafe_allow_html=True)
    else:
        st.info("Waiting for posts…")

# ─── Auto-refresh ────────────────────────────────────────────
if auto_refresh:
    import time
    time.sleep(refresh_interval)
    st.rerun()

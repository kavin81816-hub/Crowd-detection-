"""
app.py  —  AI Crowd Intelligence Platform  ★ FINAL CLEAN EDITION ★
Sidebar fix: zero custom CSS on sidebar — theming via config.toml only.
All other fixes: camera (cap.read), Gemini HTML, analytics bugs, smooth video.
"""

import re, os, csv, time, threading, collections
import streamlit as st
import cv2, pandas as pd, numpy as np
from datetime import datetime

from detector        import CrowdDetector
from alarm           import trigger_alarm, save_violation_snapshot
from heatmap         import generate_heatmap, reset_heatmap
from telegram_alert  import send_photo_alert, send_text_alert
from flow            import compute_flow, speed_label, reset_flow
from social_distance import check_social_distance
from loiter          import update_dwell, avg_dwell, reset_loiter
from surge           import update as surge_update, trend as surge_trend, reset_surge
from panic           import update as panic_update, reset_panic
from entry_exit      import update as ee_update, net_occupancy, reset_counter
from density_grid    import draw_density_grid
from analytics       import render_analytics
from gemini_advisor  import get_crowd_advice, reset_advisor

# ── Credentials ────────────────────────────────────────────────────
_BOT_TOKEN = "8771189156:AAFAp8xBOlhfokR7bNjh3Yo5K6-xwcH3Czc"
_CHAT_ID   = "7699346616"

# ── Page config ────────────────────────────────────────────────────
st.set_page_config(
    page_title = "AI Crowd Intelligence Platform",
    page_icon  = "🏟️",
    layout     = "wide",
    initial_sidebar_state = "expanded")   # sidebar ALWAYS open on load

# ══════════════════════════════════════════════════════════════════
#  CSS  — ONLY main area styling, ZERO sidebar CSS
#  Sidebar theming is handled by .streamlit/config.toml
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* Hide streamlit chrome */
#MainMenu {visibility: hidden;}
footer    {visibility: hidden;}
header    {visibility: hidden;}

/* Main content padding */
.block-container {
    padding: 1rem 1.6rem 2rem !important;
    max-width: 100% !important;
}

/* Hide default Streamlit metric in main area only (we use custom HTML cards) */
.main [data-testid="stMetric"] { display: none !important; }

/* ── Ensure sidebar controls (sliders, toggles, inputs) are always visible ── */
[data-testid="stSidebar"] { display: block !important; visibility: visible !important; }
[data-testid="stSidebar"] * { visibility: visible !important; }
[data-testid="stSidebar"] [data-testid="stSlider"] { display: block !important; }
[data-testid="stSidebar"] [data-testid="stSlider"] * { display: revert !important; visibility: visible !important; }
[data-testid="stSidebar"] input[type="range"] { display: block !important; width: 100% !important; opacity: 1 !important; }
[data-testid="stSidebar"] [data-baseweb="slider"] { display: block !important; }
[data-testid="stSidebar"] [data-testid="stThumbValue"] { display: block !important; }

/* ── Hero banner ── */
.hero {
    background: linear-gradient(135deg,#060b18 0%,#131040 50%,#060b18 100%);
    border: 1px solid #2d1f80;
    border-radius: 20px;
    padding: 26px 34px 20px;
    margin-bottom: 14px;
    position: relative;
    overflow: hidden;
}
.hero::after {
    content: '';
    position: absolute;
    inset: 0;
    background:
        radial-gradient(ellipse at 20% 60%, rgba(99,102,241,.16) 0%, transparent 55%),
        radial-gradient(ellipse at 82% 18%, rgba(236,72,153,.10) 0%, transparent 48%);
    pointer-events: none;
}
.hero-title {
    font-size: 2.1rem;
    font-weight: 900;
    letter-spacing: -.03em;
    background: linear-gradient(105deg,#e0e7ff,#c4b5fd,#818cf8,#6366f1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.1;
    margin: 0 0 6px;
}
.hero-sub {
    font-size: .78rem;
    color: #6b7280;
    margin: 0 0 14px;
}
.badges { display: flex; flex-wrap: wrap; gap: 5px; }
.badge  { font-size:.62rem; font-weight:700; padding:3px 9px;
          border-radius:20px; letter-spacing:.06em; white-space:nowrap; }
.bp{background:#1e1b4b;color:#c7d2fe;border:1px solid #4338ca;}
.bb{background:#082040;color:#93c5fd;border:1px solid #1e3a8a;}
.bg{background:#052e16;color:#86efac;border:1px solid #15803d;}
.ba{background:#431407;color:#fcd34d;border:1px solid #b45309;}
.br{background:#450a0a;color:#fca5a5;border:1px solid #b91c1c;}
.bk{background:#1e0534;color:#e879f9;border:1px solid #9333ea;}
.bt{background:#042f2e;color:#5eead4;border:1px solid #0f766e;}
.bo{background:#1a0f00;color:#fdba74;border:1px solid #c2410c;}

/* ── Status bar ── */
.sbar {
    display: flex; align-items: center; gap: 10px;
    background: #06090f; border: 1px solid #1e293b;
    border-radius: 11px; padding: 9px 18px;
    margin-bottom: 12px; flex-wrap: wrap;
}
.dot-live {
    width:8px; height:8px; flex-shrink:0;
    background:#22c55e; border-radius:50%;
    animation: pg 1.6s ease-in-out infinite;
}
.dot-off { width:8px; height:8px; flex-shrink:0; background:#374151; border-radius:50%; }
@keyframes pg {
    0%,100%{box-shadow:0 0 0 2px rgba(34,197,94,.25)}
    50%    {box-shadow:0 0 0 6px rgba(34,197,94,.06)}
}
.sl  { font-size:.68rem; color:#6b7280; white-space:nowrap; }
.sv  { font-size:.75rem; font-weight:700; color:#94a3b8; white-space:nowrap; }
.sd  { color:#374151; }

/* ── Metric cards ── */
.mgrid { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-bottom:10px; }
.mc {
    background:#06090f; border:1px solid #1e293b;
    border-radius:14px; padding:12px 14px 10px;
    position:relative; overflow:hidden;
}
.mc::before {
    content:''; position:absolute;
    top:0; left:0; right:0; height:2.5px;
    border-radius:14px 14px 0 0;
}
.mc-safe::before { background:linear-gradient(90deg,#14532d,#4ade80); }
.mc-mod::before  { background:linear-gradient(90deg,#92400e,#fbbf24); }
.mc-dan::before  { background:linear-gradient(90deg,#991b1b,#f87171); }
.mc-pur::before  { background:linear-gradient(90deg,#5b21b6,#c4b5fd); }
.mc-blu::before  { background:linear-gradient(90deg,#1e3a8a,#93c5fd); }
.mc-pin::before  { background:linear-gradient(90deg,#9d174d,#f9a8d4); }
.mc-tea::before  { background:linear-gradient(90deg,#0f766e,#5eead4); }
.mc-ora::before  { background:linear-gradient(90deg,#9a3412,#fdba74); }
.mc-gry::before  { background:linear-gradient(90deg,#374151,#9ca3af); }
.mi   { font-size:1.1rem; margin-bottom:4px; display:block; }
.ml   { font-size:.60rem; font-weight:700; color:#6b7280; text-transform:uppercase;
        letter-spacing:.10em; margin-bottom:3px; display:block; }
.mv   { font-size:1.75rem; font-weight:800; color:#f1f5f9; line-height:1.05; display:block; }
.mvsm { font-size:.96rem; font-weight:700; color:#f1f5f9; line-height:1.2; display:block; }
.ms   { font-size:.60rem; color:#374151; margin-top:2px; display:block; }

/* ── Capacity gauge ── */
.gw { background:#06090f; border:1px solid #1e293b; border-radius:14px;
      padding:12px 16px; margin-bottom:10px; }
.gl { font-size:.60rem; font-weight:700; color:#6b7280; text-transform:uppercase;
      letter-spacing:.10em; margin-bottom:7px; display:block; }
.gb { background:#0f172a; border-radius:99px; height:13px; overflow:hidden; }
.gf { height:100%; border-radius:99px; transition:width .5s ease; }
.gv { font-size:1.55rem; font-weight:800; color:#f1f5f9; margin-top:4px; display:block; }
.gs { font-size:.80rem; font-weight:500; color:#6b7280; }

/* ── Alert banners ── */
.al-stamp {
    background:linear-gradient(135deg,#3b0000,#5a0000);
    border:1.5px solid #ef4444; border-radius:13px;
    padding:12px 18px; margin:6px 0;
    animation: fl .65s ease-in-out infinite;
}
@keyframes fl {
    0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(239,68,68,0);}
    50%    {opacity:.8;box-shadow:0 0 14px 4px rgba(239,68,68,.25);}
}
.al-dan { background:linear-gradient(135deg,#1c0000,#4a0808);
          border:1px solid #b91c1c; border-radius:13px; padding:12px 18px; margin:6px 0; }
.al-mod { background:linear-gradient(135deg,#1a0d00,#4a2000);
          border:1px solid #b45309; border-radius:13px; padding:12px 18px; margin:6px 0; }
.al-ok  { background:#031a08; border:1px solid #14532d;
          border-radius:13px; padding:9px 18px; margin:6px 0; }
.at  { font-size:.96rem; font-weight:800; color:#fff; margin:0; }
.ab  { font-size:.74rem; margin:3px 0 0; line-height:1.5; }
.abd { color:#fca5a5; } .abm { color:#fde68a; } .abo { color:#86efac; }

/* ── Gemini card ── */
.gem-card {
    background: linear-gradient(140deg,#07041a,#0e0826,#07041a);
    border: 1px solid #3b1f6b; border-radius:16px; padding:18px 20px;
}
.gem-hd {
    display:flex; align-items:center; gap:10px;
    margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid #130a2e;
}
.gem-ic { font-size:1.6rem; }
.gem-ti { font-size:.90rem; font-weight:700; color:#c4b5fd; }
.gem-st { font-size:.64rem; color:#7c3aed; margin-top:2px; }
.gem-bd { font-size:.82rem; line-height:1.8; color:#d1d5db; }
.gem-bd h3      { font-size:.86rem; font-weight:700; color:#a78bfa; margin:14px 0 5px; }
.gem-bd ul      { margin:4px 0 10px 18px; padding:0; }
.gem-bd li      { margin:3px 0; }
.gem-bd strong  { color:#ede9fe; }
.gem-ft {
    margin-top:12px; padding-top:10px; border-top:1px solid #130a2e;
    font-size:.62rem; color:#4c1d95;
    display:flex; justify-content:space-between; flex-wrap:wrap; gap:4px;
}

/* ── Telegram status pills ── */
.tgok { background:#052e16; color:#4ade80; border:1px solid #166534;
        padding:4px 12px; border-radius:20px; font-size:.74rem;
        font-weight:600; display:inline-block; }
.tger { background:#2d0a0a; color:#f87171; border:1px solid #7f1d1d;
        padding:4px 12px; border-radius:20px; font-size:.74rem;
        font-weight:600; display:inline-block; }
.tgof { background:#0a0f18; color:#6b7280; border:1px solid #1e293b;
        padding:4px 12px; border-radius:20px; font-size:.74rem; display:inline-block; }

/* ── Tab labels ── */
[data-testid="stTabs"] [role="tab"] {
    font-size: .68rem !important;
    font-weight: 600 !important;
    padding: 5px 8px !important;
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════
#  SESSION STATE
# ══════════════════════════════════════════════════════════════════
def _ss(k, v):
    if k not in st.session_state:
        st.session_state[k] = v() if callable(v) else v

_ss("detector",           None)
_ss("cap",                None)   # OpenCV VideoCapture — opened once, kept alive
_ss("cap_src",            None)   # tracks which source is open to detect changes
_ss("_last_display_time", 0.0)   # frame timing — persist across reruns
_ss("_display_idx",       0)     # frame counter — persist across reruns
_ss("_read_fail",         0)     # consecutive read failures — persist across reruns
_ss("alert_history",      list)
_ss("last_snap_time",     0.0)
_ss("last_tg_danger",     0.0)
_ss("last_tg_moderate",   0.0)
_ss("last_tg_surge",      0.0)
_ss("last_tg_panic",      0.0)
_ss("last_gemini_time",   0.0)
_ss("gemini_advice",      "")
_ss("gemini_ts",          "Never")
_ss("session_start",      time.time)
_ss("peak_count",         0)
_ss("total_snaps",        0)
_ss("total_tg_sent",      0)
_ss("frame_count",        0)
_ss("tg_last_msg",        "")
_ss("show_gallery",       False)
_ss("last_csv_write",     0.0)
_ss("last_annotated",     None)
_ss("last_count",         0)
_ss("last_boxes",         list)
_ss("last_track_ids",     list)
_ss("surge_active",       False)
_ss("panic_active",       False)
_ss("panic_score",        0.0)
_ss("panic_level",        "CALM")
_ss("avg_dwell_s",        0.0)
_ss("crowd_speed",        0.0)
_ss("crowd_trend",        "Collecting data...")
_ss("total_entries",      0)
_ss("total_exits",        0)
_ss("net_occupancy",      0)
_ss("violations_now",     0)
_ss("loiterers_now",      0)
_ss("surge_msg",          "")
_ss("panic_msg",          "")
_ss("_last_banner_key",   None)
_ss("_last_tg_msg",       "")
_ss("_last_metric_idx",   -999)
_ss("_last_chart_idx",    -999)
if "history_data" not in st.session_state:
    st.session_state.history_data = collections.deque(maxlen=300)


# ══════════════════════════════════════════════════════════════════
#  SIDEBAR  — pure Streamlit native, NO custom CSS on sidebar
# ══════════════════════════════════════════════════════════════════
with st.sidebar:
    st.title("🏟️ Crowd Intelligence")
    st.caption("Professional Edition v4.1")
    st.divider()

    # ── Video Source ──────────────────────────────────────────────
    st.subheader("📷 Video Source")
    src_val = st.text_input(
        "Camera or File Path", value="0",
        help="0 = webcam | 1 = second camera | C:\\crowd.mp4 | rtsp://IP/stream")
    _src = src_val.strip()
    if not _src:         VIDEO_SOURCE = 0
    elif _src.isdigit(): VIDEO_SOURCE = int(_src)
    else:                VIDEO_SOURCE = _src

    st.divider()

    # ── Core Controls ─────────────────────────────────────────────
    st.subheader("⚙️ Core Controls")
    run_system    = st.toggle("🟢 Start Monitoring",            value=False)
    use_tracking  = st.toggle("🔵 Person Tracking with IDs",    value=True)
    show_heatmap  = st.toggle("🔥 Density Heatmap",             value=False)
    show_flow     = st.toggle("🌊 Optical Flow Vectors",        value=False)
    show_grid     = st.toggle("🟩 Density Zone Grid",           value=False)
    enable_alarm  = st.toggle("🔔 Audio Alarm on Danger",       value=True)
    enable_entry  = st.toggle("🚪 Entry and Exit Counter",      value=False)

    st.divider()

    # ── Safety Modules ────────────────────────────────────────────
    st.subheader("🛡️ Safety Modules")
    enable_social = st.toggle("📏 Social Distancing",           value=False)
    social_dist   = st.slider("Min Safe Distance (pixels)",
                               40, 250, 80, disabled=not enable_social)
    enable_loiter = st.toggle("⏱️ Loitering Detection",        value=False)
    loiter_thresh = st.slider("Loiter Threshold (seconds)",
                               10, 180, 30, disabled=not enable_loiter)
    enable_surge  = st.toggle("⚡ Crowd Surge Detector",       value=True)
    enable_panic  = st.toggle("🆘 Panic and Stampede",         value=True)

    st.divider()

    # ── Risk Thresholds ───────────────────────────────────────────
    st.subheader("⚠️ Risk Thresholds")
    SAFE_LIMIT       = st.number_input("🟢 Safe Maximum People",     value=10,  min_value=1)
    MODERATE_LIMIT   = st.number_input("🟡 Moderate Maximum People", value=25,  min_value=2)
    DANGER_THRESHOLD = st.number_input("🔴 Danger Threshold People", value=26,  min_value=3)
    MAX_CAPACITY     = st.number_input("🏟️ Venue Maximum Capacity",  value=100, min_value=10)
    CONFIDENCE       = st.slider("AI Detection Confidence",  0.10, 0.95, 0.40, 0.05)
    SNAP_COOLDOWN    = st.slider("Snapshot Cooldown (seconds)", 5, 120, 15)

    st.divider()

    # ── Monitoring Zone (ROI) ─────────────────────────────────────
    st.subheader("🟦 Monitoring Zone")
    use_roi = st.toggle("Enable Custom Zone (ROI)", value=False)
    roi     = None
    if use_roi:
        ca, cb = st.columns(2)
        roi = (int(ca.number_input("X1", 0, 3840, 50,  key="rx1")),
               int(cb.number_input("Y1", 0, 2160, 50,  key="ry1")),
               int(ca.number_input("X2", 0, 3840, 600, key="rx2")),
               int(cb.number_input("Y2", 0, 2160, 400, key="ry2")))

    st.divider()

    # ── Gemini AI ─────────────────────────────────────────────────
    st.subheader("🤖 Gemini AI Advisor")
    enable_gemini   = st.toggle("🧠 Enable Gemini AI Advisor",  value=True)
    gemini_cooldown = st.slider("AI Advice Refresh (seconds)",  30, 300, 60)
    if st.button("🔄 Get AI Advice Now"):
        st.session_state.last_gemini_time = 0.0

    st.divider()

    # ── Telegram ──────────────────────────────────────────────────
    st.subheader("📲 Telegram Alerts")
    TG_TOKEN   = _BOT_TOKEN.replace(" ", "").strip()
    TG_CHAT_ID = _CHAT_ID.strip()
    _tok_ok    = bool(re.match(r"^\d+:[A-Za-z0-9_-]{30,}$", TG_TOKEN))

    if _tok_ok:
        st.success("✅ @Crowdanalysis_bot connected\n📬 Chat ID: 7699346616")
    else:
        st.error("❌ Bot token invalid")

    TG_LOCATION       = st.text_input("📍 Location Label", value="Main Entrance")
    TG_COOLDOWN       = st.slider("Alert Cooldown (seconds)", 15, 300, 30)
    enable_tg         = st.toggle("📤 Send Telegram Alerts",        value=True)
    tg_danger_photo   = st.toggle("🚨 Danger Level Sends Photo",    value=True)
    tg_moderate_photo = st.toggle("⚠️ Moderate Level Sends Photo",  value=True)

    if st.button("🧪 Send Test Alert to Telegram"):
        with st.spinner("Sending..."):
            ok, msg = send_text_alert(TG_TOKEN, TG_CHAT_ID, 0, "TEST", TG_LOCATION)
        st.success("✅ Sent! Check Telegram.") if ok else st.error(f"❌ {msg}")

    st.divider()

    # ── Utilities ─────────────────────────────────────────────────
    st.subheader("🔧 Utilities")
    u1, u2 = st.columns(2)
    if u1.button("🔄 Reset All"):
        for k in ["peak_count","total_snaps","total_tg_sent","alert_history",
                  "last_tg_danger","last_tg_moderate","last_tg_surge","last_tg_panic",
                  "last_snap_time","surge_active","panic_active","panic_score",
                  "panic_level","avg_dwell_s","crowd_speed","total_entries","total_exits",
                  "net_occupancy","gemini_advice","last_gemini_time","surge_msg",
                  "panic_msg","violations_now","loiterers_now","tg_last_msg",
                  "_last_banner_key","_last_tg_msg",
                  "_last_display_time","_display_idx","_read_fail"]:  # ← new keys
            v = st.session_state.get(k)
            if k == "alert_history":    st.session_state[k] = []
            elif isinstance(v, float):  st.session_state[k] = 0.0
            elif isinstance(v, int):    st.session_state[k] = 0
            elif isinstance(v, bool):   st.session_state[k] = False
            else:                       st.session_state[k] = ""
        st.session_state.session_start    = time.time()
        st.session_state.history_data     = collections.deque(maxlen=300)
        st.session_state._last_metric_idx = -999
        st.session_state._last_chart_idx  = -999
        st.session_state.crowd_trend      = "Collecting data..."
        reset_heatmap(); reset_flow(); reset_loiter()
        reset_surge();   reset_panic(); reset_counter(); reset_advisor()
        st.rerun()

    if u2.button("🖼️ Gallery"):
        st.session_state.show_gallery = not st.session_state.show_gallery
        st.rerun()

    st.markdown(
        "<div style='margin-top:12px;text-align:center;"
        "font-size:.60rem;color:#374151;'>"
        "Powered by YOLOv8 · Gemini AI · Streamlit"
        "</div>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════
def predict_next(history, steps=30):
    h = list(history); n = min(len(h), 60)
    if n < 5: return [h[-1]] * steps if h else [0] * steps
    x = np.arange(n, dtype=float); y = np.array(h[-n:], dtype=float)
    return np.clip(np.polyval(np.polyfit(x, y, 1),
                   np.arange(n, n+steps, dtype=float)), 0, None).tolist()


def _log(msg: str):
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state.alert_history.insert(0, f"[{ts}]  {msg}")
    if len(st.session_state.alert_history) > 200:
        st.session_state.alert_history = st.session_state.alert_history[:200]


def _tg_photo_bg(count, risk, frame):
    fc = frame.copy()
    def _go():
        ok, msg = send_photo_alert(TG_TOKEN, TG_CHAT_ID, fc, count, risk, TG_LOCATION)
        if ok:
            st.session_state.total_tg_sent += 1
            _log(f"📲 Telegram photo — {risk} — {count} people")
        st.session_state.tg_last_msg = msg
    threading.Thread(target=_go, daemon=True).start()


def _tg_text_bg(count, risk):
    def _go():
        ok, msg = send_text_alert(TG_TOKEN, TG_CHAT_ID, count, risk, TG_LOCATION)
        if ok:
            st.session_state.total_tg_sent += 1
            _log(f"📲 Telegram text — {risk} — {count} people")
        st.session_state.tg_last_msg = msg
    threading.Thread(target=_go, daemon=True).start()


def _gemini_bg(count, risk, panic_score, panic_level, spd,
               violations, loiterers, avg_dwell, surge_active, trend,
               entries, exits, net_occ):
    def _go():
        ok, adv = get_crowd_advice(
            person_count=count, risk_level=risk,
            panic_score=panic_score, panic_level=panic_level,
            crowd_speed=spd, violations=violations,
            loiterers=loiterers, avg_dwell_s=avg_dwell,
            surge_active=surge_active, trend=trend,
            total_entries=entries, total_exits=exits,
            net_occupancy=net_occ, max_capacity=MAX_CAPACITY,
            location=TG_LOCATION, safe_limit=SAFE_LIMIT,
            danger_threshold=DANGER_THRESHOLD)
        if ok:
            st.session_state.gemini_advice    = adv
            st.session_state.last_gemini_time = time.time()
            st.session_state.gemini_ts        = datetime.now().strftime("%H:%M:%S")
            _log(f"🤖 Gemini refreshed — {count} people — {risk}")
    threading.Thread(target=_go, daemon=True).start()


def _cap_color(p):
    if p >= 90: return "linear-gradient(90deg,#991b1b,#f87171)"
    if p >= 70: return "linear-gradient(90deg,#92400e,#fbbf24)"
    if p >= 50: return "linear-gradient(90deg,#155e75,#22d3ee)"
    return              "linear-gradient(90deg,#14532d,#4ade80)"


def mc(icon, label, value, sub="", cc="mc-gry"):
    return (f'<div class="mc {cc}"><span class="mi">{icon}</span>'
            f'<span class="ml">{label}</span><span class="mv">{value}</span>'
            f'<span class="ms">{sub}</span></div>')


def mcsm(icon, label, value, sub="", cc="mc-gry"):
    return (f'<div class="mc {cc}"><span class="mi">{icon}</span>'
            f'<span class="ml">{label}</span><span class="mvsm">{value}</span>'
            f'<span class="ms">{sub}</span></div>')


def _advice_to_html(text: str) -> str:
    """Convert Gemini markdown to clean HTML — properly closes all tags."""
    import html as _h
    out = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            out.append("<br>")
        elif s.startswith("######"): out.append(f"<h3>{_h.escape(s[6:].strip())}</h3>")
        elif s.startswith("#####"):  out.append(f"<h3>{_h.escape(s[5:].strip())}</h3>")
        elif s.startswith("####"):   out.append(f"<h3>{_h.escape(s[4:].strip())}</h3>")
        elif s.startswith("###"):    out.append(f"<h3>{_h.escape(s[3:].strip())}</h3>")
        elif s.startswith("##"):     out.append(f"<h3>{_h.escape(s[2:].strip())}</h3>")
        elif s.startswith("#"):      out.append(f"<h3>{_h.escape(s[1:].strip())}</h3>")
        elif s.startswith(("- ", "* ")):
            body = re.sub(r"\*\*(.+?)\*\*",
                          lambda m: f"<strong>{_h.escape(m.group(1))}</strong>",
                          s[2:])
            out.append(f"<li>{body}</li>")
        else:
            body = re.sub(r"\*\*(.+?)\*\*",
                          lambda m: f"<strong>{_h.escape(m.group(1))}</strong>",
                          s)
            out.append(f"<p style='margin:3px 0'>{body}</p>")
    return "\n".join(out)


# ── CSV log ────────────────────────────────────────────────────────
CSV_FILE = "crowd_data_log.csv"
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="") as _f:
        csv.writer(_f).writerow([
            "Timestamp","Count","Risk","Violations","Loiterers",
            "SpeedPxFrame","PanicScore","PanicLevel",
            "Entries","Exits","NetOccupancy"])


# ══════════════════════════════════════════════════════════════════
#  HERO BANNER
# ══════════════════════════════════════════════════════════════════
uptime_s   = int(time.time() - st.session_state.session_start)
uptime_str = f"{uptime_s//3600:02d}h {(uptime_s%3600)//60:02d}m {uptime_s%60:02d}s"

st.markdown(f"""
<div class="hero">
  <h1 class="hero-title">🏟️ AI Crowd Intelligence Platform</h1>
  <p class="hero-sub">Real-Time Crowd Density · Panic Detection · Safety Monitoring ·
  Gemini AI Advisory · Predictive Alerts · Telegram Integration</p>
  <div class="badges">
    <span class="badge bp">YOLOv8 Nano Detection</span>
    <span class="badge bb">ByteTrack Person Tracking</span>
    <span class="badge bg">Optical Flow Vectors</span>
    <span class="badge ba">Crowd Surge Detector</span>
    <span class="badge br">Panic and Stampede Detector</span>
    <span class="badge bk">Gemini AI Advisor</span>
    <span class="badge bt">Entry and Exit Counter</span>
    <span class="badge bp">Social Distancing Monitor</span>
    <span class="badge bg">Loitering Detection</span>
    <span class="badge bb">Telegram Photo Alerts</span>
    <span class="badge ba">Density Zone Grid</span>
    <span class="badge br">Historical Analytics</span>
    <span class="badge bo">CSV and JSON Export</span>
    <span class="badge bk">Snapshot Gallery</span>
  </div>
</div>""", unsafe_allow_html=True)

# ── Status bar ─────────────────────────────────────────────────────
dot  = '<span class="dot-live"></span>' if run_system else '<span class="dot-off"></span>'
stat = ("<b style='color:#22c55e;'>MONITORING LIVE</b>" if run_system
        else "<b style='color:#4b5563;'>SYSTEM OFFLINE</b>")
st.markdown(f"""
<div class="sbar">
  {dot}&nbsp;{stat}
  <span class="sd">|</span>
  <span class="sl">Uptime</span><span class="sv">{uptime_str}</span>
  <span class="sd">|</span>
  <span class="sl">Session Peak</span>
  <span class="sv">{st.session_state.peak_count} people</span>
  <span class="sd">|</span>
  <span class="sl">Snapshots</span>
  <span class="sv">{st.session_state.total_snaps}</span>
  <span class="sd">|</span>
  <span class="sl">Telegram Sent</span>
  <span class="sv">{st.session_state.total_tg_sent}</span>
  <span class="sd">|</span>
  <span class="sl">Gemini AI</span>
  <span class="sv">{"Active ✓" if enable_gemini else "Off"}</span>
  <span class="sd">|</span>
  <span class="sl">Bot</span><span class="sv">@Crowdanalysis_bot</span>
</div>""", unsafe_allow_html=True)

ph_row1  = st.empty()
ph_row2  = st.empty()
ph_gauge = st.empty()

# ── Main layout ────────────────────────────────────────────────────
left_col, right_col = st.columns([13, 9], gap="medium")

with left_col:
    st.markdown("**📹 Live Camera Feed**")
    ph_video  = st.empty()
    ph_banner = st.empty()
    ph_tgmsg  = st.empty()

with right_col:
    (tab_trend, tab_pred, tab_safety,
     tab_gem, tab_log, tab_an) = st.tabs([
        "📈 Crowd Trend", "🔮 AI Forecast",
        "🛡️ Safety Intel", "🤖 Gemini Advisor",
        "📜 Alert Log",   "📊 Analytics"])
    with tab_trend:  ph_chart  = st.empty()
    with tab_pred:   ph_pred   = st.empty(); ph_pred_c = st.empty()
    with tab_safety: ph_safety = st.empty()
    with tab_gem:    ph_gem_st = st.empty(); ph_gem_bd = st.empty()
    with tab_log:    ph_log    = st.empty()
    with tab_an:     render_analytics()

if st.session_state.show_gallery:
    st.divider()
    st.markdown("#### 🖼️ Snapshot Gallery")
    snaps = (sorted([f for f in os.listdir("snapshots") if f.endswith(".jpg")],
                    reverse=True)
             if os.path.isdir("snapshots") else [])
    if snaps:
        gc = st.columns(4)
        for i, s in enumerate(snaps[:20]):
            gc[i%4].image(f"snapshots/{s}", caption=s, width=320)
    else:
        st.info("No snapshots saved yet.")


# ══════════════════════════════════════════════════════════════════
#  OFFLINE STATE
# ══════════════════════════════════════════════════════════════════
if not run_system:
    ph_row1.markdown(
        '<div class="mgrid">'
        + mc("👥","People Count","—","Monitoring offline","mc-gry")
        + mc("🚦","Risk Level","OFFLINE","Toggle Start Monitoring","mc-gry")
        + mc("📈","Session Peak",str(st.session_state.peak_count),"people","mc-blu")
        + mc("🏟️","Capacity Used","—",f"Max: {MAX_CAPACITY}","mc-gry")
        + "</div>", unsafe_allow_html=True)
    ph_row2.markdown(
        '<div class="mgrid">'
        + mcsm("🌊","Crowd Speed","—","","mc-gry")
        + mcsm("⚡","Surge Status","—","","mc-gry")
        + mcsm("🆘","Panic Score","—","/ 100","mc-gry")
        + mcsm("🚪","Entry / Exit","—","","mc-gry")
        + "</div>", unsafe_allow_html=True)
    ph_gauge.markdown("""
    <div class="gw"><span class="gl">🏟️  Venue Capacity</span>
      <div class="gb"><div class="gf"
        style="width:0%;background:linear-gradient(90deg,#14532d,#4ade80)">
      </div></div>
      <span class="gv">— % <span class="gs">System Offline</span></span>
    </div>""", unsafe_allow_html=True)
    ph_tgmsg.markdown(
        '<span class="tgof">⏸ Offline — toggle Start Monitoring in sidebar</span>',
        unsafe_allow_html=True)
    with tab_gem:
        ph_gem_st.info("🤖 Gemini AI ready. Start monitoring to receive advice.")
    st.stop()


# ══════════════════════════════════════════════════════════════════
#  LOAD DETECTOR
# ══════════════════════════════════════════════════════════════════
if st.session_state.detector is None:
    _info = st.empty()
    _info.info("⏳ Loading YOLOv8 Nano model — takes 30-90 seconds on first run...")
    try:
        st.session_state.detector = CrowdDetector()
        _info.empty()
    except Exception as _e:
        _info.empty()
        st.error("❌ Model failed to load.")
        st.code("del yolov8n.pt\npython fix_model.py\nstreamlit run app.py",
                language="bash")
        st.markdown("📥 [Download yolov8n.pt manually](https://github.com/"
                    "ultralytics/assets/releases/download/v8.3.0/yolov8n.pt)")
        with st.expander("Error details"): st.exception(_e)
        st.stop()


# ══════════════════════════════════════════════════════════════════
#  OPEN CAMERA  (stored in session_state — opened only once)
# ══════════════════════════════════════════════════════════════════
def _is_real_camera(frm) -> bool:
    """Return False for mostly-black/virtual-camera placeholder frames."""
    if frm is None: return False
    # A real camera frame has meaningful pixel variance.
    # Iriun virtual camera dummy frames have stddev ~10.75. Real cameras > 20.
    gray = cv2.cvtColor(frm, cv2.COLOR_BGR2GRAY)
    return float(gray.std()) > 15.0


def _open_cam(src):
    """Try DSHOW → MSMF → ANY backends for Windows compatibility.
    Aggressively skips 'Iriun Webcam' virtual cameras by default."""
    
    # Fast paths for non-integer sources (e.g. RTSP, paths)
    if not isinstance(src, int):
        cap = cv2.VideoCapture(src, cv2.CAP_ANY)
        if cap.isOpened(): return cap
        return None

    backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    
    # Force bypass Iriun for index 0 and 1, test up to index 4
    test_indices = [src] + [i for i in range(5) if i != src]
    
    for idx in test_indices:
        for b in backends:
            try:
                cap = cv2.VideoCapture(idx, b)
                if not cap.isOpened():
                    cap.release(); continue
                
                for _ in range(8): cap.read() # flush
                ret, frm = cap.read()
                
                # Critical fix: Ignore virtual cams showing black/logo screens
                is_real = _is_real_camera(frm)
                
                if ret and is_real:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    cap.set(cv2.CAP_PROP_FPS,          30)
                    cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)
                    if idx != src:
                        st.warning(f"⚠️ Switched to camera {idx} automatically to bypass virtual webcam.")
                    return cap
                cap.release()
            except Exception:
                pass
    return None


# ── Manage camera lifecycle in session_state ─────────────────────
# Source changed? Release old camera and open the new one.
if st.session_state.cap_src != VIDEO_SOURCE:
    if st.session_state.cap is not None:
        try: st.session_state.cap.release()
        except Exception: pass
    st.session_state.cap     = None
    st.session_state.cap_src = VIDEO_SOURCE

# Camera not yet open or was released — open it now.
if st.session_state.cap is None or not st.session_state.cap.isOpened():
    _spin = st.empty()
    _spin.info("🎥 Opening camera — please wait...")
    st.session_state.cap = _open_cam(VIDEO_SOURCE)
    _spin.empty()

if st.session_state.cap is None:
    st.error(
        f"❌ Cannot open camera: `{VIDEO_SOURCE}`\n\n"
        "**Fixes to try:**\n"
        "- Close Zoom, Teams, Skype or any other app using the webcam\n"
        "- Restart this app after closing those apps\n"
        "- Try camera source `1` or `2` in the sidebar\n"
        "- For a video file enter the full path e.g. `C:\\\\crowd.mp4`\n"
        "- Check Windows Privacy → Camera → allow apps access")
    st.stop()

cap = st.session_state.cap

MAX_FPS      = 15
DETECT_EVERY = 2
METRIC_EVERY = 5
CHART_EVERY  = 20
DISPLAY_W    = 640

frame_intv   = 1.0 / MAX_FPS
detect_skip  = 0
entry_line_y = None
# Use session_state for timing so it persists across Streamlit reruns
last_display_time = st.session_state._last_display_time
display_idx       = st.session_state._display_idx


# ══════════════════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════════════════
while True:
    ret, raw = cap.read()
    if not ret or raw is None:
        st.session_state._read_fail += 1
        if st.session_state._read_fail <= 20:
            time.sleep(0.05); continue
        # Too many consecutive failures — camera lost
        st.session_state.cap = None  # force reopen next run
        st.warning("⚠️ Camera stopped. Refresh the page to reconnect.")
        break
    st.session_state._read_fail = 0

    now  = time.time()
    wait = frame_intv - (now - last_display_time)
    if wait > 0.003:
        time.sleep(max(wait - 0.002, 0)); continue

    elapsed = now - last_display_time
    last_display_time = now
    st.session_state._last_display_time = now   # persist for next rerun
    fps_val  = min(1.0 / max(elapsed, 0.001), 99.0)
    display_idx += 1
    st.session_state._display_idx = display_idx
    st.session_state.frame_count += 1

    # Resize — guard against zero-width frames
    h0, w0 = raw.shape[:2]
    if w0 == 0 or h0 == 0:
        continue
    disp = (cv2.resize(raw, (DISPLAY_W, max(1, int(h0*DISPLAY_W/w0))),
                       interpolation=cv2.INTER_LINEAR)
            if w0 != DISPLAY_W else raw.copy())
    frame_rgb = cv2.cvtColor(disp, cv2.COLOR_BGR2RGB)
    if entry_line_y is None:
        entry_line_y = frame_rgb.shape[0] // 2

    # YOLO
    detect_skip += 1
    if detect_skip >= DETECT_EVERY or st.session_state.last_annotated is None:
        detect_skip = 0
        ann, boxes, count, tids = st.session_state.detector.detect(
            frame_rgb, confidence=CONFIDENCE,
            use_tracking=use_tracking, roi=roi)
        st.session_state.last_annotated = ann
        st.session_state.last_count     = count
        st.session_state.last_boxes     = boxes
        st.session_state.last_track_ids = tids
    else:
        ann   = st.session_state.last_annotated
        count = st.session_state.last_count
        boxes = st.session_state.last_boxes
        tids  = st.session_state.last_track_ids

    # Overlays
    if show_grid    and boxes: ann = draw_density_grid(ann, boxes, max(1, DANGER_THRESHOLD//8))
    if show_flow:
        ann, cspd, _ = compute_flow(ann)
        st.session_state.crowd_speed = cspd
    if show_heatmap and boxes: ann = generate_heatmap(ann, boxes)
    crowd_speed = st.session_state.crowd_speed

    violations = 0
    if enable_social and len(boxes) > 1:
        ann, violations, _ = check_social_distance(ann, boxes, social_dist)
        st.session_state.violations_now = violations

    loiterers = 0
    if enable_loiter and tids:
        ann, lids, dmap = update_dwell(ann, boxes, tids, loiter_thresh)
        loiterers = len(lids)
        st.session_state.loiterers_now = loiterers
        st.session_state.avg_dwell_s   = avg_dwell(dmap)

    total_entries = st.session_state.total_entries
    total_exits   = st.session_state.total_exits
    if enable_entry and tids:
        ann, _, _, total_entries, total_exits = ee_update(
            ann, boxes, tids, line_y=entry_line_y)
        st.session_state.total_entries  = total_entries
        st.session_state.total_exits    = total_exits
        st.session_state.net_occupancy  = net_occupancy()

    surge_msg = st.session_state.surge_msg
    if enable_surge:
        is_surge, _, s_msg = surge_update(count)
        if s_msg: surge_msg = s_msg; st.session_state.surge_msg = s_msg
        if is_surge and not st.session_state.surge_active:
            st.session_state.surge_active = True
            _log(f"⚡ SURGE — {s_msg}")
            if enable_tg and _tok_ok and now - st.session_state.last_tg_surge >= TG_COOLDOWN:
                st.session_state.last_tg_surge = now
                _tg_photo_bg(count, "SURGE", ann)
        elif not is_surge:
            st.session_state.surge_active = False

    panic_score = st.session_state.panic_score
    panic_level = st.session_state.panic_level
    panic_msg   = st.session_state.panic_msg
    if enable_panic:
        is_panic, panic_score, panic_level, p_msg = panic_update(
            count, crowd_speed, DANGER_THRESHOLD)
        st.session_state.panic_score = panic_score
        st.session_state.panic_level = panic_level
        if p_msg: panic_msg = p_msg; st.session_state.panic_msg = p_msg
        if is_panic and not st.session_state.panic_active:
            st.session_state.panic_active = True
            _log(f"🆘 {p_msg}")
            if enable_tg and _tok_ok and now - st.session_state.last_tg_panic >= TG_COOLDOWN:
                st.session_state.last_tg_panic = now
                _tg_photo_bg(count, f"PANIC — {panic_level}", ann)
        elif not is_panic:
            st.session_state.panic_active = False

    st.session_state.crowd_trend = surge_trend(30)

    hh, ww = ann.shape[:2]
    cv2.putText(ann, f"FPS:{fps_val:.0f}", (ww-78, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255,220,0), 2, cv2.LINE_AA)
    cv2.putText(ann, datetime.now().strftime("%Y-%m-%d  %H:%M:%S"),
                (8, hh-8), cv2.FONT_HERSHEY_SIMPLEX,
                0.36, (130,130,130), 1, cv2.LINE_AA)

    risk = ("DANGEROUS" if count >= DANGER_THRESHOLD
            else "MODERATE" if count >= MODERATE_LIMIT
            else "SAFE")
    if count > st.session_state.peak_count:
        st.session_state.peak_count = count
    st.session_state.history_data.append(count)
    hist = list(st.session_state.history_data)

    trigger_alarm(DANGER_THRESHOLD, count, enable_alarm)

    if risk in ("DANGEROUS","MODERATE"):
        if now - st.session_state.last_snap_time >= SNAP_COOLDOWN:
            snap = save_violation_snapshot(ann, count, risk)
            _log(f"📸 Snapshot — {count} people — {risk}")
            st.session_state.total_snaps   += 1
            st.session_state.last_snap_time = now

    if enable_tg and _tok_ok and TG_CHAT_ID:
        if risk == "DANGEROUS" and now - st.session_state.last_tg_danger >= TG_COOLDOWN:
            st.session_state.last_tg_danger = now
            if tg_danger_photo: _tg_photo_bg(count,"DANGEROUS",ann)
            else: _tg_text_bg(count,"DANGEROUS")
        elif risk == "MODERATE" and now - st.session_state.last_tg_moderate >= TG_COOLDOWN*2:
            st.session_state.last_tg_moderate = now
            if tg_moderate_photo: _tg_photo_bg(count,"MODERATE",ann)
            else: _tg_text_bg(count,"MODERATE")

    if (enable_gemini
            and (now - st.session_state.last_gemini_time) >= gemini_cooldown):
        st.session_state.last_gemini_time = now
        _gemini_bg(count, risk, panic_score, panic_level,
                   speed_label(crowd_speed), violations, loiterers,
                   st.session_state.avg_dwell_s, st.session_state.surge_active,
                   st.session_state.crowd_trend, total_entries, total_exits,
                   st.session_state.net_occupancy)

    if now - st.session_state.last_csv_write >= 1.0:
        st.session_state.last_csv_write = now
        with open(CSV_FILE,"a",newline="") as _f:
            csv.writer(_f).writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                count,risk,violations,loiterers,
                f"{crowd_speed:.2f}",f"{panic_score:.1f}",panic_level,
                total_entries,total_exits,st.session_state.net_occupancy])

    # ── Video (JPEG for speed) ────────────────────────────────────
    ok_enc, jpg = cv2.imencode(".jpg", cv2.cvtColor(ann, cv2.COLOR_RGB2BGR),
                               [cv2.IMWRITE_JPEG_QUALITY, 82])
    if ok_enc:
        ph_video.image(jpg.tobytes(), width=660)   # fixed width — use_container_width deprecated in v1.36+
    else:
        ph_video.image(ann, channels="RGB", width=660)

    # ── Banner (state-diff) ───────────────────────────────────────
    bkey = (st.session_state.panic_active, st.session_state.surge_active,
            risk, count // 5)
    if st.session_state._last_banner_key != bkey:
        st.session_state._last_banner_key = bkey
        if st.session_state.panic_active:
            ph_banner.markdown(f"""<div class="al-stamp">
              <p class="at">🆘 {panic_level} ALERT — IMMEDIATE ACTION REQUIRED</p>
              <p class="ab abd">{panic_msg} · Score:{panic_score:.0f}/100 · {count} people</p>
            </div>""", unsafe_allow_html=True)
        elif st.session_state.surge_active:
            ph_banner.markdown(f"""<div class="al-dan">
              <p class="at">⚡ CROWD SURGE DETECTED</p>
              <p class="ab abd">{surge_msg}</p>
            </div>""", unsafe_allow_html=True)
        elif risk == "DANGEROUS":
            ph_banner.markdown(f"""<div class="al-dan">
              <p class="at">🚨 CRITICAL — {count} People Detected</p>
              <p class="ab abd">Danger threshold {DANGER_THRESHOLD} breached.
              Deploy security immediately.</p>
            </div>""", unsafe_allow_html=True)
        elif risk == "MODERATE":
            ph_banner.markdown(f"""<div class="al-mod">
              <p class="at">⚠️ WARNING — {count} People Detected</p>
              <p class="ab abm">Approaching danger. Monitor closely.</p>
            </div>""", unsafe_allow_html=True)
        else:
            ph_banner.markdown(f"""<div class="al-ok">
              <p class="at" style="font-size:.80rem;color:#4ade80;">
              ✅ Normal — {count} People — All Systems Monitoring</p>
            </div>""", unsafe_allow_html=True)

    # ── TG pill (state-diff) ──────────────────────────────────────
    tg_msg = st.session_state.tg_last_msg
    if tg_msg != st.session_state._last_tg_msg:
        st.session_state._last_tg_msg = tg_msg
        if tg_msg:
            cls = "tgok" if "✅" in tg_msg else "tger"
            ph_tgmsg.markdown(f'<span class="{cls}">{tg_msg}</span>',
                              unsafe_allow_html=True)

    # ── Metrics (every 5 frames) ──────────────────────────────────
    if display_idx - st.session_state._last_metric_idx >= METRIC_EVERY:
        st.session_state._last_metric_idx = display_idx
        cap_pct = min(count / max(MAX_CAPACITY,1) * 100, 100)
        ri  = {"SAFE":"🟢","MODERATE":"🟡","DANGEROUS":"🔴"}.get(risk,"")
        rc  = {"SAFE":"mc-safe","MODERATE":"mc-mod","DANGEROUS":"mc-dan"}.get(risk,"mc-gry")
        pc  = "mc-dan" if panic_score>=70 else "mc-mod" if panic_score>=40 else "mc-safe"
        ccc = "mc-dan" if cap_pct>=90 else "mc-mod" if cap_pct>=70 else "mc-blu"
        nd  = st.session_state.net_occupancy if enable_entry else count

        ph_row1.markdown(
            '<div class="mgrid">'
            + mc("👥","People Count",str(count),
                 f"Peak: {st.session_state.peak_count}",rc)
            + mc("🚦","Risk Level",f"{ri} {risk}",
                 f"Threshold: {DANGER_THRESHOLD}",rc)
            + mc("🏟️","Venue Capacity",f"{cap_pct:.0f}%",
                 f"{count} of {MAX_CAPACITY}",ccc)
            + mc("📸","Snaps and Alerts",str(st.session_state.total_snaps),
                 f"📲 {st.session_state.total_tg_sent} Telegram sent","mc-pur")
            + "</div>", unsafe_allow_html=True)

        ph_row2.markdown(
            '<div class="mgrid">'
            + mcsm("🌊","Crowd Speed",speed_label(crowd_speed),
                   f"{crowd_speed:.1f} px/frame","mc-tea")
            + mcsm("⚡","Surge Status",
                   "SURGE 🔴" if st.session_state.surge_active else "Normal 🟢",
                   st.session_state.crowd_trend,"mc-ora")
            + mcsm("🆘","Panic Score",f"{panic_score:.0f} / 100",panic_level,pc)
            + mcsm("🚪","Entry / Exit",
                   f"In:{total_entries}  Out:{total_exits}",
                   f"Net: {nd}","mc-pin")
            + "</div>", unsafe_allow_html=True)

        ph_gauge.markdown(f"""
        <div class="gw">
          <span class="gl">🏟️ Venue Capacity — {TG_LOCATION}</span>
          <div class="gb"><div class="gf"
            style="width:{cap_pct:.1f}%;background:{_cap_color(cap_pct)}">
          </div></div>
          <span class="gv">{cap_pct:.1f}%
            <span class="gs"> — {count} of {MAX_CAPACITY} people</span>
          </span>
        </div>""", unsafe_allow_html=True)

    # ── Charts + panels (every 20 frames) ────────────────────────
    if display_idx - st.session_state._last_chart_idx >= CHART_EVERY and len(hist)>3:
        st.session_state._last_chart_idx = display_idx

        ph_chart.line_chart(pd.DataFrame({
            "People Count":     hist,
            "Moderate Limit":   [MODERATE_LIMIT]   * len(hist),
            "Danger Threshold": [DANGER_THRESHOLD]  * len(hist),
        }), height=255)

        if len(hist) >= 6:
            w = hist[-60:]; fut = predict_next(w, 30); nw = len(w)
            ph_pred.area_chart(pd.DataFrame({
                "Recent Count": pd.Series(w,   index=range(nw)),
                "AI Forecast":  pd.Series(fut, index=range(nw, nw+len(fut))),
            }), height=215)
            fv   = int(fut[min(9, len(fut)-1)])
            icon = "🔴" if fv>=DANGER_THRESHOLD else "🟡" if fv>=SAFE_LIMIT else "🟢"
            ph_pred_c.markdown(
                f"**{icon} Forecast +10 frames: {fv} people — "
                f"{'DANGER' if fv>=DANGER_THRESHOLD else 'MODERATE' if fv>=SAFE_LIMIT else 'SAFE'}**")

        dw  = st.session_state.avg_dwell_s
        trn = st.session_state.crowd_trend
        ph_safety.markdown(f"""
### 🛡️ Safety Intelligence Report
| Metric | Value | Status |
|---|---|---|
| 📏 Distance Violations | **{violations}** | {'🔴 Alert' if violations>0 else '🟢 Clear'} |
| ⏱️ Active Loiterers | **{loiterers} people** | {'🟡 Monitor' if loiterers>0 else '🟢 Clear'} |
| ⏳ Avg Dwell Time | **{dw:.0f} seconds** | {'🟡 Elevated' if dw>60 else '🟢 Normal'} |
| 🌊 Crowd Speed | **{speed_label(crowd_speed)}** | {'🔴 Rushing' if crowd_speed>7 else '🟢 Normal'} |
| ⚡ Surge Status | **{'ACTIVE' if st.session_state.surge_active else 'Normal'}** | {'🔴 Alert' if st.session_state.surge_active else '🟢 Clear'} |
| 🆘 Panic Score | **{panic_score:.0f} / 100** | {'🔴 '+panic_level if panic_score>=50 else '🟢 Calm'} |
| 📊 Crowd Trend | **{trn}** | — |
| 🚪 Entries / Exits | **{total_entries} / {total_exits}** | — |
| 🏟️ Net Occupancy | **{st.session_state.net_occupancy}** | {'🔴 High' if st.session_state.net_occupancy>=DANGER_THRESHOLD else '🟢 OK'} |
| 📸 Snapshots | **{st.session_state.total_snaps}** | — |
| 📲 Telegram Alerts | **{st.session_state.total_tg_sent}** | — |
| 🤖 Gemini Updated | **{st.session_state.gemini_ts}** | {'🟢 Active' if enable_gemini else '⚫ Off'} |""")

        advice = st.session_state.gemini_advice
        age    = int(now - st.session_state.last_gemini_time)
        if advice:
            ph_gem_st.markdown(
                f"*🤖 Updated {age}s ago · Refreshes every {gemini_cooldown}s · Gemini 1.5 Flash*")
            ph_gem_bd.markdown(f"""
<div class="gem-card">
  <div class="gem-hd">
    <span class="gem-ic">🤖</span>
    <div>
      <div class="gem-ti">Gemini AI Crowd Management Advisor</div>
      <div class="gem-st">Situation analysis · Action plans · Contingency strategies</div>
    </div>
  </div>
  <div class="gem-bd">{_advice_to_html(advice)}</div>
  <div class="gem-ft">
    <span>📍 {TG_LOCATION} · 👥 {count} people · 🚦 {risk}</span>
    <span>⏱ {st.session_state.gemini_ts}</span>
  </div>
</div>""", unsafe_allow_html=True)
        elif enable_gemini:
            ph_gem_st.info(
                "⏳ Gathering situation data — "
                "AI advice will appear shortly...")

        logs = st.session_state.alert_history
        ph_log.code(
            "\n".join(logs[:30]) if logs
            else "No alerts yet — all systems monitoring normally.")


# Camera is kept alive in session_state — do NOT release here.
# It will be released automatically when the source changes (see camera lifecycle code above).

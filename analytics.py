"""
analytics.py — Historical Analytics Dashboard
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Bugs fixed:
  1. Line 66: ([c] for c in ...) was a GENERATOR → list concat TypeError
     Fixed: [c for c in ...] — proper list comprehension
  2. Lambda in groupby agg produced multi-index columns → crash on .columns=
     Fixed: compute danger_events separately, then join
  3. risk_col used after potential re-filter of df without re-computing
     Fixed: risk_col recomputed from filtered df
  4. hr.idxmax() crashed when hr was empty after date filter
     Fixed: added explicit empty-check
  5. PanicScore chart crashed if column had NaN values
     Fixed: dropna before chart
"""

import os
import streamlit as st
import pandas as pd
from datetime import datetime

CSV_FILE = "crowd_data_log.csv"


def render_analytics():
    st.markdown("## 📊 Historical Analytics Dashboard")

    # ── Load CSV ───────────────────────────────────────────────────
    if not os.path.exists(CSV_FILE):
        st.info("No data yet — start monitoring to begin logging.")
        return

    try:
        df = pd.read_csv(CSV_FILE)
    except Exception as e:
        st.error(f"Cannot read log file: {e}")
        return

    # ── Validate required columns ──────────────────────────────────
    if "Timestamp" not in df.columns:
        st.error("CSV is missing the Timestamp column.")
        return
    if "Count" not in df.columns:
        st.error("CSV is missing the Count column.")
        return

    # ── Parse timestamps ───────────────────────────────────────────
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    df = df.dropna(subset=["Timestamp"])

    if df.empty:
        st.info("Log file has no valid data yet.")
        return

    df = df.sort_values("Timestamp").reset_index(drop=True)

    # ── Date range filter ──────────────────────────────────────────
    col1, col2 = st.columns(2)
    start_date = col1.date_input("From date", value=df["Timestamp"].min().date())
    end_date   = col2.date_input("To date",   value=df["Timestamp"].max().date())

    mask = (
        (df["Timestamp"].dt.date >= start_date) &
        (df["Timestamp"].dt.date <= end_date)
    )
    df = df[mask].copy()

    if df.empty:
        st.warning("No data in the selected date range.")
        return

    # ── Recompute risk_col from FILTERED df (bug fix #3) ──────────
    risk_col = df["Risk"] if "Risk" in df.columns else pd.Series(
        ["UNKNOWN"] * len(df), index=df.index
    )

    # ── Summary metrics ────────────────────────────────────────────
    st.markdown("### 📌 Summary Statistics")
    s1, s2, s3, s4, s5 = st.columns(5)
    s1.metric("Total Records",   len(df))
    s2.metric("Peak Count",      int(df["Count"].max()))
    s3.metric("Average Count",   f"{df['Count'].mean():.1f}")
    s4.metric("Danger Events",   int((risk_col == "DANGEROUS").sum()))
    s5.metric("Moderate Events", int((risk_col == "MODERATE").sum()))
    st.divider()

    # ── Crowd count over time ──────────────────────────────────────
    st.markdown("### 📈 Crowd Count Over Time")
    ts = df.set_index("Timestamp")[["Count"]].copy()
    ts["Rolling Avg (10)"] = ts["Count"].rolling(10, min_periods=1).mean()
    st.area_chart(ts, height=270)

    # ── Risk distribution ──────────────────────────────────────────
    if "Risk" in df.columns:
        st.markdown("### 🥧 Risk Level Distribution")
        rc = (df["Risk"]
              .value_counts()
              .rename_axis("Risk")
              .reset_index(name="Records")
              .set_index("Risk"))
        st.bar_chart(rc, height=200)

    # ── Busiest hours ──────────────────────────────────────────────
    st.markdown("### 🕐 Busiest Hours of Day")
    df["Hour"] = df["Timestamp"].dt.hour
    hr = df.groupby("Hour")["Count"].mean().rename("Avg Count")
    st.bar_chart(hr, height=200)

    # ── Top 10 peak events ─────────────────────────────────────────
    st.markdown("### 🚨 Top 10 Peak Events")

    # BUG FIX #1: list comprehension (not generator expression)
    extra_cols = [c for c in ["Risk", "PanicScore", "PanicLevel"]
                  if c in df.columns]
    top_cols   = ["Timestamp", "Count"] + extra_cols
    top        = df.nlargest(10, "Count")[top_cols].copy()
    top["Timestamp"] = top["Timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    st.dataframe(top, hide_index=True)

    # ── Panic score over time ──────────────────────────────────────
    if "PanicScore" in df.columns:
        st.markdown("### 🆘 Panic Score Over Time")
        # BUG FIX #5: drop NaN before charting
        ps = (df.set_index("Timestamp")[["PanicScore"]]
                .dropna()
                .copy())
        if not ps.empty:
            st.line_chart(ps, height=200)

    # ── Daily summary ──────────────────────────────────────────────
    st.markdown("### 📅 Daily Summary")
    df["Date"] = df["Timestamp"].dt.date

    # BUG FIX #2: no lambda in agg — compute danger separately
    daily_base = df.groupby("Date").agg(
        Peak    =("Count", "max"),
        Average =("Count", "mean"),
        Records =("Count", "count"),
    ).round(1)

    if "Risk" in df.columns:
        danger_counts = (
            df[df["Risk"] == "DANGEROUS"]
            .groupby("Date")
            .size()
            .rename("Danger Events")
        )
        daily = daily_base.join(danger_counts, how="left")
        daily["Danger Events"] = daily["Danger Events"].fillna(0).astype(int)
    else:
        daily = daily_base

    st.dataframe(daily)

    # ── Export ─────────────────────────────────────────────────────
    st.divider()
    st.markdown("### 📥 Export Data")
    e1, e2 = st.columns(2)
    ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    e1.download_button(
        "⬇️ Download CSV",
        df.to_csv(index=False).encode("utf-8"),
        f"crowd_log_{ts_str}.csv",
        "text/csv",
    )
    e2.download_button(
        "⬇️ Download JSON",
        df.to_json(orient="records", date_format="iso").encode("utf-8"),
        f"crowd_log_{ts_str}.json",
        "application/json",
    )

    # ── Auto-generated insight ─────────────────────────────────────
    st.markdown("### 🤖 Auto-Generated Insight")

    # BUG FIX #4: safe idxmax with empty-check
    peak_hour = int(hr.idxmax()) if (not hr.empty and hr.max() > 0) else 0
    d_pct     = (risk_col == "DANGEROUS").mean() * 100

    st.info(
        f"**Period:** {start_date}  →  {end_date}\n\n"
        f"- **Busiest hour:** {peak_hour:02d}:00 – {peak_hour+1:02d}:00\n"
        f"- **Average crowd:** {df['Count'].mean():.1f} people\n"
        f"- **Peak recorded:** {int(df['Count'].max())} people\n"
        f"- **Time in DANGER:** {d_pct:.1f}% of all readings\n"
        f"- **Total records logged:** {len(df)}"
    )

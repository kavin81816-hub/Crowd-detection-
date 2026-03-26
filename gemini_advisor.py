"""
gemini_advisor.py — Gemini 1.5 Flash AI Crowd Management Advisor
Fixed: no module-level mutable state (Streamlit hot-reload safe).
Cooldown managed by caller via session_state.
"""
import requests
from datetime import datetime

_KEY = "AIzaSyDH4XAZiV-F98ddxAzDVeaZf8rpor1maTg"
_URL = (f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-1.5-flash:generateContent?key={_KEY}")


def get_crowd_advice(person_count,risk_level,panic_score,panic_level,
                     crowd_speed,violations,loiterers,avg_dwell_s,
                     surge_active,trend,total_entries,total_exits,
                     net_occupancy,max_capacity,location,
                     safe_limit,danger_threshold)->tuple:
    """
    Returns (success:bool, advice_text:str).
    Caller is responsible for cooldown via session_state.
    """
    cap_pct=round(person_count/max(max_capacity,1)*100,1)
    prompt=f"""You are an expert AI Crowd Safety Advisor for a real-time crowd monitoring system.

=== LIVE SITUATION REPORT ===
Timestamp         : {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Location          : {location}
People Detected   : {person_count}
Risk Level        : {risk_level}
Venue Capacity    : {cap_pct}% used ({person_count}/{max_capacity} people)
Safe Limit        : {safe_limit} | Danger Threshold: {danger_threshold}

=== SAFETY METRICS ===
Panic Score       : {panic_score:.1f}/100 ({panic_level})
Crowd Speed       : {crowd_speed}
Surge Active      : {"YES — SURGE DETECTED" if surge_active else "No"}
Crowd Trend       : {trend}
Distance Violations: {violations}
Active Loiterers  : {loiterers}
Average Dwell     : {avg_dwell_s:.0f}s
Entries / Exits   : {total_entries} / {total_exits} (Net: {net_occupancy})

Respond with EXACTLY these 6 sections. Be direct, specific, actionable. No fluff.

## 🔍 Situation Analysis
2-3 sentences assessing what is happening RIGHT NOW based on the numbers above.

## 🚨 Immediate Actions (Next 5 Minutes)
- Action 1: [specific, who does what]
- Action 2:
- Action 3:
- Action 4:

## 📋 30-Minute Implementation Plan
- Step 1:
- Step 2:
- Step 3:
- Step 4:

## 🔄 Contingency Plans
- **Plan A — If crowd increases:** [specific action]
- **Plan B — If panic or surge:** [specific action]
- **Plan C — If crowd stabilises:** [specific action]

## ✅ Safety Protocols to Activate Now
- Protocol 1:
- Protocol 2:
- Protocol 3:

## 📊 Predicted Outcome
1-2 sentences: what happens in 10 minutes WITHOUT action vs WITH action.
"""
    payload={
        "contents":[{"parts":[{"text":prompt}]}],
        "generationConfig":{"temperature":0.25,"maxOutputTokens":1000},
        "safetySettings":[
            {"category":"HARM_CATEGORY_HARASSMENT","threshold":"BLOCK_NONE"},
            {"category":"HARM_CATEGORY_HATE_SPEECH","threshold":"BLOCK_NONE"},
            {"category":"HARM_CATEGORY_SEXUALLY_EXPLICIT","threshold":"BLOCK_NONE"},
            {"category":"HARM_CATEGORY_DANGEROUS_CONTENT","threshold":"BLOCK_NONE"},
        ],
    }
    try:
        r=requests.post(_URL,json=payload,timeout=22)
        d=r.json()
        if "candidates" in d and d["candidates"]:
            return True,d["candidates"][0]["content"]["parts"][0]["text"]
        if "error" in d:
            return False,f"❌ Gemini error: {d['error'].get('message','Unknown')}"
        return False,"❌ Gemini returned empty response."
    except requests.exceptions.Timeout:
        return False,"❌ Gemini timeout — check internet."
    except Exception as e:
        return False,f"❌ Gemini failed: {e}"


def reset_advisor():
    pass  # state is in session_state now, nothing to clear here

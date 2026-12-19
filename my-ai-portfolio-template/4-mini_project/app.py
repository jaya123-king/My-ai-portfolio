import os
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

import ai
import core

load_dotenv()
SAMPLE = Path(__file__).parent / "data" / "appointments.csv"

st.set_page_config(page_title="Clinic No-Show Analyzer", page_icon="📅", layout="wide")


def get_api_key():
    try:
        key = st.secrets["GROQ_API_KEY"]
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


def heatmap_fig(rate, counts):
    text = [["No appts" if counts.loc[d, s] == 0 else f"{rate.loc[d, s]:.1f}%<br>n={int(counts.loc[d, s])}"
             for s in rate.columns] for d in rate.index]
    fig = go.Figure(go.Heatmap(z=rate.values.astype(float), x=list(rate.columns), y=list(rate.index),
                               text=text, texttemplate="%{text}", colorscale="Reds",
                               colorbar=dict(title="No-show %"), hoverongaps=False))
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=30, b=10))
    return fig


st.title("📅 Clinic Appointment No-Show Analyzer")
st.caption("Use synthetic or fully anonymised data only. Do not upload real patient records. "
           "The AI receives aggregated figures only and never gives medical advice.")

up = st.file_uploader("Upload appointments.csv", type=["csv"])
use_sample = st.checkbox("Use the bundled sample CSV instead", value=False)
if up is None and not use_sample:
    st.info("Upload a CSV, or tick the box above to try the sample data.")
    st.stop()

try:
    df, warns = core.load_and_validate(up if up is not None else SAMPLE)
except core.DataError as e:
    st.error(str(e))
    st.stop()
for w in warns:
    st.warning(w)

c1, c2, c3 = st.columns(3)
c1.metric("Appointments", len(df))
c2.metric("No-shows", int(df["is_no_show"].sum()))
c3.metric("Overall no-show rate", f"{core.overall_rate(df)}%")
with st.expander("Data preview", expanded=False):
    st.dataframe(df[core.REQUIRED_COLUMNS].head(50), use_container_width=True)

tab1, tab2, tab3 = st.tabs(["No-show rates", "Heatmap", "AI insights"])

with tab1:
    for col, title in [("weekday", "By weekday"), ("time_slot", "By time slot"),
                       ("lead_bucket", "By booking lead time"), ("sms_sent", "By SMS reminder sent"),
                       ("department", "By department")]:
        st.subheader(title)
        t = core.rate_by(df, col, drop_empty=(col == "weekday"))
        left, right = st.columns([1, 2])
        left.dataframe(t, hide_index=True, use_container_width=True)
        right.bar_chart(t.set_index(col)["no_show_rate"].fillna(0))
        if (t["appointments"] == 0).any():
            st.caption("Groups with no appointments show a blank rate (not 0%).")

with tab2:
    rate, counts = core.heatmap_tables(df)
    st.plotly_chart(heatmap_fig(rate, counts), use_container_width=True)
    st.caption("Cells marked 'No appts' have no appointments. Small n = less reliable.")

with tab3:
    sig = int(core.pd.util.hash_pandas_object(df[core.REQUIRED_COLUMNS].astype(str)).sum())
    if st.session_state.get("sig") != sig:
        st.session_state["sig"], st.session_state["res"], st.session_state["errs"] = sig, {}, {}
    if st.button("Generate AI insights", type="primary"):
        key = get_api_key()
        if not key:
            st.error("GROQ_API_KEY not found. Add it to Streamlit Secrets or a local .env file.")
        else:
            summary_data, reminder_data = core.build_summary_data(df), core.build_reminder_data(df)
            tasks = {
                "summary": lambda: ai.generate_text(key, "01_patterns_summary.txt", summary_data),
                "ops": lambda: ai.generate_text(key, "03_operational_changes.txt", summary_data),
                "reminders": lambda: ai.generate_reminders(key, reminder_data),
            }
            st.session_state["res"], st.session_state["errs"] = {}, {}
            with st.spinner("Asking the AI..."):
                for name, fn in tasks.items():
                    try:
                        st.session_state["res"][name] = fn()
                    except ai.AIError as e:
                        st.session_state["errs"][name] = str(e)
    res, errs = st.session_state.get("res", {}), st.session_state.get("errs", {})
    for name, title in [("summary", "Top no-show patterns"), ("ops", "Suggested operational changes"),
                        ("reminders", "Reminder message templates")]:
        if name in errs:
            st.error(f"{title}: {errs[name]}")
        elif name in res:
            st.subheader(title)
            if name == "reminders":
                for t in res[name]:
                    st.markdown(f"**{t['label']}**")
                    st.code(t["text"], language=None)
                    n = len(t["text"])
                    if n > core.SMS_LIMIT:
                        st.error(f"{n}/{core.SMS_LIMIT} characters: too long for one SMS. Shorten before use.")
                    else:
                        st.caption(f"{n}/{core.SMS_LIMIT} characters")
            else:
                st.markdown(res[name])
    if res:
        st.caption(f"Model: {ai.MODEL}. AI text only describes scheduling patterns; all figures come from pandas.")

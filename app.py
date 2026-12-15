"""
Step 2 of the demo: the app Anthony will look at.

It reads the CSV files made by make_data.py and shows four screens:
  1. What partners send, and what it looks like once standardised
  2. The checks and the problems they found
  3. A programme view: filters, progress, women and girls, a map, reporting rate, data quality
  4. Try it: upload a partner report and watch it get checked

Run:  py -m streamlit run app.py
"""
import io
import datetime as dt
import pandas as pd
import altair as alt
import pydeck as pdk
import streamlit as st

from config import TODAY, MONTH_LABEL, INDICATORS, BREAKDOWNS, ALL_IND, PARTNERS, PLACE_COORDS
from cleaning import clean_report, sort_issues, quality_scores, detect_format, due_date, month_label, FORMAT_TEXT

st.set_page_config(page_title="Partner reporting sample", layout="wide")

# ---- Look and feel: kept plain on purpose -------------------------------
INK = "#1f2933"
MUTED = "#616e7c"
COLOURS = {"Partner A": "#2f5d8a", "Partner B": "#b8652a", "Partner C": "#3f8a73"}

st.markdown(
    f"""
    <style>
      .block-container {{ padding-top: 2rem; max-width: 1150px; }}
      h1, h2, h3 {{ color: {INK}; letter-spacing: 0; }}
      h1 {{ font-size: 1.9rem; }}
      [data-testid="stMetricValue"] {{ font-size: 1.8rem; }}
      #MainMenu, footer, [data-testid="stToolbar"] {{ display: none; }}
    </style>
    """,
    unsafe_allow_html=True,
)

PARTNER_NAME = {k: v["name"] for k, v in PARTNERS.items()}
PARTNER_COUNTY = {k: v["county"] for k, v in PARTNERS.items()}


@st.cache_data
def load():
    rec = pd.read_csv("data/clean_records.csv")
    # keep places in the order they appear in config.py, not alphabetical
    place_order = {(p, loc): i for p, info in PARTNERS.items() for i, loc in enumerate(info["locs"])}
    rec["_place"] = [place_order.get((p, l), 99) for p, l in zip(rec["partner"], rec["location"])]
    rec["_ind"] = rec["indicator"].map({k: i for i, k in enumerate(ALL_IND)})
    rec = rec.sort_values(["partner", "_place", "month", "_ind"]).drop(columns=["_place", "_ind"]).reset_index(drop=True)
    rec["Partner"] = rec["partner"].map(PARTNER_NAME)
    rec["County"] = rec["partner"].map(PARTNER_COUNTY)
    rec["Month"] = rec["month"].map(MONTH_LABEL)
    rec["Indicator"] = rec["indicator"].map(ALL_IND)
    issues = pd.read_csv("data/issues.csv")
    raw = {p: pd.read_csv(f"data/raw_partner_{p}.csv", dtype=str, keep_default_na=False) for p in "abc"}
    return rec, issues, raw


def pct(x):
    return "not measured" if x is None or pd.isna(x) else f"{x:.0f}%"


def to_excel(records, issues, scores=None):
    """Package clean data, issues and the quality score into one Excel file."""
    nice = records[["partner", "location", "month", "indicator", "value", "target", "status", "note", "sent"]].copy()
    nice["indicator"] = nice["indicator"].map(ALL_IND)
    nice["month"] = nice["month"].map(month_label)
    nice["partner"] = nice["partner"].map(PARTNER_NAME)
    nice.columns = ["Partner", "Location", "Month", "Indicator", "Value", "Target", "Status", "Note", "Date sent"]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        nice.to_excel(xw, sheet_name="Clean data", index=False)
        issues.to_excel(xw, sheet_name="Issues", index=False)
        if scores is not None:
            scores.round(0).to_excel(xw, sheet_name="Quality score", index=False)
        for ws in xw.book.worksheets:
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col) + 2
                ws.column_dimensions[col[0].column_letter].width = min(width, 48)
    return buf.getvalue()


rec, issues, raw = load()
HELD = ["Outlier", "Negative value", "Not a number", "Breakdown above total"]
CHASE = ["Missing value", "Not reported", "Late report"]
FIXED = ["Duplicate row", "Text number fixed"]
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# ---- Header -------------------------------------------------------------
st.title("Partner reporting: a sample")
st.caption(
    "Sample data only. The partners, places and numbers are invented to show the approach. "
    "Three partners in Turkana, Marsabit and Garissa report each month, each in their own format."
)

tab1, tab2, tab3, tab4 = st.tabs(["What partners send", "Checks", "Programme view", "Try it with a report"])

# =========================================================================
# Screen 1: messy in, clean out
# =========================================================================
with tab1:
    st.subheader("What arrives")
    st.write(
        "The same indicators, including a count of women and girls, but different column names, month styles "
        "and number formats. Partner C also has a blank, a negative number and numbers typed as text."
    )
    c1, c2, c3 = st.columns(3)
    for col, key, title, note in [
        (c1, "a", "Partner A", "Excel sheet, one row per location"),
        (c2, "b", "Partner B", "Kobo export, one row per indicator"),
        (c3, "c", "Partner C", "Own template"),
    ]:
        with col:
            st.markdown(f"**{title}**  \n<span style='color:{MUTED}'>{note}</span>", unsafe_allow_html=True)
            st.dataframe(raw[key].head(8), hide_index=True, width="stretch", height=300)
            st.caption(f"First 8 of {len(raw[key])} rows")

    st.subheader("What comes out")
    st.write("One standard format: partner, location, month, indicator, value, target, status.")
    pick = st.radio("Show", ["All partners", "Partner A", "Partner B", "Partner C"], horizontal=True)
    view = rec if pick == "All partners" else rec[rec["Partner"] == pick]
    total_raw = sum(len(v) for v in raw.values()) if pick == "All partners" else len(raw[pick[-1].lower()])
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rows received", f"{total_raw}")
    m2.metric("Standard records", f"{len(view)}")
    m3.metric("Passed checks", f"{(view['status'] == 'OK').sum()}")
    m4.metric("Held for follow up", f"{(view['status'] != 'OK').sum()}")
    show = view[["Partner", "location", "Month", "Indicator", "value", "target", "status", "note"]].copy()
    show.columns = ["Partner", "Location", "Month", "Indicator", "Value", "Target", "Status", "Note"]
    st.dataframe(show, hide_index=True, width="stretch", height=360)

# =========================================================================
# Screen 2: checks
# =========================================================================
with tab2:
    st.subheader("Checks run on every report")
    a, b, c = st.columns(3)
    a.markdown("**Fixed automatically**  \nDuplicates removed, text numbers converted, place names tidied.")
    b.markdown("**Held for review**  \nNegative values, figures far above target, breakdowns bigger than their total, and blanks stay out of totals until confirmed.")
    c.markdown("**Followed up**  \nLate and missing reports are flagged so the right partner can be reminded.")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Issues found", len(issues))
    k2.metric("Values held out of totals", int(issues["Issue"].isin(HELD).sum()))
    k3.metric("Reports to chase", int(issues["Issue"].isin(CHASE).sum()))
    k4.metric("Fixed automatically", int(issues["Issue"].isin(FIXED).sum()))

    f1, f2 = st.columns(2)
    p_pick = f1.selectbox("Partner", ["All"] + sorted(issues["Partner"].unique()))
    t_pick = f2.selectbox("Issue type", ["All"] + sorted(issues["Issue"].unique()))
    out = issues
    if p_pick != "All":
        out = out[out["Partner"] == p_pick]
    if t_pick != "All":
        out = out[out["Issue"] == t_pick]
    st.dataframe(out, hide_index=True, width="stretch", height=420)
    st.download_button("Download the full issues report (Excel)", data=to_excel(rec, issues, quality_scores(rec)),
                       file_name="issues_report.xlsx", mime=XLSX)


# =========================================================================
# Screen 3: programme view
# =========================================================================
def colour_scale(p):
    """Light to dark blue as progress against target goes from 70% to 100%."""
    t = max(0.0, min(1.0, (p - 70) / 30))
    lo, hi = (190, 215, 240), (23, 70, 125)
    return [int(lo[i] + (hi[i] - lo[i]) * t) for i in range(3)] + [225]


def programme_view(r3, iss3):
    ok3 = r3[r3["status"] == "OK"]
    main = ok3[ok3["indicator"].isin(INDICATORS)]

    # --- headline numbers
    cols = st.columns(4)
    for col, (code, name) in zip(cols, INDICATORS.items()):
        part = main[main["indicator"] == code]
        col.metric(name, f"{int(part['value'].sum()):,}")
        col.caption(f"{part['value'].sum() / part['target'].sum():.0%} of target" if len(part) else "no data")

    # --- progress against target
    st.markdown("**Progress against target, by partner**")
    grid = st.columns(2)
    for i, (code, name) in enumerate(INDICATORS.items()):
        d = main[main["indicator"] == code].groupby("Partner")[["value", "target"]].sum().reset_index()
        d["pct"] = d["value"] / d["target"] * 100
        bars = alt.Chart(d).mark_bar(size=16).encode(
            x=alt.X("pct:Q", title="% of target", scale=alt.Scale(domain=[0, 120])),
            y=alt.Y("Partner:N", title=None),
            color=alt.Color("Partner:N", scale=alt.Scale(domain=list(COLOURS), range=list(COLOURS.values())), legend=None),
            tooltip=["Partner", alt.Tooltip("value:Q", title="Reached"), alt.Tooltip("target:Q", title="Target"),
                     alt.Tooltip("pct:Q", format=".0f", title="% of target")],
        )
        line = alt.Chart(pd.DataFrame({"x": [100]})).mark_rule(color=INK, strokeDash=[4, 3]).encode(x="x:Q")
        grid[i % 2].markdown(f"<span style='color:{MUTED}'>{name}</span>", unsafe_allow_html=True)
        grid[i % 2].altair_chart((bars + line).properties(height=150), width="stretch")
    st.caption("Held and missing figures are left out, along with their targets, so the percentages stay fair.")

    # --- women and girls
    st.markdown("**Women and girls**")
    wide = ok3.pivot_table(index=["Partner", "location", "month"], columns="indicator", values="value", aggfunc="sum")
    wcols = st.columns(len(BREAKDOWNS))
    for col, (child, info) in zip(wcols, BREAKDOWNS.items()):
        parent = info["parent"]
        col.markdown(f"<span style='color:{MUTED}'>{info['label']}, as a share of {INDICATORS[parent].lower()}</span>",
                     unsafe_allow_html=True)
        if child in wide.columns and parent in wide.columns:
            both = wide[[parent, child]].dropna().groupby("Partner").sum().reset_index()
            both["share"] = both[child] / both[parent] * 100
            bars = alt.Chart(both).mark_bar(size=16).encode(
                x=alt.X("share:Q", title="% of the total", scale=alt.Scale(domain=[0, 100])),
                y=alt.Y("Partner:N", title=None, axis=alt.Axis(labelOverlap=False)),
                color=alt.Color("Partner:N", scale=alt.Scale(domain=list(COLOURS), range=list(COLOURS.values())), legend=None),
                tooltip=["Partner", alt.Tooltip(f"{child}:Q", title="Women and girls", format=",.0f"),
                         alt.Tooltip(f"{parent}:Q", title="Total", format=",.0f"), alt.Tooltip("share:Q", format=".0f", title="Share %")],
            )
            half = alt.Chart(pd.DataFrame({"x": [50]})).mark_rule(color=INK, strokeDash=[4, 3]).encode(x="x:Q")
            col.altair_chart((bars + half).properties(height=150), width="stretch")
        else:
            col.write("No data for this selection.")
    st.caption("The dashed line marks half. Only locations where both the total and the breakdown passed the checks are counted.")

    # --- map
    st.markdown("**Where the programme is working**")
    rows = []
    for (p, loc), g in main.groupby(["partner", "location"]):
        value, target = g["value"].sum(), g["target"].sum()
        if target and loc in PLACE_COORDS:
            lat, lon = PLACE_COORDS[loc]
            share = value / target * 100
            rows.append({"name": loc, "partner": PARTNER_NAME[p], "lat": lat, "lon": lon, "pct": round(share),
                         "colour": colour_scale(share)})
    mp = pd.DataFrame(rows)
    mleft, mright = st.columns([3, 2])
    if len(mp):
        layers = [
            pdk.Layer("ScatterplotLayer", data=mp, get_position="[lon, lat]", get_radius=17000, get_fill_color="colour",
                      get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=2, pickable=True),
            pdk.Layer("TextLayer", data=mp, get_position="[lon, lat]", get_text="name", get_size=12,
                      get_color=[31, 41, 51, 255], get_pixel_offset=[0, -22]),
        ]
        deck = pdk.Deck(layers=layers, initial_view_state=pdk.ViewState(latitude=1.0, longitude=37.7, zoom=5.0),
                        map_provider="carto", map_style="light",
                        tooltip={"html": "<b>{name}</b><br/>{partner}<br/>{pct}% of target"})
        mleft.pydeck_chart(deck, height=380, width="stretch")
        mleft.caption("Marker positions are approximate. Darker means closer to target.")
        table = mp[["name", "partner", "pct"]].rename(columns={"name": "Location", "partner": "Partner", "pct": "% of target"})
        mright.dataframe(table.sort_values("% of target"), hide_index=True, width="stretch", height=380,
                         column_config={"% of target": st.column_config.ProgressColumn(min_value=0, max_value=120, format="%d%%")})
    else:
        st.write("No data for this selection.")

    # --- trend and reporting grid
    left, right = st.columns(2)
    with left:
        st.markdown("**Households receiving cash, by month**")
        t = main[main["indicator"] == "CASH_HH"].groupby(["Partner", "month"])[["value", "target"]].sum().reset_index()
        t["pct"] = t["value"] / t["target"] * 100
        t["Month"] = t["month"].map(MONTH_LABEL)
        lines = alt.Chart(t).mark_line(point=True, strokeWidth=2).encode(
            x=alt.X("Month:N", sort=list(MONTH_LABEL.values()), title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("pct:Q", title="% of monthly target", scale=alt.Scale(domain=[60, 120])),
            color=alt.Color("Partner:N", scale=alt.Scale(domain=list(COLOURS), range=list(COLOURS.values())),
                            legend=alt.Legend(orient="bottom", title=None)),
            tooltip=["Partner", "Month", alt.Tooltip("pct:Q", format=".0f", title="% of target")],
        )
        goal = alt.Chart(pd.DataFrame({"y": [100]})).mark_rule(color=INK, strokeDash=[4, 3]).encode(y="y:Q")
        st.altair_chart((lines + goal).properties(height=280), width="stretch")

    with right:
        st.markdown("**Did each location report?**")
        cash = r3[r3["indicator"] == "CASH_HH"]
        any_problem = r3[r3["status"] != "OK"].groupby(["partner", "location", "month"]).size()
        out_rows = []
        for (p, loc), g in cash.groupby(["partner", "location"], sort=False):
            row = {"Location": f"{loc} ({PARTNER_NAME[p]})"}
            for _, r in g.iterrows():
                m = r["month"]
                if r["note"] == "Not reported":
                    s = "Due today" if due_date(m) >= TODAY else "Not in"
                elif (p, loc, m) in any_problem.index:
                    s = "Data issue"
                elif pd.notna(r["sent"]) and r["sent"] > due_date(m).isoformat():
                    s = "Late"
                else:
                    s = "On time"
                row[MONTH_LABEL[m]] = s
            out_rows.append(row)
        grid_df = pd.DataFrame(out_rows).set_index("Location")
        shade = {"On time": "background-color:#e3f1e8;color:#1d5a3a", "Late": "background-color:#fbefcf;color:#6f4e00",
                 "Data issue": "background-color:#fbefcf;color:#6f4e00", "Not in": "background-color:#f8dede;color:#8a2323",
                 "Due today": "background-color:#e9ecef;color:#495057"}
        st.dataframe(grid_df.style.map(lambda v: shade.get(v, "")), width="stretch", height=360)

    # --- data quality
    st.markdown("**Data quality by partner**")
    st.caption("Completeness: reports that arrived. Timeliness: reports sent by the due date. "
               "Accuracy: values that passed the checks. The score is the average of the three.")
    sc = quality_scores(r3)
    bar = lambda: st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f%%")
    st.dataframe(sc, hide_index=True, width="stretch",
                 column_config={"Completeness": bar(), "Timeliness": bar(), "Accuracy": bar(), "Score": bar()})

    # --- gaps
    st.markdown("**Gaps to follow up**")
    gaps = iss3[iss3["Issue"].isin(HELD + ["Missing value", "Not reported"])]
    if len(gaps):
        st.dataframe(gaps[["Partner", "Location", "Month", "Indicator", "Issue", "Detail", "Action taken"]],
                     hide_index=True, width="stretch")
    else:
        st.write("No gaps for this selection.")


with tab3:
    st.subheader("Where the programme stands")
    counties = sorted({v["county"] for v in PARTNERS.values()})
    month_names = list(MONTH_LABEL.values())
    f1, f2 = st.columns(2)
    pick_counties = f1.multiselect("County", counties, default=counties)
    lo, hi = f2.select_slider("Months", options=month_names, value=(month_names[0], month_names[-1]))
    wanted = month_names[month_names.index(lo): month_names.index(hi) + 1]
    r3 = rec[rec["County"].isin(pick_counties) & rec["Month"].isin(wanted)]
    names3 = [PARTNER_NAME[k] for k, v in PARTNERS.items() if v["county"] in pick_counties]
    iss3 = issues[issues["Partner"].isin(names3) & issues["Month"].isin(wanted)]
    if r3.empty:
        st.info("Pick at least one county to see the programme view.")
    else:
        programme_view(r3, iss3)

# =========================================================================
# Screen 4: try it with a report
# =========================================================================
with tab4:
    st.subheader("Check a partner report")
    st.write(
        "Upload a partner report as an Excel or CSV file. The same checks run on it here, "
        "and you can download the cleaned data with the list of issues."
    )
    st.markdown("No file to hand? Download one of the sample reports and upload it back. It will also show what a partner file looks like.")
    d1, d2, d3 = st.columns(3)
    for col, key, label in [(d1, "a", "Partner A"), (d2, "b", "Partner B"), (d3, "c", "Partner C")]:
        with open(f"data/raw_partner_{key}.csv", "rb") as f:
            col.download_button(f"Sample report from {label}", data=f.read(), file_name=f"sample_report_{label[-1]}.csv",
                                mime="text/csv", key=f"dl_{key}")

    up = st.file_uploader("Partner report", type=["csv", "xlsx"])
    if up is not None:
        df = None
        try:
            if up.name.lower().endswith(".csv"):
                df = pd.read_csv(up, dtype=str, keep_default_na=False)
            else:
                df = pd.read_excel(up, dtype=str).fillna("")
        except Exception:
            st.error("This file could not be read. Please upload a plain CSV or Excel (.xlsx) file.")
        if df is not None:
            df.columns = [str(c).strip() for c in df.columns]
            fmt = detect_format(df)
            if fmt is None:
                st.error("This layout is not one of the formats this demo knows. "
                         "In a real project the column mapping would be set up with the partner.")
                st.write("Columns found: " + ", ".join(df.columns))
            else:
                try:
                    u_rec, u_iss, info = clean_report(df, fmt)
                    u_iss = sort_issues(u_iss)
                    u_sc = quality_scores(u_rec)
                    st.success(f"This looks like a report from {PARTNER_NAME[fmt]}: {FORMAT_TEXT[fmt]}.")
                    row = u_sc.iloc[0]
                    a, b, c, d = st.columns(4)
                    a.metric("Rows received", info["rows"])
                    b.metric("Standard records", len(u_rec))
                    c.metric("Issues found", len(u_iss))
                    d.metric("Data quality score", pct(row["Score"]))
                    st.caption(f"Completeness {pct(row['Completeness'])}, timeliness {pct(row['Timeliness'])}, accuracy {pct(row['Accuracy'])}. "
                               "Completeness is measured against the months found in this file.")
                    st.markdown("**Issues found**")
                    if len(u_iss):
                        st.dataframe(u_iss, hide_index=True, width="stretch", height=300)
                    else:
                        st.write("No issues found in this report.")
                    st.markdown("**Standardised data**")
                    show = u_rec.copy()
                    show["indicator"] = show["indicator"].map(ALL_IND)
                    show["month"] = show["month"].map(month_label)
                    show["partner"] = show["partner"].map(PARTNER_NAME)
                    show.columns = ["Partner", "Location", "Month", "Indicator", "Value", "Target", "Status", "Note", "Date sent"]
                    st.dataframe(show, hide_index=True, width="stretch", height=300)
                    st.download_button("Download cleaned data and issues (Excel)", data=to_excel(u_rec, u_iss, u_sc),
                                       file_name=f"cleaned_{PARTNER_NAME[fmt].replace(' ', '_').lower()}.xlsx", mime=XLSX)
                except Exception:
                    st.error("Something in this file could not be processed. Check that the columns and values look like the sample reports.")

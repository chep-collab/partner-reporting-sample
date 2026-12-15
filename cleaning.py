"""
The checking engine. This is the heart of the demo.

One function, clean_report(), takes a partner's raw report (any of the three
formats), turns it into one standard format, and lists every problem it found.
The demo data and the live upload screen both use this same function.
"""
import re
import datetime as dt
import pandas as pd
from config import PARTNERS, INDICATORS, BREAKDOWNS, ALL_IND, MONTH_LABEL, LABEL_TO_MONTH, SIZE

FIRST_IND = next(iter(INDICATORS))

# How each partner names the four indicators in their own file
A_COLS = {"HH reached (cash)": "CASH_HH", "People w/ safe water": "WATER_PPL",
          "Hygiene kits": "KITS", "Sessions": "SESSIONS",
          "Female HH (cash)": "CASH_HH_F", "Women and girls (water)": "WATER_PPL_F"}
C_COLS = {"Households Receiving Cash": "CASH_HH", "Safe Water Users": "WATER_PPL",
          "Kits Given Out": "KITS", "Community Meetings": "SESSIONS",
          "Female Headed HH": "CASH_HH_F", "Women and Girls Reached": "WATER_PPL_F"}

FORMAT_TEXT = {
    "A": "an Excel style sheet with one row per location and month",
    "B": "a Kobo style export with one row per indicator",
    "C": "a custom template with its own column names",
}


# ---------- small helpers --------------------------------------------------
def due_date(month):
    """Reports are due on the 10th of the following month."""
    y, m = map(int, month.split("-"))
    m += 1
    if m > 12:
        y, m = y + 1, 1
    return dt.date(y, m, 10)


def month_label(m):
    if m is None:
        return "Unknown"
    if m in MONTH_LABEL:
        return MONTH_LABEL[m]
    return dt.date(int(m[:4]), int(m[5:7]), 1).strftime("%b-%y")


def norm_month(x):
    """Understand 'Aug-26', '2026/08', '2026-08' and Excel dates."""
    s = str(x).strip()
    if s in LABEL_TO_MONTH:
        return LABEL_TO_MONTH[s]
    m = re.match(r"^(\d{4})[/-](\d{1,2})", s)
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    return None


def norm_date(x):
    try:
        return dt.date.fromisoformat(str(x).strip()[:10]).isoformat()
    except ValueError:
        return None


def tidy_place(s):
    """'MOYALE ' becomes 'Moyale', 'Balambala (Garissa)' becomes 'Balambala'."""
    return re.sub(r"\s*\(.*?\)", "", str(s)).strip().title()


def target_for(p, loc, ind):
    locs = PARTNERS[p]["locs"]
    if loc not in locs or ind not in PARTNERS[p]["target"]:
        return None
    return round(PARTNERS[p]["target"][ind] * SIZE[locs.index(loc)])


def detect_format(df):
    cols = set(df.columns)
    if {"HH reached (cash)", "Date sent"} <= cols:
        return "A"
    if {"indicator_code", "_submission_time"} <= cols:
        return "B"
    if {"Site", "Reporting Month"} <= cols:
        return "C"
    return None


# ---------- the main function ----------------------------------------------
def clean_report(df, fmt=None, expected_months=None):
    """
    df: the raw report as a table. Returns (records, issues, info).
    records: one row per location, month and indicator, with target and status
    issues: every problem found and what was done about it
    """
    df = df.copy().fillna("").astype(str)
    df.columns = [str(c).strip() for c in df.columns]
    fmt = fmt or detect_format(df)
    if fmt is None:
        raise ValueError("unknown format")
    p = fmt
    pname = PARTNERS[p]["name"]
    locs = PARTNERS[p]["locs"]
    issues = []

    def log(loc, m, ind, kind, detail, action):
        issues.append({"Partner": pname, "Location": loc, "Month": month_label(m),
                       "Indicator": "All" if ind == "ALL" else ALL_IND.get(ind, ind),
                       "Issue": kind, "Detail": detail, "Action taken": action})

    # Step 1: read every row, drop exact duplicates, tidy places and months
    obs, seen = [], set()
    for _, r in df.iterrows():
        key = tuple(r.values)
        if fmt == "B":
            loc, m, ind = tidy_place(r["ward"]), norm_month(r["period"]), r["indicator_code"].strip()
            if key in seen:
                log(loc, m, ind, "Duplicate row", "Identical submission received twice", "Second copy removed")
                continue
            seen.add(key)
            obs.append((loc, m, ind, r["value"], norm_date(r["_submission_time"])))
        else:
            if fmt == "A":
                loc, m, cols, sent = tidy_place(r["Location"]), norm_month(r["Month"]), A_COLS, norm_date(r["Date sent"])
            else:
                loc, m, cols = tidy_place(r["Site"]), norm_month(r["Reporting Month"]), C_COLS
                sent = norm_date(r["Date received"]) if "Date received" in r.index else None
            if key in seen:
                log(loc, m, "ALL", "Duplicate row", "Identical row received twice", "Second copy removed")
                continue
            seen.add(key)
            for col, ind in cols.items():
                obs.append((loc, m, ind, r.get(col, ""), sent))

    # Step 2: turn each value into a number and build the standard records
    records, warned = {}, set()
    for loc, m, ind, raw, sent in obs:
        if loc not in locs:
            if loc not in warned:
                log(loc, m, "ALL", "Unknown location", f'"{loc}" is not on {pname}\'s location list', "Rows skipped, check the name")
                warned.add(loc)
            continue
        if m is None:
            if (loc, "m") not in warned:
                log(loc, None, "ALL", "Unreadable month", "Could not read the reporting month", "Rows skipped, ask partner")
                warned.add((loc, "m"))
            continue
        if ind not in ALL_IND:
            continue
        rec = {"partner": p, "location": loc, "month": m, "indicator": ind, "value": None,
               "target": target_for(p, loc, ind), "status": "OK", "note": "", "sent": sent}
        s = str(raw).strip()
        if s == "":
            rec.update(status="Missing", note="Blank value")
            log(loc, m, ind, "Missing value", "Field left blank", "Kept out of totals, ask partner")
        else:
            try:
                number = float(s.replace(",", "").replace(" ", ""))
                number = int(number) if number == int(number) else number
                rec["value"] = number
                if not re.fullmatch(r"-?\d+", s):
                    log(loc, m, ind, "Text number fixed", f'Value typed as "{s}"', f"Converted to {number}")
            except ValueError:
                rec.update(status="Held", note="Not a number")
                log(loc, m, ind, "Not a number", f'Value reads "{s}"', "Kept out of totals, ask partner")
        records[(loc, m, ind)] = rec

    # Step 3: reports that never arrived
    months = expected_months or sorted({k[1] for k in records})
    for loc in locs:
        for m in months:
            for ind in INDICATORS:
                if (loc, m, ind) not in records:
                    records[(loc, m, ind)] = {"partner": p, "location": loc, "month": m, "indicator": ind,
                        "value": None, "target": target_for(p, loc, ind), "status": "Missing",
                        "note": "Not reported", "sent": None}
                    if ind == FIRST_IND:
                        log(loc, m, "ALL", "Not reported", f"No report received, due {due_date(m)}", "Reminder to partner")

    # Step 4: late reports (one flag per location and month)
    done = set()
    for (loc, m, ind), rec in records.items():
        if rec["sent"] and (loc, m) not in done:
            done.add((loc, m))
            if dt.date.fromisoformat(rec["sent"]) > due_date(m):
                log(loc, m, "ALL", "Late report", f"Sent {rec['sent']}, due {due_date(m)}", "Accepted and flagged")

    # Step 5: sense checks on the numbers themselves
    for (loc, m, ind), rec in records.items():
        v = rec["value"]
        if v is None:
            continue
        if v < 0:
            rec.update(status="Held", note="Negative value")
            log(loc, m, ind, "Negative value", f"Reported {v}", "Kept out of totals, confirm with partner")
        elif rec["target"] is not None and v > 3 * rec["target"]:
            rec.update(status="Held", note="Far above target")
            log(loc, m, ind, "Outlier", f"Reported {v:,} against a monthly target of {rec['target']:,}",
                "Kept out of totals, confirm with partner")

    # Step 6: a breakdown can never be bigger than the total it belongs to
    for (loc, m, ind), rec in records.items():
        if ind in BREAKDOWNS and rec["value"] is not None and rec["status"] == "OK":
            parent = records.get((loc, m, BREAKDOWNS[ind]["parent"]))
            if parent and parent["value"] is not None and rec["value"] > parent["value"]:
                rec.update(status="Held", note="Above the total")
                log(loc, m, ind, "Breakdown above total",
                    f"{ALL_IND[ind]} is {rec['value']:,} but the total reached is {parent['value']:,}",
                    "Kept out of totals, confirm with partner")

    cols_r = ["partner", "location", "month", "indicator", "value", "target", "status", "note", "sent"]
    out = pd.DataFrame(list(records.values()), columns=cols_r)
    out["_i"] = out["indicator"].map({k: i for i, k in enumerate(ALL_IND)})
    out = out.sort_values(["location", "month", "_i"]).drop(columns="_i")
    cols_i = ["Partner", "Location", "Month", "Indicator", "Issue", "Detail", "Action taken"]
    iss = pd.DataFrame(issues, columns=cols_i)
    return out, iss, {"format": fmt, "rows": len(df)}


def sort_issues(iss):
    order = {"Outlier": 0, "Negative value": 0, "Not a number": 0, "Unknown location": 0, "Unreadable month": 0,
             "Breakdown above total": 0, "Missing value": 1, "Not reported": 1, "Duplicate row": 2, "Late report": 2, "Text number fixed": 3}
    if iss.empty:
        return iss
    return (iss.assign(_o=iss["Issue"].map(order).fillna(9))
               .sort_values(["_o", "Partner", "Month"]).drop(columns="_o").reset_index(drop=True))


# ---------- data quality score ---------------------------------------------
def quality_scores(records):
    """
    Three simple measures per partner, each out of 100:
      Completeness: share of expected location reports that arrived
      Timeliness:   share of arrived reports sent by the due date
      Accuracy:     share of received values that passed the checks
    The score is the plain average of the ones that can be measured.
    """
    rows = []
    for p, g in records.groupby("partner", sort=True):
        lm = g[g["indicator"] == FIRST_IND]
        arrived = lm[lm["note"] != "Not reported"]
        completeness = len(arrived) / len(lm) * 100 if len(lm) else None
        dated = arrived[arrived["sent"].notna()]
        timeliness = None
        if len(dated):
            on_time = sum(dt.date.fromisoformat(r["sent"]) <= due_date(r["month"]) for _, r in dated.iterrows())
            timeliness = on_time / len(dated) * 100
        received = g[g["note"] != "Not reported"]
        accuracy = (received["status"] == "OK").sum() / len(received) * 100 if len(received) else None
        parts = [x for x in (completeness, timeliness, accuracy) if x is not None]
        rows.append({"Partner": PARTNERS[p]["name"], "Completeness": completeness, "Timeliness": timeliness,
                     "Accuracy": accuracy, "Score": sum(parts) / len(parts) if parts else None})
    return pd.DataFrame(rows)

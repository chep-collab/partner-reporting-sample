"""
Step 1 of the demo: make the sample data.

It invents three partners who each report in a different format, with some
problems planted on purpose, and saves those raw files into the data folder.
Then it runs the same cleaning code the upload screen uses (cleaning.py) and
saves the clean records and the list of issues.

Run:  py make_data.py
"""
import random
import datetime as dt
import pandas as pd
from config import PARTNERS, INDICATORS, BREAKDOWNS, MONTHS, MONTH_LABEL, SIZE
from cleaning import clean_report, sort_issues, due_date

random.seed(7)  # same numbers every time you run it

# ---------------------------------------------------------------
# 1. The "true" numbers each partner would report if nothing went wrong
# ---------------------------------------------------------------
truth = {}
for p, info in PARTNERS.items():
    for i, loc in enumerate(info["locs"]):
        for m in MONTHS:
            for ind, t in info["target"].items():
                truth[(p, loc, m, ind)] = round(t * SIZE[i] * random.uniform(0.72, 1.08))

# Breakdowns by sex, drawn separately so the numbers above stay the same
rng2 = random.Random(11)
for (p, loc, mo, ind), value in list(truth.items()):
    if ind == "CASH_HH":
        truth[(p, loc, mo, "CASH_HH_F")] = round(value * rng2.uniform(0.38, 0.52))
    if ind == "WATER_PPL":
        truth[(p, loc, mo, "WATER_PPL_F")] = round(value * rng2.uniform(0.50, 0.58))
# planted problem: Partner A reports more women and girls than the total people reached
truth[("A", "Lokichar", "2026-10", "WATER_PPL_F")] = round(truth[("A", "Lokichar", "2026-10", "WATER_PPL")] * 1.15)

# ---------------------------------------------------------------
# 2. What each partner actually sends (different formats, planted problems)
# ---------------------------------------------------------------
# Partner A: an Excel style sheet, one row per location and month
rows_a = []
for loc in PARTNERS["A"]["locs"]:
    for m in MONTHS:
        sent = due_date(m) - dt.timedelta(days=random.randint(1, 5))
        if m == "2026-11":
            sent = dt.date(2026, 12, random.randint(3, 8))
        if (loc, m) == ("Lokichar", "2026-09"):
            sent = dt.date(2026, 10, 24)  # planted problem: late report
        rows_a.append({
            "Location": loc, "Month": MONTH_LABEL[m],
            "HH reached (cash)": truth[("A", loc, m, "CASH_HH")],
            "People w/ safe water": truth[("A", loc, m, "WATER_PPL")],
            "Hygiene kits": truth[("A", loc, m, "KITS")],
            "Sessions": truth[("A", loc, m, "SESSIONS")],
            "Female HH (cash)": truth[("A", loc, m, "CASH_HH_F")],
            "Women and girls (water)": truth[("A", loc, m, "WATER_PPL_F")],
            "Date sent": sent.isoformat(),
        })
rows_a.append(dict(rows_a[4]))  # planted problem: same row sent twice

# Partner B: a Kobo style export, one row per indicator
rows_b = []
for loc in PARTNERS["B"]["locs"]:
    for m in MONTHS:
        sent = due_date(m) - dt.timedelta(days=random.randint(1, 5))
        if m == "2026-11":
            sent = dt.date(2026, 12, random.randint(2, 8))
        if (loc, m) == ("Laisamis", "2026-10"):
            sent = dt.date(2026, 11, 19)  # planted problem: late report
        for ind in list(INDICATORS) + list(BREAKDOWNS):
            value = truth[("B", loc, m, ind)]
            if (loc, m, ind) == ("Moyale", "2026-09", "WATER_PPL"):
                value *= 10  # planted problem: an extra zero typed by mistake
            rows_b.append({
                "_submission_time": sent.isoformat() + "T0%d:%02d:00" % (random.randint(7, 9), random.randint(0, 59)),
                "ward": loc.upper() + (" " if loc == "Moyale" else ""),  # shouting and a trailing space
                "period": m.replace("-", "/"),
                "indicator_code": ind,
                "value": value,
            })
rows_b.append(dict(rows_b[13]))  # planted problem: two duplicate submissions
rows_b.append(dict(rows_b[30]))

# Partner C: their own template, some numbers typed as text
rows_c = []
n = 0
for loc in PARTNERS["C"]["locs"]:
    for m in MONTHS:
        n += 1
        if (loc, m) == ("Ijara", "2026-11"):
            continue  # planted problem: no report received at all
        received = due_date(m) - dt.timedelta(days=2 + n % 3)
        if m == "2026-11":
            received = dt.date(2026, 12, 3 + n % 4)
        if (loc, m) == ("Ijara", "2026-10"):
            received = dt.date(2026, 11, 17)  # planted problem: late report
        r = {
            "Site": loc + " (Garissa)" if loc == "Balambala" else loc,
            "Reporting Month": m.replace("-", "/"),
            "Households Receiving Cash": truth[("C", loc, m, "CASH_HH")],
            "Safe Water Users": truth[("C", loc, m, "WATER_PPL")],
            "Kits Given Out": truth[("C", loc, m, "KITS")],
            "Community Meetings": truth[("C", loc, m, "SESSIONS")],
            "Female Headed HH": truth[("C", loc, m, "CASH_HH_F")],
            "Women and Girls Reached": truth[("C", loc, m, "WATER_PPL_F")],
            "Date received": received.isoformat(),
        }
        if (loc, m) == ("Fafi", "2026-09"):
            r["Safe Water Users"] = ""          # planted problem: blank
        if (loc, m) == ("Balambala", "2026-10"):
            r["Kits Given Out"] = -40            # planted problem: negative
        for cell in [("Ijara", "2026-08"), ("Fafi", "2026-10")]:
            if (loc, m) == cell:
                r["Safe Water Users"] = "{:,}".format(r["Safe Water Users"])  # planted: number typed as text
        rows_c.append(r)

for key, rows in (("a", rows_a), ("b", rows_b), ("c", rows_c)):
    pd.DataFrame(rows).to_csv(f"data/raw_partner_{key}.csv", index=False)

# ---------------------------------------------------------------
# 3. Clean the raw files with the shared checking code
# ---------------------------------------------------------------
all_records, all_issues = [], []
for key in "abc":
    raw = pd.read_csv(f"data/raw_partner_{key}.csv", dtype=str, keep_default_na=False)
    rec, iss, info = clean_report(raw, expected_months=MONTHS)
    all_records.append(rec)
    all_issues.append(iss)
    print(f"Partner {key.upper()}: {info['rows']} rows in, {len(rec)} records, {len(iss)} issues")

records = pd.concat(all_records, ignore_index=True)
issues = sort_issues(pd.concat(all_issues, ignore_index=True))
records.to_csv("data/clean_records.csv", index=False)
issues.to_csv("data/issues.csv", index=False)
print("Standard records:", len(records), records["status"].value_counts().to_dict())
print(issues["Issue"].value_counts().to_dict())

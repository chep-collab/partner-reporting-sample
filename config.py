"""
Settings for the demo. If you want to make it yours, this is the file to edit.
Change the partner names, places and targets below, then run make_data.py again.
"""
import datetime as dt

TODAY = dt.date(2026, 12, 10)  # the "as of" date shown in the app

MONTHS = ["2026-08", "2026-09", "2026-10", "2026-11"]
MONTH_LABEL = {"2026-08": "Aug-26", "2026-09": "Sep-26", "2026-10": "Oct-26", "2026-11": "Nov-26"}
LABEL_TO_MONTH = {v: k for k, v in MONTH_LABEL.items()}

INDICATORS = {
    "CASH_HH": "Households receiving cash",
    "WATER_PPL": "People with safe water access",
    "KITS": "Hygiene kits distributed",
    "SESSIONS": "Community sessions held",
}

# Three invented partners. "target" is the monthly target for a standard sized location.
PARTNERS = {
    "A": {"name": "Partner A", "full": "Lake Rift Relief", "county": "Turkana",
          "locs": ["Lodwar", "Kakuma", "Lokichar"],
          "target": {"CASH_HH": 320, "WATER_PPL": 1600, "KITS": 420, "SESSIONS": 12}},
    "B": {"name": "Partner B", "full": "Northern Community Action", "county": "Marsabit",
          "locs": ["Moyale", "Laisamis", "North Horr"],
          "target": {"CASH_HH": 280, "WATER_PPL": 1400, "KITS": 380, "SESSIONS": 10}},
    "C": {"name": "Partner C", "full": "Garissa Women's Initiative", "county": "Garissa",
          "locs": ["Balambala", "Ijara", "Fafi"],
          "target": {"CASH_HH": 240, "WATER_PPL": 1200, "KITS": 320, "SESSIONS": 8}},
}
SIZE = [0.9, 1.0, 1.1]  # the three locations of each partner are slightly different in size

# Breakdowns by sex. Each partner also reports "of which women and girls" (or female headed households)
# next to two of the main indicators. "parent" is the total the breakdown must stay below.
BREAKDOWNS = {
    "CASH_HH_F": {"parent": "CASH_HH", "label": "Female headed households"},
    "WATER_PPL_F": {"parent": "WATER_PPL", "label": "Women and girls with safe water access"},
}
ALL_IND = {**INDICATORS, **{k: v["label"] for k, v in BREAKDOWNS.items()}}

# Approximate positions of the places, used for the map (latitude, longitude). Adjust to your own places.
PLACE_COORDS = {
    "Lodwar": (3.12, 35.60), "Kakuma": (3.71, 34.86), "Lokichar": (2.38, 35.64),
    "Moyale": (3.52, 39.06), "Laisamis": (1.60, 37.82), "North Horr": (3.32, 37.07),
    "Balambala": (-0.02, 39.62), "Ijara": (-1.55, 40.30), "Fafi": (-0.17, 40.35),
}

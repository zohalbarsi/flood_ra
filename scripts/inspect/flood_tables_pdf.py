"""Key tables of the flood and migration summaries as a PDF.

Reads the aggregate tables of scripts/inspect/flood_migration.py (output/tables/flood_*.csv),
so it runs anywhere the repository is, without the server data. The takeaway line under each
title is computed from the table, so it stays right when the tables are rebuilt. Needs reportlab.
    python scripts/inspect/flood_tables_pdf.py
Writes output/reports/flood_key_tables.pdf.
"""
from __future__ import annotations

import datetime
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "output" / "tables"
OUT = ROOT / "output" / "reports" / "flood_key_tables.pdf"
MAPS = ["nc_fldex", "sfincs"]  # the maps with a usable comparison group
GROUPS = ["not flooded", "light", "heavy"]
BEFORE, AFTER = [2016, 2017, 2018], 2019
RANGE = "2016\u201318"  # label of the years before the flood
DASH = "\u2013"
PRE, POST = (2014, 2017), (2017, 2020)

FONT, BOLD, ITALIC = "Times-Roman", "Times-Bold", "Times-Italic"
GREY = colors.HexColor("#333333")
STYLE = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=17, leading=21, spaceAfter=4),
    "subtitle": ParagraphStyle("subtitle", fontName=ITALIC, fontSize=11, leading=14, spaceAfter=14, textColor=GREY),
    "head": ParagraphStyle("head", fontName=BOLD, fontSize=11.5, leading=14, spaceAfter=2),
    "take": ParagraphStyle("take", fontName=ITALIC, fontSize=10, leading=13, spaceAfter=6),
    "body": ParagraphStyle("body", fontName=FONT, fontSize=10, leading=13.5, spaceAfter=5),
    "bullet": ParagraphStyle("bullet", fontName=FONT, fontSize=10, leading=13.5, leftIndent=12, bulletIndent=0,
                             spaceAfter=3),
    "note": ParagraphStyle("note", fontName=FONT, fontSize=8.5, leading=10.5, textColor=GREY, spaceBefore=4),
}


def num(v: float, digits: int = 1, sign: bool = False) -> str:
    """A number for a table cell, with an en dash for minus (the built-in fonts have no minus sign)."""
    if pd.isna(v):
        return ""
    s = f"{v:+,.{digits}f}" if sign else f"{v:,.{digits}f}"
    return s.replace("-", DASH)


def pct(v: float) -> str:
    return num(100 * v)


def pts(v: float) -> str:
    return num(100 * v, sign=True)


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv")


def pooled(d: pd.DataFrame, keys: list[str], numer: str, denom: str, years: list[int]) -> pd.Series:
    """Rate over the given years: sum of the numerators over sum of the denominators."""
    x = d[d["year"].isin(years)].groupby(keys)[[numer, denom]].sum()
    return x[numer] / x[denom].where(x[denom] > 0)


def table(header: list[list[str]], rows: list[list[str]], widths: list[float], spans=(), bold=(), sections=(),
          text_cols: int = 1) -> Table:
    """A booktabs-style table: rules above and below the header and at the bottom, no vertical lines.
    spans: (header row, first col, last col) group labels, underlined; bold: body rows in bold;
    sections: body rows that label a block (italic, across the table)."""
    nh = len(header)
    st = [("FONT", (0, 0), (-1, -1), FONT, 9.5),
          ("ALIGN", (text_cols, 0), (-1, -1), "RIGHT"), ("ALIGN", (0, 0), (text_cols - 1, -1), "LEFT"),
          ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
          ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
          ("LINEBELOW", (0, nh - 1), (-1, nh - 1), 0.5, colors.black),
          ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
          ("TOPPADDING", (0, 0), (-1, -1), 1.8), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    for r, c0, c1 in spans:
        st += [("SPAN", (c0, r), (c1, r)), ("ALIGN", (c0, r), (c1, r), "CENTER"),
               ("LINEBELOW", (c0, r), (c1, r), 0.5, colors.black)]
    for b in bold:
        st.append(("FONT", (0, nh + b), (-1, nh + b), BOLD, 9.5))
    for s in sections:
        st += [("SPAN", (0, nh + s), (-1, nh + s)), ("FONT", (0, nh + s), (-1, nh + s), ITALIC, 9.5),
               ("TOPPADDING", (0, nh + s), (-1, nh + s), 5)]
    t = Table(header + rows, colWidths=[w * inch for w in widths], repeatRows=nh, hAlign="LEFT")
    t.setStyle(TableStyle(st))
    return t


def block(title: str, take: str, tbl: Table, note: str) -> KeepTogether:
    return KeepTogether([Paragraph(title, STYLE["head"]), Paragraph(take, STYLE["take"]), tbl,
                         Paragraph(note, STYLE["note"]), Spacer(1, 18)])


def maps_table() -> KeepTogether:
    c = read("flood_cohort")
    c = c[c["year"] == c["year"].min()]  # the cohort's households per group (the same every year)
    w = c.pivot_table(index="measure", columns="group", values="households", aggfunc="sum").reindex(columns=GROUPS)
    flooded = (w["light"] + w["heavy"]) / w.sum(axis=1)
    rows = [[m, *[num(w.loc[m, g] / 1000) for g in GROUPS], pct(flooded[m])] for m in w.index]
    take = (f"Between {flooded.min():.0%} ({flooded.idxmin()}) and {flooded.max():.0%} ({flooded.idxmax()}) of the "
            "2017 households live in block groups a map calls flooded.")
    tbl = table([["", "2017 households (thousands)", "", "", ""],
                 ["Flood map", "Not flooded", "Light", "Heavy", "In flooded\nareas (%)"]],
                rows, [1.3, 1.1, 1.0, 1.0, 1.4], spans=[(0, 1, 3)])
    return block("Table 1. How much each flood map counts as flooded", take, tbl,
                 "Households in NC flood block groups in 2017 (primary families, 34 counties). Light: share of the "
                 "area flooded below the median of the flooded block groups; heavy: the median or more. asu_s1 "
                 "leaves too few households unflooded for a comparison group, and gfd mostly marks the coast and "
                 "sounds; the other tables use nc_fldex and sfincs.")


def moves_table() -> KeepTogether:
    m = read("flood_moves")
    iu, mi = m[(m["dataset"] == "infoUSA") & (m["quartile"] == -1)], m[m["dataset"] == "MIGRATE"]
    k = ["measure", "group"]
    data = {"iu": (pooled(iu, k, "left_bg", "households", BEFORE), pooled(iu, k, "left_bg", "households", [AFTER])),
            "mi": (pooled(mi, k, "moved_out", "population", BEFORE),
                   pooled(mi, k, "moved_out", "population", [AFTER]))}
    vs = {}
    rows = []
    for mp in MAPS:
        for g in GROUPS:
            row = [mp if g == GROUPS[0] else "", g]
            for s, (b, a) in data.items():
                change = a[(mp, g)] - b[(mp, g)]
                base = a[(mp, GROUPS[0])] - b[(mp, GROUPS[0])]
                vs[(s, mp, g)] = change - base
                row += [pct(b[(mp, g)]), pct(a[(mp, g)]), pts(change), "" if g == GROUPS[0] else pts(change - base)]
            rows.append(row)
    take = ("In 2019 the share leaving heavily flooded block groups rose "
            f"{pts(vs[('iu', MAPS[0], 'heavy')])} points more than in non-flooded ones in infoUSA and "
            f"{pts(vs[('mi', MAPS[0], 'heavy')])} in MIGRATE ({MAPS[0]}; {MAPS[1]}: "
            f"{pts(vs[('iu', MAPS[1], 'heavy')])} and {pts(vs[('mi', MAPS[1], 'heavy')])}).")
    head = [RANGE, str(AFTER), "Change", "vs not\nflooded"]
    tbl = table([["", "", "infoUSA households (%)", "", "", "", "MIGRATE people (%)", "", "", ""],
                 ["Map", "Group", *head, *head]],
                rows, [0.65, 0.8, *[0.6] * 8], spans=[(0, 2, 5), (0, 6, 9)], text_cols=2)
    return block("Table 2. Share leaving their block group in a year, before and after the flood", take, tbl,
                 f"infoUSA: primary families in a flood block group the year before; MIGRATE: people. {RANGE} pools "
                 f"the three years before the flood; {AFTER} holds the moves between the 2018 and 2019 files (MIGRATE: "
                 "2018 to 2019). Change and vs not flooded (the change minus the non-flooded change) in percentage "
                 "points.")


def ratio_table() -> KeepTogether:
    g = read("flood_gaps")
    g = g[(g["outcome"] == "left_bg") & (g["comparison"] == "heavy vs not flooded") & g["measure"].isin(MAPS)]
    w = g.pivot_table(index="year", columns=["measure", "dataset"], values="ratio")
    cols = [(mp, ds) for mp in MAPS for ds in ("infoUSA", "MIGRATE")]
    rows = [[str(y), *[num(w.loc[y, c], 2) if c in w.columns else "" for c in cols]] for y in w.index]
    bold = [i for i, y in enumerate(w.index) if y == AFTER]
    pre = w[w.index < AFTER]
    iu, mi = (MAPS[0], "infoUSA"), (MAPS[0], "MIGRATE")
    take = (f"Heavily flooded / non-flooded, {MAPS[0]}: infoUSA {num(pre[iu].min(), 2)}{DASH}{num(pre[iu].max(), 2)} "
            f"before the flood, {num(w.loc[AFTER, iu], 2)} in {AFTER}, {num(w.loc[AFTER + 1, iu], 2)} in "
            f"{AFTER + 1}; MIGRATE {num(pre[mi].min(), 2)}{DASH}{num(pre[mi].max(), 2)} before, "
            f"{num(w.loc[AFTER, mi], 2)} in {AFTER}.")
    tbl = table([["", MAPS[0], "", MAPS[1], ""], ["Year", "infoUSA", "MIGRATE", "infoUSA", "MIGRATE"]],
                rows, [0.8, 1.1, 1.1, 1.1, 1.1], spans=[(0, 1, 2), (0, 3, 4)], bold=bold)
    return block("Table 3. Share leaving the block group: heavily flooded divided by not flooded, by year", take,
                 tbl, "Ratio of the two rates (1 = the same). Unlike a difference, a ratio does not shrink when every "
                      f"group's rate falls. MIGRATE covers 2011{DASH}2019, infoUSA 2012{DASH}2024.")


def income_table() -> KeepTogether:
    m = read("flood_moves")
    q = m[(m["dataset"] == "infoUSA") & m["quartile"].between(1, 4)]
    k = ["measure", "group", "quartile"]
    change = (pooled(q, k, "left_bg", "households", [AFTER]) - pooled(q, k, "left_bg", "households", BEFORE))
    labels = {1: "1 (lowest)", 2: "2", 3: "3", 4: "4 (highest)"}
    rows, diff = [], {}
    for qq, lab in labels.items():
        row = [lab]
        for mp in MAPS:
            nf, hv = change[(mp, "not flooded", qq)], change[(mp, "heavy", qq)]
            diff[(mp, qq)] = hv - nf
            row += [pts(nf), pts(hv), pts(hv - nf)]
        rows.append(row)
    take = (f"Relative to non-flooded areas, the {AFTER} rise in heavily flooded areas was "
            f"{pts(diff[(MAPS[0], 1)])} points in the lowest income quartile and {pts(diff[(MAPS[0], 4)])} in the "
            f"highest ({MAPS[0]}; {MAPS[1]}: {pts(diff[(MAPS[1], 1)])} and {pts(diff[(MAPS[1], 4)])}).")
    head = ["Not flooded", "Heavy", "Difference"]
    tbl = table([["", MAPS[0], "", "", MAPS[1], "", ""], ["Income quartile", *head, *head]],
                rows, [1.2, 0.9, 0.75, 0.85, 0.9, 0.75, 0.85], spans=[(0, 1, 3), (0, 4, 6)])
    return block(f"Table 4. Change in the share leaving the block group, {AFTER} vs {RANGE}, by income", take, tbl,
                 "infoUSA, in percentage points. Income quartile the year before: within-year rank among the NC/SC "
                 "primary families (Data Axle's modeled income).")


def exits_table() -> KeepTogether:
    c = read("flood_cohort")
    last = int(c["year"].max())
    w = c.set_index(["measure", "group", "year"])
    rows, d = [], {}
    for mp in MAPS:
        for g in GROUPS:
            r = [mp if g == GROUPS[0] else "", g]
            r += [pct(w.loc[(mp, g, y), "not_found_share"]) for y in (2018, AFTER, last)]
            r += [pct(w.loc[(mp, g, y), "moved_share"]) for y in (AFTER, last)]
            rows.append(r)
        for y in (2018, AFTER):
            d[(mp, y)] = w.loc[(mp, "heavy", y), "not_found_share"] - w.loc[(mp, "not flooded", y), "not_found_share"]
    take = (f"Heavily flooded minus non-flooded, share not found: {pts(d[(MAPS[0], 2018)])} points in 2018 (before "
            f"the flood) and {pts(d[(MAPS[0], AFTER)])} in {AFTER} ({MAPS[0]}; {MAPS[1]}: "
            f"{pts(d[(MAPS[1], 2018)])} and {pts(d[(MAPS[1], AFTER)])}).")
    tbl = table([["", "", "Not found (%)", "", "", "Moved since 2017 (%)", ""],
                 ["Map", "Group", "2018", str(AFTER), str(last), str(AFTER), str(last)]],
                rows, [0.75, 0.85, 0.75, 0.75, 0.75, 0.9, 0.9], spans=[(0, 2, 4), (0, 5, 6)], text_cols=2)
    return block("Table 5. The 2017 households: not found in the data, and moved", take, tbl,
                 "Shares of each group's 2017 households. Not found: no record anywhere in the US files that year. "
                 "Moved: found at an address other than the 2017 one. 2018 is before the flood.")


def selection_table() -> KeepTogether:
    s = read("flood_selection")

    def diff(window, mp):
        x = s[(s["cohort_year"] == window[0]) & (s["exit_year"] == window[1]) & (s["measure"] == mp)]
        p = x.pivot_table(index=["characteristic", "value"], columns="flooded", values="exit_rate")
        return p["yes"] - p["no"]

    after_all = s[(s["cohort_year"] == POST[0]) & (s["exit_year"] == POST[1]) & (s["measure"] == "all")] \
        .set_index(["characteristic", "value"])["exit_rate"]
    spec = [(None, [("all households", "all", "All households")]),
            ("Head's age", [("head's age", v, v.replace("-", DASH))
                            for v in ("under 35", "35-44", "45-54", "55-64", "65 and over")]),
            ("Income quartile", [("income quartile", v, v) for v in ("1 (lowest)", "2", "3", "4 (highest)")]),
            ("Tenure", [("tenure", v, v) for v in ("owner", "renter")]),
            ("Race (first person)", [("race (first person)", v, v.capitalize()) for v in ("white", "black",
                                                                                           "hispanic")])]
    d = {mp: (diff(PRE, mp), diff(POST, mp)) for mp in MAPS}
    rows, sections, bold, moved = [], [], [], {}
    for section, items in spec:
        if section:
            sections.append(len(rows))
            rows.append([section] + [""] * 7)
        for key in [(c, v) for c, v, _ in items]:
            label = next(lab for c, v, lab in items if (c, v) == key)
            r = [("   " if section else "") + label, pct(after_all.get(key))]
            for mp in MAPS:
                b, a = d[mp][0].get(key), d[mp][1].get(key)
                moved[(mp, key)] = a - b
                r += [pts(b), pts(a), pts(a - b)]
            if key == ("race (first person)", "black"):
                bold.append(len(rows))
            rows.append(r)
    others = [abs(v) for (mp, (c, _)), v in moved.items()
              if mp == MAPS[0] and c in ("head's age", "income quartile", "tenure")]
    black = ("race (first person)", "black")
    take = (f"For head's age, income and tenure the flooded-comparison difference changed by at most "
            f"{num(100 * max(others))} points ({MAPS[0]}). For Black households it went from "
            f"{pts(d[MAPS[0]][0][black])} to {pts(d[MAPS[0]][1][black])} points: after the flood they left the data "
            "more in flooded areas, relative to comparison areas, than before.")
    head = ["Before", "After", "Change"]
    tbl = table([["", "", MAPS[0], "", "", MAPS[1], "", ""],
                 ["Household (in its start year)", "Exit rate (%)", *head, *head]],
                rows, [1.75, 0.8, *[0.62] * 6], spans=[(0, 2, 4), (0, 5, 7)], bold=bold, sections=sections)
    return block("Table 6. Who leaves the data: flooded minus comparison areas, before and after the flood", take,
                 tbl, f"Exit: not found three years later. Before: {PRE[0]} households not found in {PRE[1]}; after: "
                      f"{POST[0]} households not found in {POST[1]}. Columns per map: the exit rate in flooded block "
                      "groups (light or heavy) minus that of the same type of household in non-flooded ones, in "
                      "percentage points. Exit rate: all flood-county households of that type, after. Read the "
                      "change within a characteristic; a change shared by every row comes from other shifts, such "
                      "as the household mix.")


def inmovers_table() -> KeepTogether:
    im = read("flood_inmovers")
    k = ["measure", "group"]
    years = {RANGE: BEFORE, str(AFTER): [AFTER], str(AFTER + 1): [AFTER + 1]}
    rate = {y: pooled(im, k, "in_movers", "households", ys) for y, ys in years.items()}
    inc = {y: pooled(im, k, "in_pct_sum", "in_pct_n", ys) for y, ys in years.items()}
    rows = []
    for mp in MAPS:
        for g in GROUPS:
            rows.append([mp if g == GROUPS[0] else "", g, *[pct(rate[y][(mp, g)]) for y in years],
                         *[num(100 * inc[y][(mp, g)], 0) for y in years]])
    later = str(AFTER + 1)
    pc = {(y, g): num(100 * inc[y][(MAPS[0], g)], 0) for y in (RANGE, later) for g in ("heavy", "not flooded")}
    take = (f"In-movers' income percentile, heavily flooded block groups: {pc[(RANGE, 'heavy')]} before the "
            f"flood and {pc[(later, 'heavy')]} in {later}; non-flooded: {pc[(RANGE, 'not flooded')]} and "
            f"{pc[(later, 'not flooded')]} ({MAPS[0]}).")
    tbl = table([["", "", "In-movers (% of households)", "", "", "In-movers' income percentile", "", ""],
                 ["Map", "Group", *years, *years]],
                rows, [0.75, 0.85, *[0.72] * 6], spans=[(0, 2, 4), (0, 5, 7)], text_cols=2)
    return block("Table 7. Who moves in: in-movers and their income", take, tbl,
                 "infoUSA. In-movers: primary families in the block group that were not there the year before, as "
                 "a share of its primary families. Income percentile: within-year rank among NC/SC primary "
                 f"families, 0{DASH}100 (50 = middle).")


def footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont(FONT, 8)
    canvas.setFillColor(GREY)
    canvas.drawString(doc.leftMargin, 0.5 * inch, "Aggregates from output/tables/flood_*.csv "
                                                  "(scripts/inspect/flood_migration.py)")
    canvas.drawRightString(letter[0] - doc.rightMargin, 0.5 * inch, str(doc.page))
    canvas.restoreState()


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                            topMargin=0.85 * inch, bottomMargin=0.85 * inch,
                            title="Florence flooding and household moves: key tables")
    bullets = [
        f"<b>Data.</b> infoUSA (Data Axle) household panel, 2011{DASH}2024: primary families, followed when they "
        f"move or continue under a new FAMILYID. MIGRATE block-group migration flows, 2011{DASH}2019 (Agostini, "
        "Young, "
        "Fitzpatrick, Garg and Pierson, NBER Working Paper 34263, 2025).",
        "<b>Area and comparison.</b> The 34 North Carolina counties covered by the Florence flood maps. Flooded "
        "block groups are compared with the non-flooded block groups of the same counties.",
        "<b>Flood groups.</b> For each map, a block group is not flooded (none of its area), light (a share below "
        "the median of the flooded block groups) or heavy (the median or more).",
        "<b>Timing.</b> Florence made landfall in September 2018. No record in the 2018 infoUSA file was confirmed "
        f"after August 2018, so {AFTER} (the change from the 2018 to the 2019 file; in MIGRATE the moves from 2018 "
        "to 2019) is the first year after the flood.",
        f"<b>Caveats.</b> infoUSA records far fewer moves than MIGRATE (about 4{DASH}5% against 11{DASH}14% of "
        "residents "
        "leave their block group in a year); a household not found may have moved or left the files. Income is "
        "Data Axle's modeled income. Summary statistics only: no regressions or standard errors.",
    ]
    story = [Paragraph("Hurricane Florence, flooding and household moves in North Carolina", STYLE["title"]),
             Paragraph(f"Key tables, {datetime.date.today():%B %Y}", STYLE["subtitle"]),
             *[Paragraph(b, STYLE["bullet"], bulletText="•") for b in bullets],
             Spacer(1, 14), maps_table(), PageBreak(),
             moves_table(), ratio_table(), PageBreak(),
             income_table(), exits_table(), PageBreak(),
             selection_table(), inmovers_table()]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()

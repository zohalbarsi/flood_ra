"""Florence flooding and migration in the 34 NC flood counties: summary statistics.

Flood groups, for each of step 02's block-group measures: not flooded (share 0), light (below
the median of the flooded block groups), heavy (the median or more); the same rule as
migrate_explore.py. The comparison is the non-flooded block groups of the same counties.
infoUSA year t compares the t-1 and t files and MIGRATE year t holds the moves from t-1 to t,
so 2019 is the first year after the flood (September 2018).

Run on the server after step 08:
    python scripts/inspect/flood_migration.py
Writes output/logs/flood_migration.md, output/tables/flood_*.csv and
output/figures/flood_moves.png, flood_gaps.png (counts and shares only).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flood_ra import db, flood, panel, paths, settings  # noqa: E402
from flood_ra.report import pct, table  # noqa: E402

REPORT = paths.LOG_DIR / "flood_migration.md"
TABLES = paths.REPO_ROOT / "output" / "tables"
FIGURE = paths.REPO_ROOT / "output" / "figures" / "flood_moves.png"
FIGURE_GAPS = paths.REPO_ROOT / "output" / "figures" / "flood_gaps.png"
BASE = 2017                  # the cohort: households living in a flood-county block group in 2017
BEFORE = [2016, 2017, 2018]  # years before the flood (moves 2015-16 to 2017-18)
AFTER = 2019                 # first year after: moves 2018-19
PRE, POST = (2014, 2017), (2017, 2020)  # exits over three years before and after the flood
GROUPS = flood.GROUPS
COLORS = {"not flooded": "#6f6e69", "light": "#86b6ef", "heavy": "#1c5cab"}
# fixed 2017 characteristics for the exit table: label -> column of the cohort table
CHARS = {"race (first person)": "race", "head's age": "age", "income quartile": "income", "tenure": "tenure",
         "children": "children", "years at the 2017 address": "years_at_address"}
ORDER = ["white", "black", "hispanic", "asian", "other", "under 35", "35-44", "45-54", "55-64", "65 and over",
         "1 (lowest)", "2", "3", "4 (highest)", "owner", "renter", "with children", "no children", "0-1", "2-4",
         "5-9", "10 or more", "unknown"]


def panel_file(t: int) -> str:
    return (panel.DIR / f"panel_{t}.parquet").as_posix()


def merged_file(t: int) -> str:
    return (paths.MERGED / f"infousa_flood_{t}.parquet").as_posix()


def locations(con, t: int) -> None:
    """loc_cur: every household with a record in a flood block group in year t (any record type),
    with its income percentile among the NC/SC primary families of the year."""
    con.sql(f"""CREATE OR REPLACE TEMP TABLE income_rank AS
        SELECT income, coalesce(sum(n) OVER (ORDER BY income ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0)
                       / nullif(sum(n) OVER () - 1, 0) AS income_pct
        FROM (SELECT income, count(*) AS n FROM read_parquet('{panel_file(t)}')
              WHERE in_study AND prim AND income IS NOT NULL GROUP BY income)""")
    con.sql(f"""CREATE OR REPLACE TEMP TABLE loc_cur AS
        WITH m AS (SELECT trim(FAMILYID) AS fid, bg_geoid AS bg FROM read_parquet('{merged_file(t)}')
                   WHERE bg_geoid IN (SELECT bg FROM bgs)
                   QUALIFY row_number() OVER (PARTITION BY trim(FAMILYID)
                                              ORDER BY coalesce(trim(PRIMARY_FAMILY_IND) = '1', false) DESC) = 1)
        SELECT p.hhid, p.prim, m.bg, r.income_pct
        FROM read_parquet('{panel_file(t)}') p JOIN m USING (fid) LEFT JOIN income_rank r USING (income)""")


def moves(con, t: int) -> pd.DataFrame:
    """Primary families in a flood block group in t-1: found, moved and where to in t."""
    return con.sql(f"""
        SELECT o.bg, coalesce(CAST(least(4, 1 + floor(o.income_pct * 4)) AS INTEGER), 0) AS quartile,
               count(*) AS households, count(p.hhid) AS found,
               count(*) FILTER (WHERE p.moved) AS moved,
               count(*) FILTER (WHERE p.moved AND c.bg IS DISTINCT FROM o.bg) AS left_bg,
               count(*) FILTER (WHERE p.moved AND p.county IS DISTINCT FROM left(o.bg, 5)) AS left_county,
               count(*) FILTER (WHERE p.hhid IS NOT NULL AND p.state IS DISTINCT FROM 'NC') AS left_nc
        FROM loc_prev o
        LEFT JOIN (SELECT hhid, state, county, moved FROM read_parquet('{panel_file(t)}')) p USING (hhid)
        LEFT JOIN loc_cur c USING (hhid)
        WHERE o.prim GROUP BY ALL""").df().assign(year=t)


def in_movers(con, t: int) -> pd.DataFrame:
    """Primary families in a flood block group in t that were not in that block group in t-1."""
    return con.sql("""
        SELECT c.bg, count(*) AS households, count(*) FILTER (WHERE o.hhid IS NULL) AS in_movers,
               coalesce(sum(c.income_pct) FILTER (WHERE o.hhid IS NULL), 0) AS in_pct_sum,
               count(c.income_pct) FILTER (WHERE o.hhid IS NULL) AS in_pct_n,
               coalesce(sum(c.income_pct), 0) AS all_pct_sum, count(c.income_pct) AS all_pct_n
        FROM loc_cur c LEFT JOIN loc_prev o ON o.hhid = c.hhid AND o.bg = c.bg
        WHERE c.prim GROUP BY c.bg""").df().assign(year=t)


def cohort_year(con, t: int) -> pd.DataFrame:
    """Where the 2017 cohort is in year t, by 2017 block group."""
    return con.sql(f"""
        SELECT k.bg, count(*) AS households, count(*) FILTER (WHERE p.hhid IS NULL) AS not_found,
               count(*) FILTER (WHERE p.addr IS NOT NULL AND k.addr IS NOT NULL AND p.addr != k.addr) AS moved,
               count(*) FILTER (WHERE p.hhid IS NOT NULL AND p.county IS DISTINCT FROM k.county) AS other_county,
               count(*) FILTER (WHERE p.hhid IS NOT NULL AND p.state IS DISTINCT FROM 'NC') AS other_state
        FROM coh_{BASE} k
        LEFT JOIN (SELECT hhid, state, county, addr FROM read_parquet('{panel_file(t)}')) p USING (hhid)
        GROUP BY k.bg""").df().assign(year=t)


def build_cohort(con, start: int) -> None:
    """coh_<start>: primary families in an NC flood block group in `start`, with that year's
    characteristics (the bands of cohort_panel.py; income quartile among the year's NC/SC primary
    families), county, address and years at the address."""
    lor = "CASE WHEN p.lor IS NULL THEN 'unknown' WHEN p.lor <= 1 THEN '0-1' WHEN p.lor <= 4 THEN '2-4' " \
          "WHEN p.lor <= 9 THEN '5-9' ELSE '10 or more' END"
    con.sql(f"""CREATE OR REPLACE TEMP TABLE coh_{start} AS
        WITH p AS (SELECT * FROM read_parquet('{panel_file(start)}') WHERE in_study AND prim),
             q AS (SELECT quantile_cont(income, [0.25, 0.5, 0.75]) AS c FROM p),
             m AS (SELECT trim(FAMILYID) AS fid, bg_geoid AS bg FROM read_parquet('{merged_file(start)}')
                   WHERE bg_geoid IN (SELECT bg FROM bgs)
                   QUALIFY row_number() OVER (PARTITION BY trim(FAMILYID)
                                              ORDER BY coalesce(trim(PRIMARY_FAMILY_IND) = '1', false) DESC) = 1)
        SELECT p.hhid, m.bg, p.county, p.addr, {panel.race_group('p.eth_broad')} AS race,
               {panel.age_band('p.head_age')} AS age,
               CASE WHEN p.income IS NULL THEN 'unknown' WHEN p.income <= q.c[1] THEN '1 (lowest)'
                    WHEN p.income <= q.c[2] THEN '2' WHEN p.income <= q.c[3] THEN '3' ELSE '4 (highest)' END
                   AS income,
               p.tenure, {panel.children_group('p.kids')} AS children, {lor} AS years_at_address
        FROM p JOIN m USING (fid) CROSS JOIN q
        WHERE p.state = 'NC'""")


def timing(con) -> list[str]:
    """How late the 2018 and 2019 files were last confirmed (RECENCY_DATE, YYYYMM)."""
    out = []
    for t in (2018, 2019):
        if not Path(panel_file(t)).exists():
            continue
        n, late, p99 = con.sql(f"""SELECT count(recency), count(*) FILTER (WHERE recency > {t}08),
                                          quantile_disc(recency, 0.99)
                                   FROM read_parquet('{panel_file(t)}') WHERE in_study AND prim""").fetchall()[0]
        out.append(f"{t} file: {pct(late / n if n else None)} of primary families last confirmed after August "
                   f"{t}; 99% by {p99}")
    return out


def by_group(d: pd.DataFrame, fg: pd.DataFrame, keys: list[str], counts: list[str]) -> pd.DataFrame:
    """Sum block-group counts to measure x flood group."""
    x = d.merge(fg, on="bg")
    return x.groupby(["measure", "group", *keys], as_index=False)[counts].sum()


def share(num: pd.Series, den: pd.Series) -> pd.Series:
    return num / den.where(den > 0)


def before_after(d: pd.DataFrame, keys: list[str], num: str, den: str, after: list[int]) -> pd.DataFrame:
    """Pooled share in the years before the flood and in each `after` year, per keys."""
    pre = d[d["year"].isin(BEFORE)].groupby(keys)[[num, den]].sum()
    out = pd.DataFrame({"before": share(pre[num], pre[den])})
    for y in after:
        a = d[d["year"] == y].groupby(keys)[[num, den]].sum()
        out[str(y)] = share(a[num], a[den])
    return out.reset_index()


def selection(con, start: int, end: int) -> pd.DataFrame:
    """Exits of the `start` households (not found in `end`) by characteristic in `start`, for everyone
    and, per measure, in flooded (light or heavy) and non-flooded block groups: households, exits, the
    exit rate, and the share of each value among all the area's households and among those still found."""
    rows = []
    for label, col in [("all households", None), *CHARS.items()]:
        value = "'all'" if col is None else f"k.{col}"
        rows.append(con.sql(f"""
            SELECT {value} AS value, 'all' AS measure, 'all' AS flooded, count(*) AS households,
                   count(*) FILTER (WHERE f.hhid IS NULL) AS exited
            FROM coh_{start} k LEFT JOIN found_{start}_{end} f USING (hhid) GROUP BY ALL
            UNION ALL
            SELECT {value}, g.measure, CASE WHEN g."group" = 'not flooded' THEN 'no' ELSE 'yes' END,
                   count(*), count(*) FILTER (WHERE f.hhid IS NULL)
            FROM coh_{start} k JOIN fg g USING (bg) LEFT JOIN found_{start}_{end} f USING (hhid)
            GROUP BY ALL""").df().assign(characteristic=label))
    d = pd.concat(rows, ignore_index=True)
    d["value"] = d["value"].fillna("unknown").astype(str)
    d["exit_rate"] = share(d["exited"], d["households"])
    area = [d["characteristic"], d["measure"], d["flooded"]]
    found = d["households"] - d["exited"]
    d["share_all"] = d["households"] / d["households"].groupby(area).transform("sum")
    d["share_found"] = found / found.groupby(area).transform("sum")
    rank = {c: i for i, c in enumerate(["all households", *CHARS])}
    d = d.sort_values(["characteristic", "value", "measure", "flooded"], key=lambda s: (
        s.map(rank) if s.name == "characteristic" else
        s.map(lambda x: ORDER.index(x) if x in ORDER else 99) if s.name == "value" else s))
    return d.assign(cohort_year=start, exit_year=end)[[
        "cohort_year", "exit_year", "characteristic", "value", "measure", "flooded", "households", "exited",
        "exit_rate", "share_all", "share_found"]]


def gaps(mvg: pd.DataFrame, mgg: pd.DataFrame) -> pd.DataFrame:
    """Light and heavy vs not flooded (difference and ratio of the rates), by measure and year: infoUSA
    (leaving the block group, not found the next year) and MIGRATE (leaving the block group)."""
    out = []
    for ds, d, outcomes in (("infoUSA", mvg[mvg["quartile"] == -1], ("left_bg", "not_found")),
                            ("MIGRATE", mgg, ("left_bg",))):
        for o in outcomes:
            w = d.pivot_table(index=["measure", "year"], columns="group", values=f"{o}_rate")
            for g in ("light", "heavy"):
                if g in w.columns and "not flooded" in w.columns:
                    out.append(pd.DataFrame({"gap": w[g] - w["not flooded"], "ratio": share(w[g], w["not flooded"])})
                               .reset_index().assign(dataset=ds, outcome=o, comparison=f"{g} vs not flooded"))
    return pd.concat(out, ignore_index=True)[["dataset", "outcome", "comparison", "measure", "year", "gap", "ratio"]]


def plot_gaps(gp: pd.DataFrame, measures: list[str], path: Path) -> None:
    """Heavy vs not flooded, share leaving the block group, by year: difference (top row) and ratio
    (bottom row), infoUSA and MIGRATE."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink2, grid, axis = "#52514e", "#e1e0d9", "#c3c2b7"
    series = {"infoUSA": ("infoUSA households", "#2a78d6"), "MIGRATE": ("MIGRATE people", "#eb6834")}
    g = gp[(gp["outcome"] == "left_bg") & (gp["comparison"] == "heavy vs not flooded")]
    rows = [("gap", "difference, points", lambda v, _: "0" if abs(v) < 1e-9 else f"{100 * v:+.1f}"),
            ("ratio", "ratio", lambda v, _: f"{v:.2f}")]
    fig, axes = plt.subplots(2, len(measures), figsize=(3.6 * len(measures), 6.8), sharey="row", sharex=True,
                             layout="constrained", squeeze=False)
    for i, (col, ylabel, fmt) in enumerate(rows):
        ends = []
        for j, m in enumerate(measures):
            ax = axes[i, j]
            if col == "gap":
                ax.axhline(0, color=axis, lw=0.9)
            for ds, (label, color) in series.items():
                s = g[(g["measure"] == m) & (g["dataset"] == ds)].sort_values("year")
                ax.plot(s["year"], s[col], color=color, lw=1.6, marker="o", ms=3.5, label=label)
                if j == 0 and len(s):
                    ends.append((label, s["year"].iloc[-1], s[col].iloc[-1]))
            if i == 0:
                ax.set_title(m)
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(fmt))
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True, nbins=5))
            ax.set_xlim(g["year"].min() - 0.5, g["year"].max() + 3.2)  # room for the line labels
            ax.grid(axis="y", color=grid, linewidth=0.6)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            ax.tick_params(length=0)
        ax = axes[i, 0]
        ax.set_ylabel(ylabel, color=ink2)
        lo, hi = ax.get_ylim()
        placed = []
        for label, x, y in sorted(ends, key=lambda p: p[2]):  # direct labels on the first panel, spread apart
            placed.append(max(y, placed[-1] + 0.08 * (hi - lo)) if placed else y)
            ax.annotate(label.split()[0], (x, placed[-1]), xytext=(4, 0), textcoords="offset points",
                        va="center", fontsize=8.5, color=ink2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper right", ncol=2, frameon=False)
    fig.suptitle("Heavily flooded vs non-flooded block groups: share leaving the block group each year",
                 x=0.01, ha="left", fontsize=12)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def plot(infousa: pd.DataFrame, migrate: pd.DataFrame, measures: list[str], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, grid, axis = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": axis, "text.color": ink, "xtick.color": ink2,
                         "ytick.color": ink2, "axes.titlesize": 10.5, "axes.titlelocation": "left"})
    rows = [("infoUSA households", infousa), ("MIGRATE people", migrate)]
    fig, axes = plt.subplots(2, len(measures), figsize=(3.6 * len(measures), 7.2), sharey="row", sharex=True,
                             layout="constrained", squeeze=False)
    first = int(min(infousa["year"].min(), migrate["year"].min()))
    last = int(max(infousa["year"].max(), migrate["year"].max()))
    ends = {}
    for i, (label, d) in enumerate(rows):
        for j, m in enumerate(measures):
            ax = axes[i, j]
            x = d[d["measure"] == m]
            for g in GROUPS:
                s = x[x["group"] == g].sort_values("year")
                ax.plot(s["year"], s["rate"], color=COLORS[g], lw=1.6, marker="o", ms=3.5, label=g)
                if j == 0 and len(s):
                    ends.setdefault(i, []).append((g, s["year"].iloc[-1], s["rate"].iloc[-1]))
            ax.set_title(f"{label}: {m}")
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
                lambda v, _: f"{100 * v:.1f}".rstrip("0").rstrip(".") + "%"))
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True, nbins=5))
            ax.set_xlim(first - 0.5, last + 2.2)  # room for the line labels
            ax.grid(axis="y", color=grid, linewidth=0.6)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            ax.tick_params(length=0)
    for i, pts in ends.items():  # direct labels on the first panel of each row, spread apart
        ax = axes[i, 0]
        lo, hi = ax.get_ylim()
        placed = []
        for g, x, y in sorted(pts, key=lambda p: p[2]):
            placed.append(max(y, placed[-1] + 0.07 * (hi - lo)) if placed else y)
            ax.annotate(g, (x, placed[-1]), xytext=(4, 0), textcoords="offset points", va="center",
                        fontsize=8.5, color=ink2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper right", ncol=3, frameon=False)
    fig.suptitle("Share leaving their block group each year, by flood exposure of the block group "
                 "(NC flood counties)", x=0.01, ha="left", fontsize=12)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def main() -> None:
    first, last = settings.FIRST_YEAR or 2011, settings.LAST_YEAR or 2024
    years = [t for t in range(first, last + 1) if Path(panel_file(t)).exists() and Path(merged_file(t)).exists()]
    missing = sorted(set(range(first, last + 1)) - set(years))
    if not flood.BG.exists() or BASE not in years or len(years) < 2:
        sys.exit(f"needs {flood.BG} (step 02) and the panel and merged files (steps 04 and 08)")
    # exit windows (households in the start year, not found in the end year)
    windows = sorted(w for w in {(BASE, AFTER), (BASE, last), PRE, POST} if w[0] in years and w[1] in years)
    for folder in (TABLES, FIGURE.parent):
        folder.mkdir(parents=True, exist_ok=True)
    con = db.connect(threads=paths.THREADS * paths.PARALLEL)
    fg = flood.groups()
    measures = sorted(fg["measure"].unique())
    con.register("fg_df", fg)
    con.sql("CREATE OR REPLACE TEMP TABLE fg AS SELECT * FROM fg_df")
    con.sql("CREATE OR REPLACE TEMP TABLE bgs AS SELECT DISTINCT bg FROM fg")
    for start in sorted({w[0] for w in windows}):
        build_cohort(con, start)

    # one pass over the years, keeping the flood block-group locations of the year before
    mv, im, co = [], [], []
    for i, t in enumerate(years):
        locations(con, t)
        if i and years[i - 1] == t - 1:
            mv.append(moves(con, t))
            im.append(in_movers(con, t))
        if t > BASE:
            co.append(cohort_year(con, t))
        for start, end in windows:
            if end == t:
                con.sql(f"""CREATE OR REPLACE TEMP TABLE found_{start}_{end} AS
                            SELECT hhid FROM read_parquet('{panel_file(t)}')
                            WHERE hhid IN (SELECT hhid FROM coh_{start})""")
        con.sql("CREATE OR REPLACE TEMP TABLE loc_prev AS SELECT * FROM loc_cur")
        print(f"  {t}: done", flush=True)
    mv, im, co = (pd.concat(x, ignore_index=True) for x in (mv, im, co))

    # 0. sample
    sample = by_group(con.sql(f"SELECT bg, count(*) AS households FROM coh_{BASE} GROUP BY bg").df(), fg, [],
                      ["households"])
    bgs = fg.groupby(["measure", "group"], as_index=False).size().rename(columns={"size": "block_groups"})
    sample = bgs.merge(sample, on=["measure", "group"], how="left")

    # 1. who exits
    sel = pd.concat([selection(con, *w) for w in windows], ignore_index=True)
    sel.round(4).to_csv(TABLES / "flood_selection.csv", index=False)

    # 2. where the 2017 households are
    cg = by_group(co, fg, ["year"], ["households", "not_found", "moved", "other_county", "other_state"])
    for c in ("not_found", "moved", "other_county", "other_state"):
        cg[f"{c}_share"] = share(cg[c], cg["households"])
    cg.round(4).to_csv(TABLES / "flood_cohort.csv", index=False)

    # 3-4. year-to-year moves, infoUSA and MIGRATE
    mvg = by_group(mv, fg, ["year", "quartile"], ["households", "found", "moved", "left_bg", "left_county", "left_nc"])
    allq = mvg.groupby(["measure", "group", "year"], as_index=False).sum(numeric_only=True).assign(quartile=-1)
    mvg = pd.concat([allq, mvg], ignore_index=True)
    for c in ("left_bg", "left_county", "left_nc"):
        mvg[f"{c}_rate"] = share(mvg[c], mvg["households"])
    mvg["not_found_rate"] = share(mvg["households"] - mvg["found"], mvg["households"])
    mg = pd.read_csv(TABLES / "migrate_bg.csv", dtype={"bg": str})
    mg["out_county"] = mg["out_other_county"] + mg["out_other_state"]
    mgg = by_group(mg, fg, ["year"], ["population", "moved_out", "out_county", "out_other_state", "moved_in"])
    for c, n in (("moved_out", "left_bg"), ("out_county", "left_county"), ("out_other_state", "left_state"),
                 ("moved_in", "in")):
        mgg[f"{n}_rate"] = share(mgg[c], mgg["population"])
    pd.concat([mvg.assign(dataset="infoUSA"), mgg.assign(dataset="MIGRATE", quartile=-1)], ignore_index=True) \
        .round(5).to_csv(TABLES / "flood_moves.csv", index=False)

    # 5. who moves in
    img = by_group(im, fg, ["year"], ["households", "in_movers", "in_pct_sum", "in_pct_n", "all_pct_sum", "all_pct_n"])
    img["in_rate"] = share(img["in_movers"], img["households"])
    img["in_income_pct"] = share(img["in_pct_sum"], img["in_pct_n"])
    img["all_income_pct"] = share(img["all_pct_sum"], img["all_pct_n"])
    img.round(4).to_csv(TABLES / "flood_inmovers.csv", index=False)

    gp = gaps(mvg, mgg)
    gp.round(5).to_csv(TABLES / "flood_gaps.csv", index=False)

    plot(mvg[mvg["quartile"] == -1].rename(columns={"left_bg_rate": "rate"}),
         mgg.rename(columns={"left_bg_rate": "rate"}), measures, FIGURE)
    plot_gaps(gp, measures, FIGURE_GAPS)
    write_report(con, fg, sample, sel, cg, mvg, mgg, img, gp, measures, years, missing, last)
    print(f"wrote {REPORT}, output/tables/flood_*.csv, {FIGURE.name} and {FIGURE_GAPS.name}")


def pp(v) -> str:
    return "" if pd.isna(v) else f"{100 * v:+.1f}"


def write_report(con, fg, sample, sel, cg, mvg, mgg, img, gp, measures, years, missing, last) -> None:
    order = lambda d: d.assign(_g=d["group"].map({g: i for i, g in enumerate(GROUPS)})) \
        .sort_values(["measure", "_g"]).drop(columns="_g")  # noqa: E731
    num = lambda s: s.map(lambda v: "" if pd.isna(v) else f"{v:,.0f}")  # noqa: E731
    s0 = order(sample)
    t0 = pd.DataFrame({"measure": s0["measure"], "group": s0["group"], "block groups": num(s0["block_groups"]),
                       f"{BASE} households": num(s0["households"])})

    total = sample.groupby("measure")["block_groups"].sum()
    flooded = sample[sample["group"] != "not flooded"].groupby("measure")["block_groups"].sum()
    small = [m for m in measures if total[m] - flooded.get(m, 0) < 0.1 * total[m]]
    maps = ("Block groups each map calls flooded (light or heavy): " + "; ".join(
        f"{m} {flooded.get(m, 0):,} of {total[m]:,} ({flooded.get(m, 0) / total[m]:.0%})" for m in measures) + "."
        + (f" With {', '.join(small)} the comparison group is under a tenth of the block groups ("
           + ", ".join(f"{total[m] - flooded.get(m, 0):,}" for m in small) + "), too small to rely on."
           if small else ""))

    def window(start, end):  # one exit window of the selection table
        return sel[(sel["cohort_year"] == start) & (sel["exit_year"] == end)]

    def flooded_minus(w, m):  # exit rate, flooded minus not flooded, per (characteristic, value)
        f = w[w["measure"] == m].pivot_table(index=["characteristic", "value"], columns="flooded", values="exit_rate")
        return f["yes"] - f["no"] if {"yes", "no"} <= set(f.columns) else pd.Series(dtype=float)

    s1 = window(BASE, last)
    keys = list(s1[["characteristic", "value"]].drop_duplicates().itertuples(index=False, name=None))
    allr = s1[s1["measure"] == "all"].set_index(["characteristic", "value"])["exit_rate"]
    t1 = pd.DataFrame({"characteristic": [c for c, _ in keys], "value": ["" if v == "all" else v for _, v in keys],
                       "exit rate": [pct(allr.get(k)) for k in keys]})
    for m in measures:
        diff = flooded_minus(s1, m)
        t1[m] = [pp(diff.get(k)) for k in keys]

    usable = [m for m in measures if m not in small]
    pre, post = window(*PRE), window(*POST)
    t1b = None
    if len(pre) and len(post):
        t1b = pd.DataFrame({("", "characteristic"): [c for c, _ in keys],
                            ("", "value"): ["" if v == "all" else v for _, v in keys]})
        for m in usable:
            b, a = flooded_minus(pre, m), flooded_minus(post, m)
            t1b[(m, "before")] = [pp(b.get(k)) for k in keys]
            t1b[(m, "after")] = [pp(a.get(k)) for k in keys]
            t1b[(m, "change")] = [pp(a.get(k) - b.get(k)) if k in a.index and k in b.index else "" for k in keys]
        t1b.columns = pd.MultiIndex.from_tuples(t1b.columns)

    g3 = gp[(gp["outcome"] == "left_bg") & (gp["comparison"] == "heavy vs not flooded")]
    w3 = g3.pivot_table(index="year", columns=["measure", "dataset"], values="gap")
    t3b = pd.DataFrame({("", "year"): w3.index.astype(int)})
    for m in measures:
        for ds in ("infoUSA", "MIGRATE"):
            t3b[(m, ds)] = w3[(m, ds)].map(pp).values if (m, ds) in w3.columns else ""
    t3b.columns = pd.MultiIndex.from_tuples(t3b.columns)
    r3 = g3.pivot_table(index="year", columns=["measure", "dataset"], values="ratio")
    t3c = pd.DataFrame({("", "year"): r3.index.astype(int)})
    for m in measures:
        for ds in ("infoUSA", "MIGRATE"):
            t3c[(m, ds)] = (r3[(m, ds)].map(lambda v: "" if pd.isna(v) else f"{v:.2f}").values
                            if (m, ds) in r3.columns else "")
    t3c.columns = pd.MultiIndex.from_tuples(t3c.columns)

    w = cg.pivot_table(index=["measure", "group"], columns="year",
                       values=["households", "not_found_share", "moved_share", "other_county_share",
                               "other_state_share"]).reset_index()
    w = order(w.set_axis(["measure", "group", *[f"{a}_{b}" for a, b in w.columns[2:]]], axis=1))
    col = lambda name, y: w[f"{name}_{y}"] if f"{name}_{y}" in w else pd.Series(index=w.index, dtype=float)  # noqa
    t2 = pd.DataFrame({"measure": w["measure"], "group": w["group"],
                       "households": num(col("households", AFTER)),
                       "not found 2018": col("not_found_share", 2018).map(pct),
                       f"not found {AFTER}": col("not_found_share", AFTER).map(pct),
                       f"not found {last}": col("not_found_share", last).map(pct),
                       f"moved {AFTER}": col("moved_share", AFTER).map(pct),
                       f"moved {last}": col("moved_share", last).map(pct),
                       f"other county {last}": col("other_county_share", last).map(pct),
                       f"other state {last}": col("other_state_share", last).map(pct)})

    iu = before_after(mvg[mvg["quartile"] == -1], ["measure", "group"], "left_bg", "households", [AFTER])
    mi = before_after(mgg, ["measure", "group"], "moved_out", "population", [AFTER])
    t3 = order(iu.merge(mi, on=["measure", "group"], how="outer", suffixes=("_iu", "_mi")))
    for s in ("iu", "mi"):
        t3[f"change_{s}"] = t3[f"{AFTER}_{s}"] - t3[f"before_{s}"]
        base = t3[t3["group"] == "not flooded"].set_index("measure")[f"change_{s}"]
        t3[f"vs_{s}"] = (t3[f"change_{s}"] - t3["measure"].map(base)).where(t3["group"] != "not flooded")
    t3s = pd.DataFrame({("", "measure"): t3["measure"], ("", "group"): t3["group"]})
    for s, name in (("iu", "infoUSA"), ("mi", "MIGRATE")):
        t3s[(name, "before")] = t3[f"before_{s}"].map(pct)
        t3s[(name, str(AFTER))] = t3[f"{AFTER}_{s}"].map(pct)
        t3s[(name, "change")] = t3[f"change_{s}"].map(pp)
        t3s[(name, "vs not flooded")] = t3[f"vs_{s}"].map(pp)
    t3s.columns = pd.MultiIndex.from_tuples(t3s.columns)

    q = before_after(mvg[mvg["quartile"].between(1, 4)], ["measure", "group", "quartile"], "left_bg",
                     "households", [AFTER])
    q["change"] = q[str(AFTER)] - q["before"]
    qw = q.pivot_table(index=["measure", "quartile"], columns="group", values="change").reset_index()
    t4 = pd.DataFrame({"measure": qw["measure"], "income quartile": qw["quartile"].map(
        {1: "1 (lowest)", 2: "2", 3: "3", 4: "4 (highest)"}),
        "not flooded": qw.get("not flooded", pd.Series(dtype=float)).map(pp),
        "heavy": qw.get("heavy", pd.Series(dtype=float)).map(pp)})
    t4["heavy minus not flooded"] = (qw.get("heavy") - qw.get("not flooded")).map(pp) \
        if {"heavy", "not flooded"} <= set(qw.columns) else ""

    r = before_after(img, ["measure", "group"], "in_movers", "households", [AFTER, AFTER + 1])
    p = before_after(img, ["measure", "group"], "in_pct_sum", "in_pct_n", [AFTER, AFTER + 1])
    t5 = order(r.merge(p, on=["measure", "group"], suffixes=("_r", "_p")))
    t5s = pd.DataFrame({("", "measure"): t5["measure"], ("", "group"): t5["group"]})
    for y in ("before", str(AFTER), str(AFTER + 1)):
        t5s[("in-movers, share", y)] = t5[f"{y}_r"].map(pct)
    for y in ("before", str(AFTER), str(AFTER + 1)):
        t5s[("their income percentile", y)] = t5[f"{y}_p"].map(lambda v: "" if pd.isna(v) else f"{100 * v:.0f}")
    t5s.columns = pd.MultiIndex.from_tuples(t5s.columns)

    before = f"{BEFORE[0]}-{BEFORE[-1]}"
    REPORT.write_text("\n".join([
        "# Florence flooding and migration, NC flood counties (counts and shares only)", "",
        "Flood groups, for each measure (step 02's block-group share flooded): **not flooded** (share 0), "
        "**light** (below the median of the flooded block groups), **heavy** (the median or more). The "
        "comparison is the non-flooded block groups of the same 34 counties. infoUSA year t compares the "
        f"t-1 and t files and MIGRATE year t holds the moves from t-1 to t, so {AFTER} is the first year after "
        f"the flood (September 2018); 'before' pools {before}. Timing check: " + "; ".join(timing(con)) + ".", "",
        "## Sample", "",
        f"{BASE} households: the {BASE} cohort (primary families in NC, `cohort_panel.py`) living in a flood "
        "block group in 2017.", "",
        *table(t0),
        maps, "",
        f"## 1. Who exits ({BASE} cohort, not found in {last})", "",
        f"Exit rate: share of the {BASE} households of that type not found in {last}. One column per flood "
        "measure: the exit rate in flooded block groups (light or heavy) minus the rate for the same type of "
        "household in non-flooded ones, in points. Read within a characteristic: if, say, owners and renters "
        "show about the same number, flooding did not change which of them left the data. A shift shared by "
        "every value of a characteristic (and by the all-households row) comes from other differences between "
        "the areas, such as fewer renters in flooded ones; characteristics are taken one at a time. "
        f"`flood_selection.csv` adds {AFTER} and, for checking balance, each type's share of all households "
        f"and of those still found, by area.", "",
        *table(t1),
        *(["### Before and after the flood", "",
           f"The same comparison over three years before the flood ({PRE[0]} households, not found in {PRE[1]}) "
           f"and three years after it started ({POST[0]} households, not found in {POST[1]}), each with its "
           "own households' characteristics and block groups; " + ", ".join(usable) + " only (all four: "
           "`flood_selection.csv`). Read the change within a characteristic: if renters' change is larger "
           "than owners', flooding made renters more likely than owners to leave the data, compared with "
           "before. A change shared by every value (and by the all-households row) comes from other shifts, "
           "such as the household mix changing between the two periods; equal changes mean whatever differs "
           "between flooded and comparison areas in who exits was already there before the flood.", "",
           *table(t1b)] if t1b is not None else []),
        f"## 2. Where the {BASE} households are", "",
        f"Shares of the group's {BASE} households: not found; moved (found at an address other than the {BASE} "
        f"one); in another county; in another state. 2018 is before the flood.", "",
        *table(t2),
        "## 3. Year-to-year moves: infoUSA vs MIGRATE", "",
        f"Share leaving their block group in the year: infoUSA, primary families in a flood block group the "
        f"year before; MIGRATE, people. Change: {AFTER} minus {before}, in points; vs not flooded: the change "
        "minus the not-flooded change. All years: `flood_moves.csv` and `output/figures/flood_moves.png`.", "",
        *table(t3s),
        "### The same gap by year", "",
        "Heavily flooded minus non-flooded block groups, share leaving the block group, in points, by year: "
        f"stable before the flood means the {AFTER} change is not a continuing trend. Figure: "
        "`output/figures/flood_gaps.png`; light minus not flooded and the not-found gap: `flood_gaps.csv`.", "",
        *table(t3b),
        "As a ratio (heavily flooded rate divided by the non-flooded rate). Unlike the difference, it does not "
        "shrink when every group's rate falls.", "",
        *table(t3c),
        "## 4. By income (infoUSA)", "",
        f"Change in the share leaving their block group, {AFTER} minus {before}, in points, by income quartile "
        "the year before (within-year rank among NC/SC primary families).", "",
        *table(t4),
        "## 5. Who moves in (infoUSA)", "",
        "In-movers: primary families in the block group that were not there the year before, as a share of "
        "its primary families; their mean income percentile (within-year rank among NC/SC primary families, "
        "0-100; 50 = middle). `flood_inmovers.csv` also has every year and all households' percentile.", "",
        *table(t5s),
        *([f"Years without panel or merged files: {', '.join(map(str, missing))}.", ""] if missing else []),
    ]))


if __name__ == "__main__":
    main()

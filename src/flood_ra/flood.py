"""Florence flood groups of the NC block groups, shared by the flood summaries and maps.

For each of step 02's block-group measures (share of the area flooded): not flooded (share 0),
light (below the median of the flooded block groups) or heavy (the median or more), the rule
of scripts/inspect/migrate_explore.py.
"""
from __future__ import annotations

import pandas as pd

from flood_ra import paths

BG = paths.FLOOD_CLEAN / "flood_bg.parquet"
GROUPS = ["not flooded", "light", "heavy"]


def groups() -> pd.DataFrame:
    """One row per block group and measure: bg, measure, group (block groups a measure leaves
    blank are left out for that measure)."""
    fl = pd.read_parquet(BG)
    rows = []
    for m in [c for c in fl.columns if c.startswith("bg_pct_flooded_")]:
        v = fl[["bg_geoid", m]].dropna()
        cut = v.loc[v[m] > 0, m].median()
        group = pd.Series("not flooded", index=v.index)
        group[v[m] > 0] = "light"
        group[v[m] >= cut] = "heavy"
        rows.append(pd.DataFrame({"bg": v["bg_geoid"].astype(str), "measure": m.replace("bg_pct_flooded_", ""),
                                  "group": group}))
    return pd.concat(rows, ignore_index=True)

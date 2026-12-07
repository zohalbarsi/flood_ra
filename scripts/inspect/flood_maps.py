"""Maps of NC block groups under the four Florence flood measures, and where they agree.

Each map shades the block groups of the 34 flood counties by flood group (src/flood_ra/flood.py,
the groups of flood_migration.py): not flooded, light (below the median of the flooded block
groups) or heavy (the median or more). The last map overlays the four: how many of them call
each block group heavily flooded. Outlines: the flood file's block groups and Census 2010
counties.

Run on the server after step 02:
    python scripts/inspect/flood_maps.py
Writes output/figures/flood_maps.png and output/logs/flood_maps.md (counts only).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from flood_ra import census, flood, paths, settings  # noqa: E402
from flood_ra.report import table  # noqa: E402

FIGURE = paths.REPO_ROOT / "output" / "figures" / "flood_maps.png"
REPORT = paths.LOG_DIR / "flood_maps.md"
ALBERS = "EPSG:5070"  # equal-area projection, as in migrate_maps.py
FILL = {"not flooded": "#e1e0d9", "light": "#86b6ef", "heavy": "#1c5cab"}
AGREE = ["#e1e0d9", "#86b6ef", "#5598e7", "#256abf", "#0d366b"]  # 0 to 4 maps call it heavy
BASE_FILL, LINE, INK2 = "#f7f6f2", "#c3c2b7", "#52514e"


def outlines():
    """Block groups of the flood file (12-digit `bg`) and NC counties, in ALBERS."""
    import geopandas as gpd
    import pyogrio
    f = paths.FLOOD_EXPOSURE / settings.FLOOD_FILES.get("bg_polygons", "florence_block_group_flood_exposure.geojson")
    key = next((c for c in ("GEOID", "GEOID10") if c in pyogrio.read_info(f)["fields"]), None)
    if key is None:
        sys.exit(f"{f.name} has no GEOID or GEOID10 field")
    bg = gpd.read_file(f, columns=[key])
    bg = bg.set_crs(4326) if bg.crs is None else bg
    bg["bg"] = (bg[key].astype("string").str.strip().str.replace(r"\.0+$", "", regex=True)
                .str.zfill(12).str[-12:])
    counties = census.boundaries("county", ["37"])
    return bg[["bg", "geometry"]].to_crs(ALBERS), counties.to_crs(ALBERS)


def main() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    if not flood.BG.exists():
        sys.exit(f"{flood.BG} not found: run step 02 first")
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fg = flood.groups()
    measures = sorted(fg["measure"].unique())
    wide = fg.pivot(index="bg", columns="measure", values="group")
    bg, counties = outlines()
    bg = bg.merge(wide, left_on="bg", right_index=True, how="inner")
    heavy = (wide == "heavy").sum(axis=1).rename("heavy_maps")
    flooded = wide.isin(["light", "heavy"]).sum(axis=1).rename("flooded_maps")
    bg = bg.merge(heavy, left_on="bg", right_index=True)
    flood_counties = counties[counties["geoid"].isin(set(wide.index.str[:5]))].dissolve()

    fig, axes = plt.subplots(3, 2, figsize=(14, 11.5), layout="constrained")
    panels = [*measures, "agreement"]
    for ax, name in zip(axes.flat, panels):
        counties.plot(ax=ax, color=BASE_FILL, edgecolor=LINE, linewidth=0.3)
        if name == "agreement":
            for k, color in enumerate(AGREE):
                layer = bg[bg["heavy_maps"] == k]
                if len(layer):
                    layer.plot(ax=ax, color=color, linewidth=0)
            ax.set_title(f"Overlay: how many of the {len(measures)} maps call the block group heavily flooded",
                         loc="left", fontsize=11)
        else:
            for g, color in FILL.items():
                layer = bg[bg[name] == g]
                if len(layer):
                    layer.plot(ax=ax, color=color, linewidth=0)
            blank = bg[bg[name].isna()]
            if len(blank):
                blank.plot(ax=ax, facecolor="white", edgecolor=LINE, hatch="////", linewidth=0.2)
            n_flooded = int(bg[name].isin(["light", "heavy"]).sum())
            ax.set_title(f"{name}: {n_flooded:,} of {int(bg[name].notna().sum()):,} block groups flooded",
                         loc="left", fontsize=11)
        flood_counties.boundary.plot(ax=ax, color="#0b0b0b", linewidth=0.7)
        ax.set_axis_off()
    legend_ax = axes.flat[len(panels)]
    legend_ax.set_axis_off()
    groups = [Patch(facecolor=c, label=g) for g, c in FILL.items()]
    groups.append(Patch(facecolor="white", edgecolor=LINE, hatch="////", label="no data for this map"))
    first = legend_ax.legend(handles=groups, title="Flood group (first four maps)", loc="upper left",
                             frameon=False, fontsize=10, title_fontsize=10, alignment="left")
    legend_ax.add_artist(first)
    agree = [Patch(facecolor=c, label=f"{k} map{'s' if k != 1 else ''}") for k, c in enumerate(AGREE)]
    legend_ax.legend(handles=agree, title="Heavily flooded in", loc="upper right", frameon=False, fontsize=10,
                     title_fontsize=10, alignment="left")
    legend_ax.text(0, 0.08, "Light: share flooded below the median of the flooded block groups;\n"
                            "heavy: the median or more. Black outline: the 34 flood counties.",
                   transform=legend_ax.transAxes, fontsize=9.5, color=INK2, va="bottom")
    fig.suptitle("Hurricane Florence flood maps, NC block groups", x=0.01, ha="left", fontsize=13)
    fig.savefig(FIGURE, dpi=150, facecolor="white")
    plt.close(fig)

    # counts for the log
    counts = (fg.groupby(["measure", "group"]).size().unstack(fill_value=0)
              .reindex(columns=flood.GROUPS, fill_value=0))
    counts["no data"] = len(wide) - counts.sum(axis=1)
    counts = counts.reset_index()
    agreement = pd.DataFrame({"maps": range(len(measures) + 1)})
    agreement["heavily flooded in that many maps"] = agreement["maps"].map(heavy.value_counts()).fillna(0)
    agreement["flooded (light or heavy) in that many maps"] = agreement["maps"].map(flooded.value_counts()).fillna(0)
    agreement = agreement.astype(int)
    same = pd.DataFrame("", index=measures, columns=measures)
    for a in measures:
        for b in measures:
            both = wide[[a, b]].dropna() if a != b else None
            if both is not None and len(both):
                same.loc[a, b] = f"{(both[a] == both[b]).mean():.0%}"
    same = same.reset_index().rename(columns={"index": ""})
    REPORT.write_text("\n".join([
        "# Florence flood maps, NC block groups (counts only)", "",
        "Flood groups per map (step 02's block-group share flooded): not flooded (share 0), light (below the "
        "median of the flooded block groups), heavy (the median or more). Figure: "
        "`output/figures/flood_maps.png`.", "",
        "## Block groups per group", "",
        *table(counts),
        "## How many maps agree", "",
        *table(agreement),
        "## Same group in two maps (share of block groups both maps cover)", "",
        *table(same),
    ]))
    print(f"wrote {FIGURE} and {REPORT}")


if __name__ == "__main__":
    main()

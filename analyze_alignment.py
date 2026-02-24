#!/usr/bin/env python3
"""
Aggregate LLM performance analysis: reads the per-idea comparison Excel
produced by compare_results.py and generates a multi-sheet alignment report.

Usage:
    python analyze_alignment.py --comparison comparison.xlsx --output alignment_report.xlsx
"""

import argparse
from collections import defaultdict
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

METRICS = ["novelty", "usefulness", "feasibility", "scalability", "sustainability"]


# ---------------------------------------------------------------------------
# Data loading and analysis
# ---------------------------------------------------------------------------

def load_comparison(excel_path: Path) -> pd.DataFrame:
    """Load the comparison workbook (row 2 = column headers)."""
    return pd.read_excel(excel_path, header=1)


def _discover_models(df: pd.DataFrame) -> list[str]:
    """Discover model keys from column names like '<model>_novelty_match'."""
    models = set()
    for col in df.columns:
        col_str = str(col)
        for metric in METRICS:
            suffix = f"_{metric}_match"
            if col_str.endswith(suffix):
                mkey = col_str[: -len(suffix)]
                if mkey not in ("Human",):
                    models.add(mkey)
    return sorted(models)


def _model_display(mkey: str) -> str:
    """Convert column key back to display name."""
    mapping = {"gpt4_mini": "GPT-4o-mini", "gpt5": "GPT-5", "gemini": "Gemini"}
    return mapping.get(mkey, mkey)


def compute_alignment_statistics(df: pd.DataFrame, models: list[str]) -> dict:
    """
    Compute per-model, per-metric perfect/partial/none counts and percentages.
    Returns nested dict: {model: {metric: {perfect_count, partial_count, ...}}}
    """
    stats = {}
    for mkey in models:
        stats[mkey] = {}
        for metric in METRICS:
            col = f"{mkey}_{metric}_match"
            if col not in df.columns:
                continue

            series = df[col]

            perfect = (series == "perfect").sum()
            partial = (series == "partial").sum()
            none = (series == "none").sum()
            valid_labels = {"perfect", "partial", "none"}
            missing = (~series.str.lower().isin(valid_labels)).sum()
            # missing = series.isna().sum() + (series == "").sum()

            total = perfect + partial + none + missing

            stats[mkey][metric] = {
                "perfect_count": perfect,
                "partial_count": partial,
                "none_count": none,
                "missing_count": missing,
                "total": total,
                "perfect_pct": (perfect / total * 100) if total else 0,
                "partial_pct": (partial / total * 100) if total else 0,
                "none_pct": (none / total * 100) if total else 0,
                "missing_pct" : (missing / total) * 100 if total else 0,
            }
    return stats


def analyze_alignment_patterns(df: pd.DataFrame, models: list[str], stats: dict) -> dict:
    """
    Answer aggregate questions:
    - CIDs with at-least-one model matching human score (perfect or partial)
    - CIDs with ALL models matching ALL metrics (perfect)
    - Model ranking by total perfect matches
    - Per-metric difficulty (easiest to hardest for AI)
    """
    total_cids = len(df)

    # Per-CID flags
    at_least_one = 0
    all_match = 0
    cid_details = []

    for idx, row in df.iterrows():
        cid = row.get("CID", idx)
        has_any = False
        all_perfect = True

        for mkey in models:
            for metric in METRICS:
                col = f"{mkey}_{metric}_match"
                val = str(row.get(col, "")).lower()
                if val in ("perfect", "partial"):
                    has_any = True
                if val != "perfect":
                    all_perfect = False

        if has_any:
            at_least_one += 1
        if all_perfect:
            all_match += 1

        cid_details.append({
            "cid": cid,
            "has_at_least_one_match": has_any,
            "all_models_all_metrics": all_perfect,
        })

    # Model ranking (by total perfect+partial across all metrics)
    model_ranking = []

    for mkey in models:
        total_perfect = sum(stats[mkey][m]["perfect_count"] for m in METRICS if m in stats[mkey])
        total_partial = sum(stats[mkey][m]["partial_count"] for m in METRICS if m in stats[mkey])
        total_none = sum(stats[mkey][m]["none_count"] for m in METRICS if m in stats[mkey])
        total_missing = sum(stats[mkey][m]["missing_count"] for m in METRICS if m in stats[mkey])
        total_valid = sum(stats[mkey][m]["total"] for m in METRICS if m in stats[mkey])

        score = total_perfect + 0.5 * total_partial - 0.5 * total_missing

        model_ranking.append({
            "model": _model_display(mkey),
            "model_key": mkey,
            "perfect": total_perfect,
            "partial": total_partial,
            "none": total_none,
            "missing": total_missing,
            "total": total_valid,
            "score": score,
            "perfect_pct": (total_perfect / total_valid * 100) if total_valid else 0,
            "partial_pct": (total_partial / total_valid * 100) if total_valid else 0,
            "none_pct": (total_none / total_valid * 100) if total_valid else 0,
            "missing_pct": (total_missing / total_valid * 100) if total_valid else 0,
        })
    model_ranking.sort(key=lambda x: x["score"], reverse=True)

    # Metric difficulty (easiest = highest avg perfect % across models)
    metric_difficulty = []
    for metric in METRICS:
        pcts = [stats[mk][metric]["perfect_pct"] for mk in models if metric in stats[mk]]
        avg_pct = sum(pcts) / len(pcts) if pcts else 0
        metric_difficulty.append({"metric": metric.title(), "avg_perfect_pct": avg_pct})
    metric_difficulty.sort(key=lambda x: x["avg_perfect_pct"], reverse=True)

    return {
        "total_cids": total_cids,
        "at_least_one_match": at_least_one,
        "all_match": all_match,
        "model_ranking": model_ranking,
        "metric_difficulty": metric_difficulty,
        "cid_details": cid_details,
    }


# ---------------------------------------------------------------------------
# Excel report writer
# ---------------------------------------------------------------------------

def write_alignment_report(stats: dict, patterns: dict, models: list[str], output_path: Path):
    """Write multi-sheet alignment report workbook."""
    wb = Workbook()
    wb.remove(wb.active)

    _write_summary_sheet(wb, patterns)
    _write_by_metric_sheet(wb, stats, models)
    _write_model_comparison_sheet(wb, stats, models)
    _write_cid_detail_sheet(wb, patterns, models)

    wb.save(output_path)
    print(f"Alignment report saved: {output_path}")


# -- Sheet helpers ----------------------------------------------------------

_hdr_fill = PatternFill("solid", fgColor="1F4E79")
_hdr_font = Font(color="FFFFFF", bold=True, size=11)
_green = PatternFill("solid", fgColor="00C851")
_gold = PatternFill("solid", fgColor="FFD700")
_red = PatternFill("solid", fgColor="FF4444")
_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
_thin = Side(style="thin", color="D0D0D0")
_border = Border(top=_thin, bottom=_thin, left=_thin, right=_thin)


def _hdr_cell(ws, row, col, value):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill = _hdr_fill
    cell.font = _hdr_font
    cell.alignment = _center
    cell.border = _border
    return cell


def _write_summary_sheet(wb, patterns):
    ws = wb.create_sheet("Summary")

    ws["A1"] = "AI-Human Alignment Summary"
    ws["A1"].font = Font(bold=True, size=16)
    ws.merge_cells("A1:D1")

    ws["A3"] = "Total CIDs analyzed"
    ws["B3"] = patterns["total_cids"]
    ws["A4"] = "CIDs with at-least-one match"
    ws["B4"] = patterns["at_least_one_match"]
    ws["B4"].fill = _green
    ws["A5"] = "CIDs with all models matching all metrics"
    ws["B5"] = patterns["all_match"]
    ws["B5"].fill = _green

    for r in range(3, 6):
        ws.cell(row=r, column=1).font = Font(bold=True)

    # Model ranking table
    ws["A7"] = "Model Rankings"
    ws["A7"].font = Font(bold=True, size=14)

    headers = ["Rank", "Model", "Perfect", "Perfect %", "Partial", "Partial %", "None", "None %", "Missing", "Missing %", "score"]
    for c, h in enumerate(headers, 1):
        _hdr_cell(ws, 8, c, h)

    for i, mr in enumerate(patterns["model_ranking"], 9):
        ws.cell(row=i, column=1, value=i - 8)
        ws.cell(row=i, column=2, value=mr["model"])
        ws.cell(row=i, column=3, value=mr["perfect"])
        ws.cell(row=i, column=4, value=f"{mr['perfect_pct']:.1f}%")
        ws.cell(row=i, column=5, value=mr["partial"])
        ws.cell(row=i, column=6, value=f"{mr['partial_pct']:.1f}%")
        ws.cell(row=i, column=7, value=mr["none"])
        ws.cell(row=i, column=8, value=f"{mr['none_pct']:.1f}%")
        ws.cell(row=i, column=9, value=mr["missing"])
        ws.cell(row=i, column=10, value=f"{mr['missing_pct']:.1f}%")
        ws.cell(row=i, column=11, value=f"{mr['score']:.1f}")

    # Metric difficulty
    start_row = 9 + len(patterns["model_ranking"]) + 1
    ws.cell(row=start_row, column=1, value="Metric Difficulty (easiest to hardest)")
    ws.cell(row=start_row, column=1).font = Font(bold=True, size=14)

    _hdr_cell(ws, start_row + 1, 1, "Metric")
    _hdr_cell(ws, start_row + 1, 2, "Avg Perfect %")

    for i, md in enumerate(patterns["metric_difficulty"], start_row + 2):
        ws.cell(row=i, column=1, value=md["metric"])
        ws.cell(row=i, column=2, value=f"{md['avg_perfect_pct']:.1f}%")

    for c in range(1, 12):
        ws.column_dimensions[get_column_letter(c)].width = 16


def _write_by_metric_sheet(wb, stats, models):
    ws = wb.create_sheet("By Metric")

    ws["A1"] = "Alignment Analysis by Metric"
    ws["A1"].font = Font(bold=True, size=16)
    ws.merge_cells("A1:E1")

    row = 3
    for metric in METRICS:
        ws.cell(row=row, column=1, value=f"{metric.title()} Alignment")
        ws.cell(row=row, column=1).font = Font(bold=True, size=13)
        row += 1

        headers = ["Model", "Perfect", "Perfect %", "Partial", "Partial %", "None", "None %", "Missing", "Missing %"]
        for c, h in enumerate(headers, 1):
            _hdr_cell(ws, row, c, h)
        row += 1

        for mkey in models:
            if metric not in stats.get(mkey, {}):
                continue
            s = stats[mkey][metric]
            ws.cell(row=row, column=1, value=_model_display(mkey))
            ws.cell(row=row, column=2, value=s["perfect_count"])
            ws.cell(row=row, column=3, value=f"{s['perfect_pct']:.1f}%")
            ws.cell(row=row, column=4, value=s["partial_count"])
            ws.cell(row=row, column=5, value=f"{s['partial_pct']:.1f}%")
            ws.cell(row=row, column=6, value=s["none_count"])
            ws.cell(row=row, column=7, value=f"{s['none_pct']:.1f}%")
            ws.cell(row=row, column=8, value=s["missing_count"])
            ws.cell(row=row, column=9, value=f"{s['missing_pct']:.1f}%")
            row += 1

        row += 1  # blank line between metrics

    for c in range(1, 10):
        ws.column_dimensions[get_column_letter(c)].width = 14


def _write_model_comparison_sheet(wb, stats, models):
    ws = wb.create_sheet("Model Comparison")

    ws["A1"] = "Model Performance Comparison (Perfect Match %)"
    ws["A1"].font = Font(bold=True, size=16)

    _hdr_cell(ws, 3, 1, "Metric")
    for c, mkey in enumerate(models, 2):
        _hdr_cell(ws, 3, c, _model_display(mkey))

    for r, metric in enumerate(METRICS, 4):
        ws.cell(row=r, column=1, value=metric.title()).font = Font(bold=True)

        for c, mkey in enumerate(models, 2):
            s = stats.get(mkey, {}).get(metric, {})
            pct = s.get("perfect_pct", 0)
            cell = ws.cell(row=r, column=c, value=f"{pct:.1f}%")
            cell.alignment = _center

            if pct >= 70:
                cell.fill = _green
                cell.font = Font(color="FFFFFF", bold=True)
            elif pct >= 40:
                cell.fill = _gold
            else:
                cell.fill = _red
                cell.font = Font(color="FFFFFF")

    for c in range(1, len(models) + 2):
        ws.column_dimensions[get_column_letter(c)].width = 18


def _write_cid_detail_sheet(wb, patterns, models):
    ws = wb.create_sheet("CID-Level Detail")

    headers = ["CID", "Has_At_Least_One_Match", "All_Models_All_Metrics"]
    for c, h in enumerate(headers, 1):
        _hdr_cell(ws, 1, c, h)

    for r, cd in enumerate(patterns["cid_details"], 2):
        ws.cell(row=r, column=1, value=cd["cid"])

        cell = ws.cell(row=r, column=2, value="Yes" if cd["has_at_least_one_match"] else "No")
        cell.fill = _green if cd["has_at_least_one_match"] else _red
        cell.font = Font(color="FFFFFF" if not cd["has_at_least_one_match"] else "000000")
        cell.alignment = _center

        cell = ws.cell(row=r, column=3, value="Yes" if cd["all_models_all_metrics"] else "No")
        cell.fill = _green if cd["all_models_all_metrics"] else _red
        cell.font = Font(color="FFFFFF" if not cd["all_models_all_metrics"] else "000000")
        cell.alignment = _center

    for c in range(1, 4):
        ws.column_dimensions[get_column_letter(c)].width = 22


# ---------------------------------------------------------------------------
# Console summary
# ---------------------------------------------------------------------------

def print_console_summary(patterns: dict):
    print("\n" + "=" * 70)
    print("AI-HUMAN ALIGNMENT SUMMARY")
    print("=" * 70)

    print(f"\nTotal CIDs analyzed:                {patterns['total_cids']}")
    print(f"CIDs with at-least-one match:       {patterns['at_least_one_match']}")
    print(f"CIDs with all models, all metrics:  {patterns['all_match']}")

    print("\nModel Rankings:")
    for i, mr in enumerate(patterns["model_ranking"], 1):
        print(f"  {i}. {mr['model']:<15} "
              f"Perfect: {mr['perfect']:3d} ({mr['perfect_pct']:.1f}% perfect) Partial: {mr['partial']:3d} ({mr['partial_pct']:.1f}% partial)  Missing: {mr['missing']:3d} ({mr['missing_pct']:.1f}% missing) "
              f"None: {mr['none']:3d}  ({mr['none_pct']:.1f}% none)")

    print("\nMetric Difficulty (easiest -> hardest):")
    for md in patterns["metric_difficulty"]:
        print(f"  {md['metric']:<15} {md['avg_perfect_pct']:.1f}% avg perfect")

    print("=" * 70)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Aggregate LLM alignment analysis")
    parser.add_argument("--comparison", required=True, help="Comparison Excel from compare_results.py")
    parser.add_argument("--output", default="alignment_report.xlsx", help="Output report path")
    args = parser.parse_args()

    comparison_path = Path(args.comparison)
    output_path = Path(args.output)

    print(f"Loading comparison data from {comparison_path} ...")
    df = load_comparison(comparison_path)
    print(f"  {len(df)} rows loaded")

    models = _discover_models(df)
    print(f"  Models found: {[_model_display(m) for m in models]}")

    stats = compute_alignment_statistics(df, models)
    patterns = analyze_alignment_patterns(df, models, stats)

    print_console_summary(patterns)
    write_alignment_report(stats, patterns, models, output_path)


if __name__ == "__main__":
    main()

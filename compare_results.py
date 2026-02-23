#!/usr/bin/env python3
"""
Per-idea comparison: merge batch-run AI results with human scores and produce
a color-coded Excel workbook showing match quality per CID x metric x model.

Usage:
    python compare_results.py --results results_20260211/ --output comparison.xlsx
"""

import argparse
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from src.utils import score_to_range_group, range_to_group

METRICS = ["novelty", "usefulness", "feasibility", "scalability", "sustainability"]


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_batch_results(results_dir: Path) -> dict:
    """Load JSON results into {cid: {model: result_dict}}."""
    results_by_cid = {}

    for json_file in sorted(results_dir.glob("*.json")):
        if json_file.name == "summary.csv":
            continue
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"  skip {json_file.name}: {e}")
            continue

        cid = str(data.get("metadata", {}).get("cid", ""))
        model = data.get("metadata", {}).get("model", "")
        if not cid or not model:
            continue

        results_by_cid.setdefault(cid, {})
        results_by_cid[cid][model] = data

    return results_by_cid


def load_human_scores(csv_path: Path) -> dict:
    """Load human evaluation scores from CSV into {cid: {metric: range_str}}."""
    df = pd.read_csv(csv_path)
    human = {}
    for _, row in df.iterrows():
        cid = str(int(row["CID"]))
        human[cid] = {
            "novelty": str(row["Human_Novelty"]),
            "usefulness": str(row["Human_Usefulness"]),
            "feasibility": str(row["Human_Feasibility"]),
            "scalability": str(row["Human_Scalability"]),
            "sustainability": str(row["Human_Sustainability"]),
        }
    return human


# ---------------------------------------------------------------------------
# Build comparison dataframe
# ---------------------------------------------------------------------------

def build_comparison_dataframe(results_by_cid: dict, human_scores: dict) -> list[dict]:
    """Build per-CID rows with all models' scores, ranges, groups, matches, and feedback."""
    # Discover models from the data
    all_models = set()
    for cid_data in results_by_cid.values():
        all_models.update(cid_data.keys())
    models = sorted(all_models)

    rows = []
    for cid, cid_data in sorted(results_by_cid.items()):
        # Get problem/solution from first available result
        first = next(iter(cid_data.values()))
        inp = first.get("input", {})

        row = {
            "cid": cid,
            "problem": inp.get("problem", ""),
            "solution": inp.get("solution", ""),
            "_models": models,
        }

        human = human_scores.get(cid, {})

        for metric in METRICS:
            # Human baseline
            h_range = human.get(metric, "")
            h_group = range_to_group(h_range)
            row[f"human_{metric}_range"] = h_range
            row[f"human_{metric}_group"] = h_group

            for model in models:
                mkey = _model_key(model)
                result = cid_data.get(model, {})
                scores = result.get("scores", {})
                metric_data = scores.get(metric, {})

                score_val = metric_data.get("score") if isinstance(metric_data, dict) else None
                reason = metric_data.get("reason", "") if isinstance(metric_data, dict) else ""
                ai_range, ai_group = score_to_range_group(score_val)

                row[f"{mkey}_{metric}_score"] = score_val
                row[f"{mkey}_{metric}_reason"] = reason
                row[f"{mkey}_{metric}_range"] = ai_range
                row[f"{mkey}_{metric}_group"] = ai_group

                # Compute match type
                if h_range and ai_range:
                    human_bucket = _range_to_bucket(h_range)
                    ai_bucket = _range_to_bucket(ai_range)

                    if human_bucket is None or ai_bucket is None:
                        match_type = "missing"
                    else:
                        distance = abs(human_bucket - ai_bucket)
                        #row[f"{mkey}_{metric}_distance"] = distance
                        if distance == 0:
                            match_type = "perfect"
                        elif distance == 1:
                            match_type = "partial"
                        else:
                            match_type = "none"
                else:
                    match_type = "missing"
                row[f"{mkey}_{metric}_match"] = match_type

        # Feedback
        for model in models:
            mkey = _model_key(model)
            result = cid_data.get(model, {})
            row[f"{mkey}_feedback"] = result.get("feedback", "") or ""

        # Overall match: any metric has any model with perfect or partial
        has_any = any(
            row.get(f"{_model_key(m)}_{met}_match") in ("perfect", "partial")
            for m in models for met in METRICS
        )
        row["overall_match"] = "Yes" if has_any else "No"

        rows.append(row)

    return rows


def _model_key(model: str) -> str:
    """Normalize model name into a short key for column naming."""
    m = model.lower()
    if "gpt-4o-mini" in m:
        return "gpt4_mini"
    elif "gpt-5" in m:
        return "gpt5"
    elif "gemini" in m:
        return "gemini"
    return m.replace("-", "_").replace(".", "_")


def _model_display(model: str) -> str:
    """Human-readable model name for headers."""
    m = model.lower()
    if "gpt-4o-mini" in m:
        return "GPT-4o-mini"
    elif "gpt-5" in m:
        return "GPT-5"
    elif "gemini" in m:
        return "Gemini"
    return model

def _range_to_bucket(range_str: str) -> int | None:
    """
    Convert range string (e.g., '5-6') to ordinal bucket index:
    0: 1-2
    1: 3-4
    2: 5-6
    3: 7-8
    4: 9-10
    """
    if not range_str:
        return None
    try:
        start_val = int(str(range_str).split("-")[0])
        return (start_val - 1) // 2
    except (ValueError, IndexError):
        return None
# ---------------------------------------------------------------------------
# Excel output
# ---------------------------------------------------------------------------

def write_comparison_excel(rows: list[dict], output_path: Path):
    """Write a single-sheet color-coded comparison workbook."""
    if not rows:
        print("No data to write.")
        return

    models = rows[0].get("_models", [])
    model_keys = [_model_key(m) for m in models]
    model_displays = [_model_display(m) for m in models]

    wb = Workbook()
    ws = wb.active
    ws.title = "Comparison"

    # --- Build header rows ---
    top_row = ["", "", ""]  # CID, Problem, Solution have no group header
    sub_row = ["CID", "Problem", "Solution"]

    for metric in METRICS:
        mt = metric.title()
        # Per model: score, range, group
        for mk, md in zip(model_keys, model_displays):
            top_row.extend([mt, mt, mt])
            sub_row.extend([f"{md}_score", f"{md}_range", f"{md}_group"])
        # Human
        top_row.extend([mt, mt])
        sub_row.extend(["Human_range", "Human_group"])
        # Per-metric match flags
        for mk, md in zip(model_keys, model_displays):
            top_row.append(mt)
            sub_row.append(f"{mk}_{metric}_match")

    # Feedback columns
    for md in model_displays:
        top_row.append("Feedback")
        sub_row.append(f"{md}_feedback")

    # Overall
    top_row.append("Overall")
    sub_row.append("is_matched")

    num_cols = len(sub_row)

    # Write headers
    for c, (top, sub) in enumerate(zip(top_row, sub_row), 1):
        ws.cell(row=1, column=c, value=top)
        ws.cell(row=2, column=c, value=sub)

    # Write data
    for r_idx, row in enumerate(rows, 3):
        ws.cell(row=r_idx, column=1, value=row["cid"])
        ws.cell(row=r_idx, column=2, value=row["problem"])
        ws.cell(row=r_idx, column=3, value=row["solution"])

        c = 4
        for metric in METRICS:
            for mk in model_keys:
                ws.cell(row=r_idx, column=c, value=row.get(f"{mk}_{metric}_score"))
                ws.cell(row=r_idx, column=c + 1, value=row.get(f"{mk}_{metric}_range", ""))
                ws.cell(row=r_idx, column=c + 2, value=row.get(f"{mk}_{metric}_group", ""))
                c += 3
            ws.cell(row=r_idx, column=c, value=row.get(f"human_{metric}_range", ""))
            ws.cell(row=r_idx, column=c + 1, value=row.get(f"human_{metric}_group", ""))
            c += 2
            for mk in model_keys:
                ws.cell(row=r_idx, column=c, value=row.get(f"{mk}_{metric}_match", ""))
                c += 1

        for mk in model_keys:
            ws.cell(row=r_idx, column=c, value=row.get(f"{mk}_feedback", ""))
            c += 1

        ws.cell(row=r_idx, column=c, value=row.get("overall_match", ""))

    num_rows = len(rows) + 2  # header rows offset

    # --- Styling ---
    _apply_styling(ws, num_cols, num_rows, sub_row)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"Comparison Excel saved: {output_path}")


def _apply_styling(ws, num_cols: int, num_rows: int, sub_row: list[str]):
    """Apply professional styling with color-coded match indicators."""

    # Color definitions
    header_fill = PatternFill("solid", fgColor="1F4E79")
    sub_header_fill = PatternFill("solid", fgColor="5B9BD5")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    sub_font = Font(color="FFFFFF", bold=True, size=10)

    perfect_fill = PatternFill("solid", fgColor="00C851")
    partial_fill = PatternFill("solid", fgColor="FFD700")
    none_fill = PatternFill("solid", fgColor="FF4444")
    human_fill = PatternFill("solid", fgColor="A8E6CF")

    match_yes_fill = PatternFill("solid", fgColor="32CD32")
    match_no_fill = PatternFill("solid", fgColor="FF69B4")

    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left = Alignment(horizontal="left", vertical="top", wrap_text=True)
    thin = Side(style="thin", color="D0D0D0")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)

    # Header rows
    for c in range(1, num_cols + 1):
        cell1 = ws.cell(row=1, column=c)
        cell1.fill = header_fill
        cell1.font = header_font
        cell1.alignment = center
        cell1.border = border

        cell2 = ws.cell(row=2, column=c)
        cell2.fill = sub_header_fill
        cell2.font = sub_font
        cell2.alignment = center
        cell2.border = border

    # Data rows
    for r in range(3, num_rows + 1):
        for c in range(1, num_cols + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = border

            col_name = sub_row[c - 1] if c <= len(sub_row) else ""

            if col_name in ("Problem", "Solution") or col_name.endswith("_feedback"):
                cell.alignment = left
            else:
                cell.alignment = center

            # Color range/group columns by match quality
            if col_name.endswith("_range") or col_name.endswith("_group"):
                if col_name.startswith("Human"):
                    cell.fill = human_fill
                    cell.font = Font(bold=True)

            # Color match columns
            if col_name.endswith("_match"):
                val = str(cell.value or "").lower()
                if val == "perfect":
                    cell.fill = perfect_fill
                    cell.font = Font(bold=True, color="FFFFFF")
                elif val == "partial":
                    cell.fill = partial_fill
                elif val == "none":
                    cell.fill = none_fill
                    cell.font = Font(color="FFFFFF")

            # Overall match column
            if col_name == "is_matched":
                val = str(cell.value or "")
                if val == "Yes":
                    cell.fill = match_yes_fill
                    cell.font = Font(bold=True, color="FFFFFF")
                elif val == "No":
                    cell.fill = match_no_fill
                    cell.font = Font(bold=True, color="FFFFFF")

    # Column widths
    for c in range(1, num_cols + 1):
        col_name = sub_row[c - 1] if c <= len(sub_row) else ""
        if col_name in ("Problem", "Solution"):
            w = 50
        elif col_name.endswith("_feedback"):
            w = 55
        elif col_name.endswith("_reason"):
            w = 40
        elif col_name == "CID":
            w = 10
        elif col_name.endswith("_score"):
            w = 12
        else:
            w = 14
        ws.column_dimensions[get_column_letter(c)].width = w

    # Freeze panes and auto-filter
    ws.freeze_panes = "D3"
    ws.auto_filter.ref = f"A2:{get_column_letter(num_cols)}{num_rows}"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compare AI results with human scores")
    parser.add_argument("--results", required=True, help="Results directory from batch_runner.py")
    parser.add_argument("--human", default="data/human_scores.csv", help="Human scores CSV")
    parser.add_argument("--output", default="comparison.xlsx", help="Output Excel path")
    args = parser.parse_args()

    results_dir = Path(args.results)
    human_path = Path(args.human)

    print(f"Loading AI results from {results_dir} ...")
    results_by_cid = load_batch_results(results_dir)
    print(f"  {len(results_by_cid)} CIDs loaded")

    print(f"Loading human scores from {human_path} ...")
    human_scores = load_human_scores(human_path)
    print(f"  {len(human_scores)} CIDs loaded")

    rows = build_comparison_dataframe(results_by_cid, human_scores)
    write_comparison_excel(rows, Path(args.output))


if __name__ == "__main__":
    main()

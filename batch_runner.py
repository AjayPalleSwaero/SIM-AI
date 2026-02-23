#!/usr/bin/env python3
"""
CLI batch processor: score (and optionally generate feedback for) student ideas
across one or more LLM models.

Usage examples:
    python batch_runner.py
    python batch_runner.py --mode score --models gpt-4o-mini
    python batch_runner.py --ideas data/my_ideas.csv --output run1
"""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.evaluator import evaluate_idea
from src.utils import clean_text

DEFAULT_MODELS = ["gpt-4o-mini", "gpt-5", "gemini-2.5-flash"]


def main():
    parser = argparse.ArgumentParser(description="Batch-evaluate student innovation ideas")
    parser.add_argument("--ideas", type=str, default="data/ideas.csv",
                        help="Path to ideas CSV (columns: CID, Problem, Solution)")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS,
                        help="LLM models to use")
    parser.add_argument("--mode", choices=["score", "score_and_feedback"],
                        default="score_and_feedback",
                        help="Evaluation mode")
    parser.add_argument("--output", type=str, default=None,
                        help="Output directory name (default: results_<timestamp>)")
    args = parser.parse_args()

    # Load and clean ideas
    # df = pd.read_csv(args.ideas)
    try:
        df = pd.read_csv(args.ideas, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(args.ideas, encoding="cp1252")
    df["Problem"] = df["Problem"].apply(clean_text)
    df["Solution"] = df["Solution"].apply(clean_text)

    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(args.output or f"results_{timestamp}")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Batch evaluation: {len(df)} ideas x {len(args.models)} models ({args.mode})")
    print(f"Output: {output_dir}/")
    print("=" * 60)

    stats = {"success": 0, "error": 0, "start": datetime.now().isoformat()}
    csv_rows = []

    for idx, row in df.iterrows():
        cid = str(int(row["CID"]))
        problem = str(row["Problem"])
        solution = str(row["Solution"])

        print(f"\n[{idx + 1}/{len(df)}] CID {cid}")

        for model in args.models:
            print(f"  {model} ... ", end="", flush=True)

            result = evaluate_idea(
                idea={"cid": cid, "problem": problem, "solution": solution},
                model=model,
                mode=args.mode,
            )

            # Save individual JSON
            json_path = output_dir / f"{cid}_{model}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            if result.get("error"):
                print(f"ERROR: {result['error'][:60]}")
                stats["error"] += 1
            else:
                meta = result["metadata"]
                print(f"OK ({meta['total_tokens']:,} tokens, {meta['total_time_seconds']:.1f}s)")
                stats["success"] += 1

                # Collect CSV summary row
                scores = result.get("scores", {})
                csv_rows.append({
                    "CID": cid,
                    "Model": model,
                    "Novelty": scores.get("novelty", {}).get("score"),
                    "Usefulness": scores.get("usefulness", {}).get("score"),
                    "Feasibility": scores.get("feasibility", {}).get("score"),
                    "Scalability": scores.get("scalability", {}).get("score"),
                    "Sustainability": scores.get("sustainability", {}).get("score"),
                    "Total_Tokens": meta["total_tokens"],
                    "Time_Seconds": round(meta["total_time_seconds"], 2),
                    "Has_Feedback": result.get("feedback") is not None,
                })

            # Rate limiting
            time.sleep(0.5)

    # Save summary CSV
    if csv_rows:
        summary_df = pd.DataFrame(csv_rows)
        summary_path = output_dir / "summary.csv"
        summary_df.to_csv(summary_path, index=False)
        print(f"\nSummary CSV: {summary_path}")

    # Print final statistics
    total = stats["success"] + stats["error"]
    print(f"\nDone: {stats['success']}/{total} succeeded, {stats['error']} errors")
    print(f"Results: {output_dir}/")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate summary statistics for the JE samples Excel file."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd


DATE_COLUMN_HINTS = ("date", "dt", "posting")


def detect_date_columns(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """Detect date-like columns and return min/max ranges."""
    results: Dict[str, Dict[str, Any]] = {}

    for col in df.columns:
        series = df[col]
        if series.empty:
            continue

        looks_like_date = False
        if isinstance(col, str):
            col_lower = col.lower()
            looks_like_date = any(hint in col_lower for hint in DATE_COLUMN_HINTS)

        if not looks_like_date and series.dtype.kind not in {"O", "M"}:
            continue

        parsed = pd.to_datetime(series, errors="coerce")
        non_null = parsed.notna().sum()
        if non_null == 0:
            continue

        ratio = non_null / len(series)
        if looks_like_date or ratio >= 0.7:
            results[str(col)] = {
                "non_null": int(non_null),
                "min": parsed.min().isoformat() if non_null else None,
                "max": parsed.max().isoformat() if non_null else None,
            }

    return results


def summarize_sheet(df: pd.DataFrame) -> Dict[str, Any]:
    """Create a summary for a single sheet."""
    numeric_summary: Dict[str, Any] = {}
    if not df.select_dtypes(include="number").empty:
        desc = df.describe(include=["number"]).transpose()
        numeric_summary = desc.round(2).to_dict(orient="index")

    categorical_summary: Dict[str, Any] = {}
    object_cols = df.select_dtypes(include=["object", "category"]).columns
    for col in object_cols:
        counts = (
            df[col]
            .fillna("<missing>")
            .astype(str)
            .value_counts()
            .head(5)
        )
        categorical_summary[str(col)] = {
            "unique": int(df[col].nunique(dropna=True)),
            "top_values": counts.to_dict(),
        }

    date_ranges = detect_date_columns(df)

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": [str(col) for col in df.columns],
        "date_ranges": date_ranges,
        "numeric_summary": numeric_summary,
        "categorical_summary": categorical_summary,
    }


def build_markdown(summary: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append("# JE Samples Summary")
    lines.append("")
    lines.append(f"Generated: {datetime.utcnow().isoformat()}Z")
    lines.append("")

    overall = summary["overall"]
    lines.append("## Overall")
    lines.append("")
    lines.append(f"- Total sheets: {overall['sheet_count']}")
    lines.append(f"- Total rows: {overall['total_rows']}")
    lines.append(f"- Total columns (sum): {overall['total_columns']}")
    lines.append("")

    for sheet_name, sheet_summary in summary["sheets"].items():
        lines.append(f"## Sheet: {sheet_name}")
        lines.append("")
        lines.append(f"- Rows: {sheet_summary['rows']}")
        lines.append(f"- Columns: {sheet_summary['columns']}")
        lines.append("- Columns list:")
        for col in sheet_summary["column_names"]:
            lines.append(f"  - {col}")
        lines.append("")

        date_ranges = sheet_summary["date_ranges"]
        if date_ranges:
            lines.append("### Date ranges")
            for col, info in date_ranges.items():
                lines.append(
                    f"- {col}: {info['min']} to {info['max']} (non-null {info['non_null']})"
                )
            lines.append("")

        numeric_summary = sheet_summary["numeric_summary"]
        if numeric_summary:
            lines.append("### Numeric summary (rounded)")
            for col, stats in numeric_summary.items():
                stat_line = ", ".join(f"{k}={v}" for k, v in stats.items())
                lines.append(f"- {col}: {stat_line}")
            lines.append("")

        categorical_summary = sheet_summary["categorical_summary"]
        if categorical_summary:
            lines.append("### Categorical summary (top 5 values)")
            for col, info in categorical_summary.items():
                lines.append(f"- {col}: {info['unique']} unique")
                for value, count in info["top_values"].items():
                    lines.append(f"  - {value}: {count}")
            lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize the JE Samples Excel file for reproducible workflows."
    )
    parser.add_argument(
        "--input",
        default="je_samples Github.xlsx",
        help="Path to the JE samples Excel file.",
    )
    parser.add_argument(
        "--output",
        default="outputs",
        help="Directory to store generated summaries.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    excel = pd.ExcelFile(input_path)
    summary: Dict[str, Any] = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "file": str(input_path),
        "overall": {
            "sheet_count": len(excel.sheet_names),
            "total_rows": 0,
            "total_columns": 0,
        },
        "sheets": {},
    }

    for sheet_name in excel.sheet_names:
        df = pd.read_excel(excel, sheet_name=sheet_name)
        sheet_summary = summarize_sheet(df)
        summary["sheets"][sheet_name] = sheet_summary
        summary["overall"]["total_rows"] += sheet_summary["rows"]
        summary["overall"]["total_columns"] += sheet_summary["columns"]

    json_path = output_dir / "summary.json"
    md_path = output_dir / "summary.md"

    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md_path.write_text(build_markdown(summary), encoding="utf-8")


if __name__ == "__main__":
    main()

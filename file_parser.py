import pandas as pd
import io
import os
from typing import Dict, Any


def parse_file(content: bytes, filename: str) -> Dict[str, Any]:
    """Parse CSV or XLSX file and return structured summary data."""
    ext = os.path.splitext(filename)[1].lower()

    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(content))
        elif ext in [".xlsx", ".xls"]:
            df = pd.read_excel(io.BytesIO(content))
        else:
            raise ValueError(f"Unsupported file format: {ext}")
    except Exception as e:
        raise ValueError(f"Failed to parse file: {str(e)}")

    if df.empty:
        raise ValueError("The uploaded file contains no data")

    if len(df) > 10000:
        raise ValueError("File too large: maximum 10,000 rows allowed")

    # Build structured summary
    summary: Dict[str, Any] = {
        "filename": filename,
        "row_count": len(df),
        "columns": list(df.columns),
        "raw_preview": df.head(20).to_string(),
    }

    # Numeric analysis
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        summary["numeric_stats"] = df[numeric_cols].describe().to_string()

    # Categorical analysis
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    cat_summary = {}
    for col in cat_cols[:5]:  # limit to 5 categorical columns
        vc = df[col].value_counts().head(10)
        cat_summary[col] = vc.to_dict()
    summary["categorical_counts"] = cat_summary

    # Try revenue/sales specific analysis
    revenue_cols = [c for c in df.columns if any(k in c.lower() for k in ["revenue", "sales", "amount", "total", "price"])]
    if revenue_cols:
        rev_col = revenue_cols[0]
        summary["total_revenue"] = float(df[rev_col].sum())
        summary["avg_revenue"] = float(df[rev_col].mean())
        summary["revenue_column"] = rev_col

    # Region breakdown if exists
    region_cols = [c for c in df.columns if "region" in c.lower()]
    if region_cols and revenue_cols:
        region_rev = df.groupby(region_cols[0])[revenue_cols[0]].sum().to_dict()
        summary["revenue_by_region"] = region_rev

    # Product/category breakdown
    prod_cols = [c for c in df.columns if any(k in c.lower() for k in ["product", "category", "item"])]
    if prod_cols and revenue_cols:
        prod_rev = df.groupby(prod_cols[0])[revenue_cols[0]].sum().to_dict()
        summary["revenue_by_product"] = prod_rev

    # Date analysis
    date_cols = [c for c in df.columns if "date" in c.lower()]
    if date_cols:
        try:
            df[date_cols[0]] = pd.to_datetime(df[date_cols[0]])
            summary["date_range"] = {
                "start": str(df[date_cols[0]].min().date()),
                "end": str(df[date_cols[0]].max().date()),
            }
        except Exception:
            pass

    # Status breakdown
    status_cols = [c for c in df.columns if "status" in c.lower()]
    if status_cols:
        summary["status_breakdown"] = df[status_cols[0]].value_counts().to_dict()

    return summary

import json
import httpx
from typing import Dict, Any
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


def build_prompt(data: Dict[str, Any]) -> str:
    sections = []
    sections.append(f"File: {data.get('filename', 'unknown')}")
    sections.append(f"Total Records: {data.get('row_count', 0)}")
    sections.append(f"Columns: {', '.join(data.get('columns', []))}")

    if "date_range" in data:
        dr = data["date_range"]
        sections.append(f"Date Range: {dr['start']} to {dr['end']}")

    if "total_revenue" in data:
        sections.append(f"Total Revenue: ${data['total_revenue']:,.2f}")
        sections.append(f"Average Revenue per Record: ${data['avg_revenue']:,.2f}")

    if "revenue_by_region" in data:
        reg = data["revenue_by_region"]
        reg_str = ", ".join([f"{k}: ${v:,.0f}" for k, v in sorted(reg.items(), key=lambda x: -x[1])])
        sections.append(f"Revenue by Region: {reg_str}")

    if "revenue_by_product" in data:
        prod = data["revenue_by_product"]
        prod_str = ", ".join([f"{k}: ${v:,.0f}" for k, v in sorted(prod.items(), key=lambda x: -x[1])])
        sections.append(f"Revenue by Product: {prod_str}")

    if "status_breakdown" in data:
        sb = data["status_breakdown"]
        sb_str = ", ".join([f"{k}: {v}" for k, v in sb.items()])
        sections.append(f"Order Status: {sb_str}")

    if "numeric_stats" in data:
        sections.append(f"\nNumeric Statistics:\n{data['numeric_stats']}")

    if "categorical_counts" in data:
        for col, counts in data["categorical_counts"].items():
            top = ", ".join([f"{k}({v})" for k, v in list(counts.items())[:5]])
            sections.append(f"{col} breakdown: {top}")

    data_str = "\n".join(sections)

    return f"""You are a senior business analyst at Rabbitt AI preparing an executive briefing for C-suite leadership.

Based on the following sales data summary, write a professional, insightful executive report:

--- DATA SUMMARY ---
{data_str}
--- END DATA ---

Your report must include:
1. **Executive Overview** - 2-3 sentence high-level performance snapshot
2. **Key Performance Highlights** - Top 3-5 specific insights with numbers
3. **Regional & Product Analysis** - Performance breakdown with commentary
4. **Order Fulfillment & Operational Notes** - Status insights if available
5. **Strategic Recommendations** - 2-3 actionable next steps for leadership
6. **Risk Flags** - Any concerning trends or gaps

Write in a confident, professional tone suitable for a board presentation. Use specific numbers. Be concise but comprehensive. Format with clear headers using markdown."""


async def generate_summary_gemini(prompt: str) -> str:
    """Generate summary using Google Gemini API."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={settings.GEMINI_API_KEY}"

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 1500,
        },
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]


async def generate_summary_groq(prompt: str) -> str:
    """Generate summary using Groq (Llama 3) API."""
    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "llama3-70b-8192",
        "messages": [
            {"role": "system", "content": "You are a senior business analyst preparing executive reports."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 1500,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


FALLBACK_TEMPLATE = """## Executive Sales Report

**Executive Overview**
Based on the uploaded sales data, the team processed {row_count} records. {revenue_note}

**Key Performance Highlights**
- Total records analyzed: {row_count}
- Data columns reviewed: {columns}
- {revenue_line}

**Strategic Recommendations**
1. Continue monitoring regional performance trends
2. Investigate any cancelled or pending orders for recovery opportunities
3. Align inventory with highest-performing product categories

**Note**: This is a system-generated summary. Configure GEMINI_API_KEY or GROQ_API_KEY for full AI-powered analysis.
"""


async def generate_summary(data: Dict[str, Any]) -> str:
    """Generate AI summary with fallback."""
    prompt = build_prompt(data)

    # Try configured provider first
    if settings.AI_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
        try:
            return await generate_summary_gemini(prompt)
        except Exception as e:
            logger.warning(f"Gemini failed: {e}. Trying Groq...")

    if settings.GROQ_API_KEY:
        try:
            return await generate_summary_groq(prompt)
        except Exception as e:
            logger.warning(f"Groq failed: {e}. Using fallback...")

    # Fallback template
    revenue_note = f"Total revenue recorded: ${data.get('total_revenue', 0):,.2f}." if "total_revenue" in data else ""
    revenue_line = f"Total Revenue: ${data.get('total_revenue', 0):,.2f}" if "total_revenue" in data else "Revenue data not detected"

    return FALLBACK_TEMPLATE.format(
        row_count=data.get("row_count", 0),
        columns=", ".join(data.get("columns", [])),
        revenue_note=revenue_note,
        revenue_line=revenue_line,
    )

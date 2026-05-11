import csv
import json
import os
import re
from pathlib import Path

import anthropic
import requests
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")

MODEL = "claude-haiku-4-5-20251001"
OUTPUT_DIR = Path("outputs")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def clean_json_text(text):
    text = text.strip()
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"^```\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def analyze_account(row):
    prompt = f"""
You are a senior Customer Success leader preparing a QBR risk and growth brief.

Return ONLY valid raw JSON.
No markdown. No explanation.

Use this exact structure:
{{
  "executive_summary": "short QBR-ready summary",
  "risk_level": "Low or Medium or High",
  "expansion_readiness": "Low or Medium or High",
  "key_risks": ["risk 1", "risk 2"],
  "growth_opportunities": ["opportunity 1", "opportunity 2"],
  "recommended_next_step": "specific recommended action"
}}

Account Data:
Account Name: {row["account_name"]}
ARR: {row["arr"]}
Health Score: {row["health_score"]}
Usage Trend: {row["usage_trend"]}
Open Tickets: {row["open_tickets"]}
NPS Score: {row["nps_score"]}
Renewal Date: {row["renewal_date"]}
Expansion Signal: {row["expansion_signal"]}
"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = response.content[0].text
    cleaned = clean_json_text(raw_text)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as error:
        print(f"JSON parse failed for {row['account_name']}: {error}")
        print("Raw response:", raw_text)
        return None


def save_markdown_report(row, result):
    OUTPUT_DIR.mkdir(exist_ok=True)

    filename = f"{row['account_name'].lower().replace(' ', '-')}-qbr-brief.md"
    path = OUTPUT_DIR / filename

    content = f"""# QBR Risk Brief — {row['account_name']}

## Account Snapshot

- **ARR:** ${row['arr']}
- **Health Score:** {row['health_score']}
- **Usage Trend:** {row['usage_trend']}
- **Open Tickets:** {row['open_tickets']}
- **NPS Score:** {row['nps_score']}
- **Renewal Date:** {row['renewal_date']}
- **Expansion Signal:** {row['expansion_signal']}

## Executive Summary

{result['executive_summary']}

## Risk Level

{result['risk_level']}

## Expansion Readiness

{result['expansion_readiness']}

## Key Risks

{chr(10).join(f"- {risk}" for risk in result['key_risks'])}

## Growth Opportunities

{chr(10).join(f"- {opportunity}" for opportunity in result['growth_opportunities'])}

## Recommended Next Step

{result['recommended_next_step']}
"""

    path.write_text(content, encoding="utf-8")
    print(f"Saved report: {path}")


def send_slack_alert(row, result):
    if not SLACK_WEBHOOK_URL:
        print("Slack webhook missing. Skipping alert.")
        return

    message = f"""
📊 *QBR Risk / Growth Brief*

*Account:* {row['account_name']}
*ARR:* ${row['arr']}

━━━━━━━━━━

*⚠️ Risk Level:* {result['risk_level']}
*📈 Expansion Readiness:* {result['expansion_readiness']}

*Executive Summary*
{result['executive_summary']}

*Recommended Next Step*
{result['recommended_next_step']}

━━━━━━━━━━
"""

    response = requests.post(SLACK_WEBHOOK_URL, json={"text": message}, timeout=10)

    if response.status_code == 200:
        print(f"Slack alert sent for {row['account_name']}.")
    else:
        print("Slack error:", response.status_code, response.text)


def should_alert(result):
    return (
        result["risk_level"] == "High"
        or result["expansion_readiness"] == "High"
    )


def main():
    print("ANTHROPIC KEY LOADED:", ANTHROPIC_API_KEY is not None)
    print("SLACK WEBHOOK LOADED:", SLACK_WEBHOOK_URL is not None)

    with open("accounts.csv", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            print(f"\nAnalyzing: {row['account_name']}")
            result = analyze_account(row)

            if result is None:
                continue

            print("Risk Level:", result["risk_level"])
            print("Expansion Readiness:", result["expansion_readiness"])

            save_markdown_report(row, result)

            if should_alert(result):
                send_slack_alert(row, result)


if __name__ == "__main__":
    main()
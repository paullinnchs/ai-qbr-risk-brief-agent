# AI QBR Risk Brief Agent

Claude-powered workflow that analyzes customer health signals, generates executive-ready QBR briefs, and sends Slack alerts for at-risk and expansion-ready accounts.

---

## Overview

This project automates a common Customer Success workflow:

1. Reads account data from a CSV file
2. Sends account signals to Claude via the Anthropic API
3. Generates structured QBR risk and growth analysis
4. Saves executive-ready markdown reports
5. Sends Slack alerts when:
   - Risk Level = High
   - Expansion Readiness = High

---

## Example Workflow

```text
accounts.csv
→ Claude API
→ JSON analysis
→ Markdown QBR brief
→ Slack alert
"""
Weekly & Monthly AI News Summarizer for Obsidian
Reads daily summary notes, consolidates them with Mistral via Ollama.
Usage:
  python summaries.py weekly
  python summaries.py monthly
"""

import re
import sys
import json
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

VAULT_PATH = Path(r"C:\Users\ahabibeddine\Desktop\obsidian")
AI_NEWS_PATH = VAULT_PATH / "AI News"
SUMMARIES_PATH = AI_NEWS_PATH / "Summaries"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "mistral"


def ollama(prompt: str, system: str) -> str:
    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "system": system,
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read()).get("response", "").strip()


def read_daily_notes(start: datetime, end: datetime) -> list[dict]:
    """Read all daily notes within date range, extract title/channel/summary/key points."""
    notes = []
    for folder in sorted(AI_NEWS_PATH.iterdir()):
        if not folder.is_dir() or folder.name == "Summaries":
            continue
        try:
            folder_date = datetime.strptime(folder.name, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if not (start <= folder_date <= end):
            continue
        for md_file in sorted(folder.glob("*.md")):
            text = md_file.read_text(encoding="utf-8")
            title = md_file.stem
            channel = re.search(r'^channel:\s*"?([^"\n]+)"?', text, re.MULTILINE)
            summary_match = re.search(r'## Summary\n\n(.+?)(?=\n##|\Z)', text, re.DOTALL)
            keypoints_match = re.search(r'## Key Points\n\n(.+?)(?=\n##|\Z)', text, re.DOTALL)
            notes.append({
                "date": folder.name,
                "title": title,
                "channel": channel.group(1).strip() if channel else "Unknown",
                "summary": summary_match.group(1).strip() if summary_match else "",
                "key_points": keypoints_match.group(1).strip() if keypoints_match else "",
            })
    return notes


def build_digest(notes: list[dict]) -> str:
    """Build a compact text digest of all notes to send to Mistral."""
    lines = []
    for n in notes:
        lines.append(f"[{n['date']}] {n['channel']} — {n['title']}")
        if n["summary"]:
            lines.append(f"  Summary: {n['summary'][:300]}")
        if n["key_points"]:
            # first 2 bullet points only to save tokens
            bullets = [l for l in n["key_points"].split("\n") if l.strip().startswith("-")][:2]
            lines.append("  " + " | ".join(bullets))
        lines.append("")
    return "\n".join(lines)


def generate_weekly(notes: list[dict], week_start: datetime, week_end: datetime) -> str:
    digest = build_digest(notes)
    period = f"{week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}"

    response = ollama(
        prompt=(
            f"Here are all AI/tech YouTube video summaries from the week of {period}:\n\n"
            f"{digest}\n\n"
            "Write a weekly digest with exactly this format:\n\n"
            "## Week Overview\n"
            "2-3 sentences summarizing the overall themes and tone of the week in AI.\n\n"
            "## Top Stories\n"
            "The 5 most important stories, each as:\n"
            "### [Story Title]\n"
            "- **Channel:** name\n"
            "- **Why it matters:** one sentence\n\n"
            "## Trends This Week\n"
            "3 bullet points on recurring themes or patterns across videos.\n\n"
            "## Quick Hits\n"
            "Other notable videos in one line each."
        ),
        system="You are an AI news editor creating a weekly digest for a professional knowledge base. Be concise, insightful, and highlight what actually matters."
    )
    return response


def generate_monthly(notes: list[dict], year: int, month: int) -> str:
    digest = build_digest(notes)
    month_name = datetime(year, month, 1).strftime("%B %Y")

    response = ollama(
        prompt=(
            f"Here are all AI/tech YouTube video summaries from {month_name}:\n\n"
            f"{digest}\n\n"
            "Write a monthly report with exactly this format:\n\n"
            "## Month in Review\n"
            "3-4 sentences on the overall state of AI in this month.\n\n"
            "## Biggest News of the Month\n"
            "The top 3 stories that defined this month, each as:\n"
            "### [Story Title]\n"
            "- **Impact:** why this was significant\n"
            "- **Source:** channel name\n\n"
            "## Major Themes\n"
            "4-5 bullet points on the dominant themes across the month.\n\n"
            "## Companies & Models to Watch\n"
            "List companies, models, or technologies that appeared repeatedly.\n\n"
            "## Looking Ahead\n"
            "2-3 sentences on what to watch in the coming month based on trends."
        ),
        system="You are an AI industry analyst writing a monthly report for a professional knowledge base. Focus on big-picture trends and genuinely important developments."
    )
    return response


def save_weekly(content: str, week_start: datetime, notes: list[dict]) -> Path:
    SUMMARIES_PATH.mkdir(parents=True, exist_ok=True)
    filename = SUMMARIES_PATH / f"Weekly {week_start.strftime('%Y-%m-%d')}.md"
    week_end = week_start + timedelta(days=6)
    note_links = "\n".join(
        f"- [[{n['date']}/{n['title']}|{n['title']}]] ({n['channel']})"
        for n in notes
    )
    text = f"""---
type: weekly-summary
week: "{week_start.strftime('%Y-%m-%d')}"
videos_covered: {len(notes)}
tags: [ai-news, weekly-summary]
---

# Weekly AI News Digest — {week_start.strftime('%B %d')} to {week_end.strftime('%B %d, %Y')}

{content}

---

## Source Notes ({len(notes)} videos)

{note_links}
"""
    filename.write_text(text, encoding="utf-8")
    return filename


def save_monthly(content: str, year: int, month: int, notes: list[dict]) -> Path:
    SUMMARIES_PATH.mkdir(parents=True, exist_ok=True)
    month_str = datetime(year, month, 1).strftime("%Y-%m")
    month_name = datetime(year, month, 1).strftime("%B %Y")
    filename = SUMMARIES_PATH / f"Monthly {month_str}.md"
    note_links = "\n".join(
        f"- [[{n['date']}/{n['title']}|{n['title']}]] ({n['channel']}, {n['date']})"
        for n in notes
    )
    text = f"""---
type: monthly-summary
month: "{month_str}"
videos_covered: {len(notes)}
tags: [ai-news, monthly-summary]
---

# Monthly AI News Report — {month_name}

{content}

---

## All Source Notes ({len(notes)} videos)

{note_links}
"""
    filename.write_text(text, encoding="utf-8")
    return filename


def run_weekly():
    today = datetime.now(timezone.utc)
    week_end = today - timedelta(days=1)
    week_start = week_end - timedelta(days=6)
    print(f"Generating weekly summary: {week_start.strftime('%Y-%m-%d')} → {week_end.strftime('%Y-%m-%d')}")

    notes = read_daily_notes(week_start, week_end)
    if not notes:
        print("No daily notes found for this week. Nothing to summarize.")
        return

    print(f"Found {len(notes)} notes. Summarizing with Mistral...")
    content = generate_weekly(notes, week_start, week_end)
    path = save_weekly(content, week_start, notes)
    print(f"Saved: {path.relative_to(VAULT_PATH)}")


def run_monthly():
    today = datetime.now(timezone.utc)
    # Summarize the previous month
    first_of_this_month = today.replace(day=1)
    last_month_end = first_of_this_month - timedelta(days=1)
    year, month = last_month_end.year, last_month_end.month
    month_start = last_month_end.replace(day=1)
    print(f"Generating monthly summary: {month_start.strftime('%B %Y')}")

    notes = read_daily_notes(month_start, last_month_end)
    if not notes:
        print("No daily notes found for last month. Nothing to summarize.")
        return

    print(f"Found {len(notes)} notes. Summarizing with Mistral...")
    content = generate_monthly(notes, year, month)
    path = save_monthly(content, year, month, notes)
    print(f"Saved: {path.relative_to(VAULT_PATH)}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("weekly", "monthly"):
        print("Usage: python summaries.py weekly|monthly")
        sys.exit(1)

    # Verify Ollama is running
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=5)
    except Exception:
        print("ERROR: Ollama is not running. Start it and try again.")
        sys.exit(1)

    if sys.argv[1] == "weekly":
        run_weekly()
    else:
        run_monthly()

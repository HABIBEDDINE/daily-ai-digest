"""
Daily YouTube AI News Summarizer for Obsidian
Fetches videos from the last 24h via yt-dlp, summarizes with Mistral via Ollama (free/local).
Requires: Ollama running with mistral model pulled
"""

import re
import sys
import json
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

import yt_dlp

VAULT_PATH = Path(r"C:\Users\ahabibeddine\Desktop\obsidian")
AI_NEWS_PATH = VAULT_PATH / "AI News"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "mistral"

CHANNELS = [
    ("Nick Saraev",       "UCbo-KbSjJDG6JWQ_MTZ_rNA"),
    ("Nate Herk",         "UC2ojq-nuP8ceeHqiroeKhBA"),
    ("IBM Technology",    "UCKWaEZ-_VweaEx1j62do_vQ"),
    ("No Priors Podcast", "UCSI7h9hydQ40K5MJHnCrQvw"),
    ("How I AI",          "UCRYY7IEbkHLH_ScJCu9eWDQ"),
    ("AI Engineer",       "UCLKPca3kwwd-B59HNr-_lvA"),
    ("Brock Mesarich",    "UCjc1vfduI7BhVMXBLJLDjmA"),
    ("Tech With Tim",     "UC4JX40jDee_tINbkjycV4Sg"),
    ("Two Minute Papers", "UCbfYPyITQ-7l4upoX8nvctg"),
    ("Tina Huang",        "UC2UXDak6o7rBm23k3Vv5dww"),
    ("AI Explained",      "UCNJ1Ymd5yFuUPtn21xtRbbw"),
    ("The AI Advantage",  "UCHhYXsLBEVVnbvsq57n1MTQ"),
    ("Matt Wolfe",        "UChpleBmo18P08aKCIgti38g"),
    ("All About AI",      "UCR9j1jqqB5Rse69wjUnbYwA"),
    ("Anthropic",         "UCrDwWp7EBBv4NwvScIpBDOA"),
    ("OpenAI",            "UCXZCJLdBC09xxGZ6gcdrc6A"),
    ("Perplexity",        "UCYqxnCFtaC4-iC_bwt2bRLg"),
    ("Hugging Face",      "UCHlNU7kIZhRgSbhHvFoy72w"),
    ("Prompt Engineering","UCDq7SjbgRKty5TgGafW8Clg"),
    ("NVIDIA",            "UCHuiy8bXnmK5nisYHUd1J5g"),
    ("LangChain",         "UCC-lyoTfSrcJzA1ab3APAgw"),
    ("Cursor",            "UC6YYHJzM6PhZ2Yey9BQiUaw"),
    ("IBM",               "UC8cc4pVKVHG7A9fbNsRNrLQ"),
    ("TheAIGRID",         "UCbY9xX3_jW5c2fjlZVBI4cg"),
]


def summarize_video(video: dict) -> tuple[str, str]:
    prompt = (
        f"Channel: {video['channel']}\n"
        f"Title: {video['title']}\n"
        f"Description: {video['description']}\n\n"
        "Write exactly this format:\n\n"
        "SUMMARY:\n"
        "2-3 sentences about what this video covers.\n\n"
        "KEY POINTS:\n"
        "- point one\n"
        "- point two\n"
        "- point three"
    )
    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "system": "You summarize YouTube videos for an Obsidian knowledge base. Be concise and factual.",
    }).encode("utf-8")

    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read())

    raw = result.get("response", "")
    parts = raw.split("KEY POINTS:")
    summary = parts[0].replace("SUMMARY:", "").strip()
    key_points = parts[1].strip() if len(parts) > 1 else "- No key points extracted."
    return summary, key_points


def get_recent_videos(hours: int = 24) -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    dateafter = (datetime.now() - timedelta(hours=hours)).strftime("%Y%m%d")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
        "skip_download": True,
        "playlist_items": "1-10",
        "dateafter": dateafter,
        "ignoreerrors": True,
    }

    videos = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for channel_name, channel_id in CHANNELS:
            url = f"https://www.youtube.com/channel/{channel_id}/videos"
            try:
                info = ydl.extract_info(url, download=False)
                if not info or "entries" not in info:
                    continue
                for entry in (info["entries"] or []):
                    if entry is None:
                        continue
                    upload_date = entry.get("upload_date")
                    if not upload_date:
                        continue
                    pub = datetime.strptime(upload_date, "%Y%m%d").replace(tzinfo=timezone.utc)
                    duration = entry.get("duration") or 0
                    if pub >= cutoff and duration <= 600:
                        videos.append({
                            "channel": channel_name,
                            "title": entry.get("title", "Untitled"),
                            "link": entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry.get('id','')}",
                            "description": entry.get("description", "")[:1500],
                            "published": pub,
                        })
            except Exception as e:
                print(f"  [WARN] Could not fetch {channel_name}: {e}", file=sys.stderr)

    return videos


def safe_filename(title: str, max_len: int = 80) -> str:
    return re.sub(r'[<>:"/\\|?*\n\r]', "", title).strip()[:max_len]


def save_note(video: dict, summary: str, key_points: str) -> Path:
    date_str = video["published"].strftime("%Y-%m-%d")
    folder = AI_NEWS_PATH / date_str
    folder.mkdir(parents=True, exist_ok=True)

    filename = folder / f"{safe_filename(video['title'])}.md"
    tag = video["channel"].lower().replace(" ", "-")

    content = f"""---
channel: "{video['channel']}"
date: {date_str}
source: "{video['link']}"
tags: [ai-news, youtube, {tag}]
---

# {video['title']}

| | |
|---|---|
| Channel | {video['channel']} |
| Date | {date_str} |
| Link | [Watch on YouTube]({video['link']}) |

## Summary

{summary}

## Key Points

{key_points}
"""
    filename.write_text(content, encoding="utf-8")
    return filename


def main():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Starting daily YouTube summary...")

    # Verify Ollama is running
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=5)
    except Exception:
        print("ERROR: Ollama is not running. Start it and try again.", file=sys.stderr)
        sys.exit(1)

    videos = get_recent_videos(hours=24)
    if not videos:
        print("No new videos in the last 24 hours. Nothing to do.")
        return

    print(f"Found {len(videos)} new video(s). Summarizing with Mistral (local)...")

    saved = 0
    for video in videos:
        try:
            title_display = video['title'][:60].encode('ascii', 'replace').decode()
            print(f"  → {video['channel']}: {title_display}...")
            summary, key_points = summarize_video(video)
            note_path = save_note(video, summary, key_points)
            print(f"    Saved: {note_path.relative_to(VAULT_PATH)}")
            saved += 1
        except Exception as e:
            print(f"    [ERROR] {e}", file=sys.stderr)

    print(f"\nDone. {saved}/{len(videos)} notes saved to AI News/")


if __name__ == "__main__":
    main()

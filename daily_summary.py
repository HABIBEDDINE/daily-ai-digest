"""
Daily YouTube AI News Summarizer for Obsidian
Features:
  - Fetches videos from last 24h via yt-dlp
  - Summarizes with Mistral (local Ollama)
  - Extracts keyword topics/tags
  - Links related notes (last 30 days)
  - Maintains Topic Index
  - Detects weekly trending topics
Requires: Ollama running with mistral model pulled
"""

import re
import sys
import json
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

VAULT_PATH = Path(r"C:\Users\ahabibeddine\Desktop\obsidian")
AI_NEWS_PATH = VAULT_PATH / "AI News"
TRENDS_PATH = AI_NEWS_PATH / "Trends"
TOPIC_INDEX_PATH = AI_NEWS_PATH / "Topic Index.md"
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


# ── Ollama helper ─────────────────────────────────────────────────────────────

def ollama(prompt: str, system: str = "", timeout: int = 120) -> str:
    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "system": system,
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL, data=payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read()).get("response", "").strip()


# ── Video fetching ────────────────────────────────────────────────────────────

def get_recent_videos(hours: int = 24) -> list[dict]:
    import yt_dlp
    cutoff_date = (datetime.now(timezone.utc) - timedelta(hours=hours)).date()
    dateafter = (datetime.now() - timedelta(hours=hours)).strftime("%Y%m%d")
    ydl_opts = {
        "quiet": True, "no_warnings": True,
        "extract_flat": False, "skip_download": True,
        "playlist_items": "1-10", "dateafter": dateafter,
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
                    if pub.date() >= cutoff_date and duration <= 900:
                        videos.append({
                            "channel": channel_name,
                            "title": entry.get("title", "Untitled"),
                            "link": entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry.get('id','')}",
                            "description": entry.get("description", "")[:1500],
                            "published": pub,
                        })
            except Exception as e:
                print(f"  [WARN] {channel_name}: {e}", file=sys.stderr)
    return videos


# ── AI processing ─────────────────────────────────────────────────────────────

def summarize_video(video: dict) -> tuple[str, str]:
    raw = ollama(
        prompt=(
            f"Channel: {video['channel']}\n"
            f"Title: {video['title']}\n"
            f"Description: {video['description']}\n\n"
            "Write exactly this format:\n\n"
            "SUMMARY:\n2-3 sentences about what this video covers.\n\n"
            "KEY POINTS:\n- point one\n- point two\n- point three"
        ),
        system="You summarize YouTube videos for an Obsidian knowledge base. Be concise and factual."
    )
    parts = raw.split("KEY POINTS:")
    summary = parts[0].replace("SUMMARY:", "").strip()
    key_points = parts[1].strip() if len(parts) > 1 else "- No key points extracted."
    return summary, key_points


def extract_topics(video: dict, summary: str, key_points: str) -> list[str]:
    raw = ollama(
        prompt=(
            f"Title: {video['title']}\n"
            f"Summary: {summary}\n"
            f"Key Points: {key_points}\n\n"
            "Extract 3-5 specific keyword tags for this AI/tech content.\n"
            "Use short specific terms like: MCP, agents, Claude, RAG, LLM, "
            "fine-tuning, GPT-5, Gemini, computer-vision, robotics, multimodal, etc.\n"
            "Return ONLY a comma-separated list. Example: Claude, agents, MCP, tool-use"
        ),
        system="You extract concise keyword tags from AI/tech content. Return only comma-separated tags, nothing else."
    )
    tags = [re.sub(r"[^a-zA-Z0-9\-]", "", t.strip().replace(" ", "-")) for t in raw.split(",")]
    return [t for t in tags if t][:5]


# ── Note helpers ──────────────────────────────────────────────────────────────

def safe_filename(title: str, max_len: int = 80) -> str:
    return re.sub(r'[<>:"/\\|?*\n\r]', "", title).strip()[:max_len]


def parse_note_topics(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
        fm = re.search(r"^---\n(.+?)\n---", text, re.DOTALL)
        if not fm:
            return []
        match = re.search(r"topics:\s*\[([^\]]*)\]", fm.group(1))
        if not match:
            return []
        return [t.strip().strip('"').strip("'") for t in match.group(1).split(",") if t.strip()]
    except Exception:
        return []


def find_related_notes(topics: list[str], current_path: Path, days: int = 30) -> list[Path]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    related = []
    topic_set = set(topics)
    for folder in sorted(AI_NEWS_PATH.iterdir(), reverse=True):
        if not folder.is_dir() or folder.name in ("Summaries", "Trends"):
            continue
        try:
            folder_date = datetime.strptime(folder.name, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if folder_date < cutoff:
            continue
        for md_file in folder.glob("*.md"):
            if md_file == current_path:
                continue
            note_topics = set(parse_note_topics(md_file))
            if topic_set & note_topics:
                related.append(md_file)
    return related[:5]


# ── Save note ─────────────────────────────────────────────────────────────────

def save_note(video: dict, summary: str, key_points: str, topics: list[str]) -> Path:
    date_str = video["published"].strftime("%Y-%m-%d")
    folder = AI_NEWS_PATH / date_str
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{safe_filename(video['title'])}.md"
    channel_tag = video["channel"].lower().replace(" ", "-")
    topics_yaml = ", ".join(f'"{t}"' for t in topics)

    content = f"""---
channel: "{video['channel']}"
date: {date_str}
source: "{video['link']}"
tags: [ai-news, youtube, {channel_tag}]
topics: [{topics_yaml}]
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
    path.write_text(content, encoding="utf-8")
    return path


def add_related_section(path: Path, related: list[Path]):
    if not related:
        return
    text = path.read_text(encoding="utf-8")
    if "## Related" in text:
        return
    links = "\n".join(
        f"- [[{p.parent.name}/{p.stem}|{p.stem}]]"
        for p in related
    )
    path.write_text(text + f"\n## Related\n\n{links}\n", encoding="utf-8")


# ── Topic Index ───────────────────────────────────────────────────────────────

def update_topic_index():
    topic_map: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for folder in sorted(AI_NEWS_PATH.iterdir()):
        if not folder.is_dir() or folder.name in ("Summaries", "Trends"):
            continue
        try:
            datetime.strptime(folder.name, "%Y-%m-%d")
        except ValueError:
            continue
        for md_file in sorted(folder.glob("*.md")):
            for tag in parse_note_topics(md_file):
                topic_map[tag].append((folder.name, md_file.stem))

    lines = [
        "# Topic Index\n\n",
        f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n",
    ]
    for topic in sorted(topic_map.keys()):
        lines.append(f"## {topic}\n\n")
        for date, title in sorted(topic_map[topic], reverse=True):
            lines.append(f"- [[{date}/{title}|{title}]] ({date})\n")
        lines.append("\n")

    TOPIC_INDEX_PATH.write_text("".join(lines), encoding="utf-8")
    return len(topic_map)


# ── Trend detection ───────────────────────────────────────────────────────────

def detect_and_save_trends(days: int = 7):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    topic_notes: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for folder in AI_NEWS_PATH.iterdir():
        if not folder.is_dir() or folder.name in ("Summaries", "Trends"):
            continue
        try:
            folder_date = datetime.strptime(folder.name, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if folder_date < cutoff:
            continue
        for md_file in folder.glob("*.md"):
            for tag in parse_note_topics(md_file):
                topic_notes[tag].append((folder.name, md_file.stem))

    trending = {t: notes for t, notes in topic_notes.items() if len(notes) >= 3}
    if not trending:
        return None

    TRENDS_PATH.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    week_label = f"{now.strftime('%Y')}-W{now.strftime('%W')}"
    trend_file = TRENDS_PATH / f"{week_label}.md"

    top5 = sorted(trending.items(), key=lambda x: len(x[1]), reverse=True)[:5]
    sections = []
    for topic, notes in top5:
        titles = [n[1] for n in notes[:5]]
        why = ollama(
            prompt=(
                f"Topic: {topic}\n"
                f"Videos this week:\n" + "\n".join(f"- {t}" for t in titles) +
                "\n\nIn 2 sentences, why is this topic trending in AI this week?"
            ),
            system="You are an AI trend analyst. Be concise and insightful."
        )
        links = "\n".join(f"  - [[{n[0]}/{n[1]}|{n[1]}]]" for n in notes)
        sections.append(
            f"### {topic} ({len(notes)} mentions)\n\n{why}\n\n**Videos:**\n{links}\n"
        )

    content = f"""---
type: weekly-trends
week: "{week_label}"
tags: [ai-news, trends]
---

# Trending AI Topics — {week_label}

*Generated: {now.strftime('%Y-%m-%d %H:%M')}*

## Top Trending Topics

{"---\n".join(sections)}"""

    trend_file.write_text(content, encoding="utf-8")
    return trend_file, list(trending.keys())


# ── Daily Note Creator ────────────────────────────────────────────────────────

def create_daily_note():
    today = datetime.now()
    date_str = today.strftime("%Y-%m-%d")
    day_name = today.strftime("%A")
    week_num = today.strftime("%W")
    yesterday = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    tomorrow = (today + timedelta(days=1)).strftime("%Y-%m-%d")

    daily_notes_path = VAULT_PATH / "010 Daily Notes"
    daily_notes_path.mkdir(parents=True, exist_ok=True)
    note_path = daily_notes_path / f"{date_str}.md"

    if note_path.exists():
        print(f"  Daily note already exists: {date_str}.md")
        return note_path

    content = f"""---
date: {date_str}
day: {day_name}
week: W{week_num}
hijri:
tags: [daily]
---

# {date_str} — {day_name}

---

## 🌅 Morning Intention
> بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ
> My main goal today:

---

## 🕌 Daily Prayers

**Fajr** — Time: ___
- [ ] 🕌 Prayed in Mosque
- [ ] ✅ Done

**Dhuhr** — Time: ___
- [ ] 🕌 Prayed in Mosque
- [ ] ✅ Done

**Asr** — Time: ___
- [ ] 🕌 Prayed in Mosque
- [ ] ✅ Done

**Maghrib** — Time: ___
- [ ] 🕌 Prayed in Mosque
- [ ] ✅ Done

**Isha** — Time: ___
- [ ] 🕌 Prayed in Mosque
- [ ] ✅ Done

---

## 📖 Quran & Adhkar

- [ ] 📖 Quran Wird — Pages read: ___
- [ ] 🌄 Adhkar Sabah (Morning Remembrance)
- [ ] 🌇 Adhkar Masaa (Evening Remembrance)
- [ ] 🌙 Adhkar before Sleep

---

## 🔁 Fasting Tracker

- [ ] 💚 Fasting today (Monday / Thursday / Ayyam al-Beed)

> Ayyam al-Beed = 13th, 14th, 15th of the Hijri month

---

## ✅ Top 3 Priorities Today

- [ ] 🔴
- [ ] 🟡
- [ ] 🟢

---

## 📋 Tasks

### 💼 Work & Course
- [ ] 📚 Course study session → Course: ___
- [ ]
- [ ]

### 🏠 Personal
- [ ]
- [ ]

---

## 🏃 Sport
> Friday / Saturday / Sunday only

- [ ] 🏋️ Sport session done
- Type: ___
- Duration: ___

---

## 📵 Habit Tracker — Things to AVOID

**📱 Social Media (limit 30 min)**
- [ ] ✅ Avoided
- [ ] ❌ Relapsed

**▶️ YouTube (non-learning)**
- [ ] ✅ Avoided
- [ ] ❌ Relapsed

**🍔 Fast Food**
- [ ] ✅ Avoided
- [ ] ❌ Relapsed

**❓ Other: ___**
- [ ] ✅ Avoided
- [ ] ❌ Relapsed

---

## 💼 Work Log

### 📅 Meetings
-

### 🔨 What I Worked On
-

### 🚧 Blockers
-

---

## 📚 Certification Study

- [ ] Study session today — Cert: ___ | Topics: ___ | Duration: ___
- [ ] Practice questions done: ___ / ___
- [ ] Watched video: ___

> 🔗 [[070 Certifications/In Progress/AZ-900 Study Tracker|AZ-900 Study Tracker]]

---

## 🧠 Learning & AI Notes
> What did I learn today?

-

### 🔗 Related Notes
-

---

## 📊 End of Day Review

**Energy level:** ⭐⭐⭐⭐⭐

**What went well:**
-

**What could be better:**
-

**Carry over to tomorrow:**
- [ ]

---

## 💭 Thoughts & Ideas

-

---

## 🇬🇧 English Learning

### Free Practice
- [ ] Watch 1 YouTube lesson (English with James / English with Lucy / Vanessa)
- [ ] 15 min HelloTalk conversation with a native speaker
- [ ] 10 min ChatGPT voice mode practice

### Paid Session
- [ ] iTalki / Cambly / Preply lesson scheduled:
- [ ] Topic to prepare:

### Today's Notes
- New words learned:
- Expressions to remember:
- Mistakes to fix:

### Reflection
- Confidence level today (1–5):
- What went well:
- What to improve tomorrow:

---

## 🤲 Evening Dua
> اللَّهُمَّ بِكَ أَمْسَيْنَا، وَبِكَ أَصْبَحْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ الْمَصِيرُ

---

*Yesterday → [[{yesterday}]] | Tomorrow → [[{tomorrow}]]*
"""
    note_path.write_text(content, encoding="utf-8")
    print(f"  Created daily note: {date_str}.md")
    return note_path


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Starting daily YouTube summary...")

    print("Creating today's daily note...")
    create_daily_note()

    try:
        urllib.request.urlopen("http://localhost:11434", timeout=5)
    except Exception:
        print("ERROR: Ollama is not running. Start it and try again.", file=sys.stderr)
        sys.exit(1)

    videos = get_recent_videos(hours=24)
    if not videos:
        print("No new videos in the last 24 hours. Nothing to do.")
        return

    print(f"Found {len(videos)} video(s). Processing...")
    saved = 0

    for video in videos:
        try:
            title_display = video["title"][:55].encode("ascii", "replace").decode()
            print(f"  -> {video['channel']}: {title_display}...")

            summary, key_points = summarize_video(video)
            topics = extract_topics(video, summary, key_points)
            path = save_note(video, summary, key_points, topics)

            related = find_related_notes(topics, path)
            add_related_section(path, related)

            print(f"    Topics : {', '.join(topics)}")
            print(f"    Related: {len(related)} notes linked")
            print(f"    Saved  : {path.relative_to(VAULT_PATH)}")
            saved += 1
        except Exception as e:
            print(f"    [ERROR] {e}", file=sys.stderr)

    print(f"\nUpdating Topic Index...")
    topic_count = update_topic_index()
    print(f"  {topic_count} topics indexed.")

    print("Detecting trends...")
    result = detect_and_save_trends(days=7)
    if result:
        trend_file, trending_topics = result
        print(f"  Trending: {', '.join(trending_topics)}")
        print(f"  Saved   : {trend_file.relative_to(VAULT_PATH)}")
    else:
        print("  No trending topics yet (need 3+ mentions per topic this week).")

    print(f"\nDone. {saved}/{len(videos)} notes saved.")


if __name__ == "__main__":
    main()

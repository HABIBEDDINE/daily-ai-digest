# 🎯 Obsidian AI News Summarizer

Automatically fetch, summarize, and organize YouTube AI news into your Obsidian vault — **100% free**, no API keys required.

Uses **yt-dlp** to fetch videos and **Ollama + Mistral** to summarize them locally on your machine.

---

## ✨ Features

- **Daily summaries** — fetches new videos from 24 monitored AI/tech YouTube channels every day at 8 AM
- **Weekly digest** — every Sunday, consolidates the week into top stories, trends, and quick hits
- **Monthly report** — on the 1st of each month, generates a big-picture analysis of the month's AI news
- **Smart filtering** — skips videos longer than 10 minutes and premiere/upcoming videos
- **Runs on startup** — if your PC was off at scheduled time, tasks run automatically when you turn it on
- **Fully local** — summarization runs on your machine via Ollama, no data sent to external APIs

---

## 📁 Output Structure

```
obsidian/
└── AI News/
    ├── 2026-04-18/
    │   ├── Claude Opus 4.7 Review.md
    │   └── AI News Weekly Roundup.md
    ├── 2026-04-19/
    │   └── ...
    └── Summaries/
        ├── Weekly 2026-04-14.md
        └── Monthly 2026-04.md
```

Each daily note contains:
- Channel name, date, and YouTube link
- AI-generated summary (2-3 sentences)
- Key points (3-5 bullets)
- Obsidian frontmatter with tags

---

## 🚀 Setup

### 1. Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running

### 2. Install dependencies

```bash
pip install yt-dlp
```

### 3. Pull the Mistral model

```bash
ollama pull mistral
```

### 4. Configure your vault path

Open `daily_summary.py` and `summaries.py` and update:

```python
VAULT_PATH = Path(r"C:\Your\Obsidian\Vault\Path")
```

### 5. Run manually (test)

```bash
python daily_summary.py
python summaries.py weekly
python summaries.py monthly
```

---

## ⏰ Automated Scheduling (Windows Task Scheduler)

Run these commands in PowerShell to schedule all three tasks:

```powershell
# Daily at 8:00 AM
$action = New-ScheduledTaskAction -Execute 'python' -Argument 'C:\path\to\scripts\daily_summary.py'
$trigger = New-ScheduledTaskTrigger -Daily -At 08:00
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName 'Obsidian Daily YouTube Summary' -Action $action -Trigger $trigger -Settings $settings -Force

# Weekly every Sunday at 8:30 AM
$action = New-ScheduledTaskAction -Execute 'python' -Argument 'C:\path\to\scripts\summaries.py weekly'
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 08:30
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName 'Obsidian Weekly AI Summary' -Action $action -Trigger $trigger -Settings $settings -Force

# Monthly on 1st at 9:00 AM
schtasks /create /tn "Obsidian Monthly AI Summary" /tr "python C:\path\to\scripts\summaries.py monthly" /sc monthly /d 1 /st 09:00 /f
```

> **Note:** All tasks use `StartWhenAvailable` — if your PC was off at the scheduled time, the task runs automatically on next startup.

---

## 📺 Monitored Channels (24)

| Channel | Focus |
|---|---|
| Nick Saraev | AI automation & productivity |
| Nate Herk | AI tools & workflows |
| IBM Technology | Enterprise AI & cloud |
| No Priors Podcast | AI research & industry |
| How I AI | Practical AI use cases |
| AI Engineer | AI engineering & development |
| Brock Mesarich | AI news & tutorials |
| Tech With Tim | Python & AI development |
| Two Minute Papers | AI research papers |
| Tina Huang | Data science & AI |
| AI Explained | AI concepts & news |
| The AI Advantage | Business AI applications |
| Matt Wolfe | AI tools & news |
| All About AI | AI tools & tutorials |
| Anthropic | Claude & AI safety |
| OpenAI | GPT & AI products |
| Perplexity | AI search & research |
| Hugging Face | Open source AI & ML |
| Prompt Engineering | Prompting techniques |
| NVIDIA | GPU & AI infrastructure |
| LangChain | LLM frameworks |
| Cursor | AI coding tools |
| IBM | Enterprise technology |
| TheAIGRID | AI news & analysis |

---

## ⚙️ Configuration

### Change the AI model

In both scripts, update:
```python
OLLAMA_MODEL = "mistral"  # or "llama3.2", "llama3.1", etc.
```

### Change video length limit

In `daily_summary.py`:
```python
duration <= 600  # 600 seconds = 10 minutes
```

### Add a new channel

```python
# Get channel ID
python -c "
import yt_dlp
with yt_dlp.YoutubeDL({'quiet': True, 'extract_flat': True, 'playlist_items': '1'}) as ydl:
    info = ydl.extract_info('https://www.youtube.com/@ChannelHandle/videos', download=False)
    print(info.get('channel_id'))
"
```

Then add to `CHANNELS` list in `daily_summary.py`:
```python
("Channel Name", "CHANNEL_ID_HERE"),
```

---

## 📋 Requirements

```
yt-dlp
ollama (running locally with mistral model)
```

---

## 🪪 License

MIT — free to use, modify, and share.

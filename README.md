# ZhTrainer

Chrome extension + local Python backend for Mandarin phrase practice: hourly reminders, typed translation, and local scoring with SRS-style scheduling.

## Features

- **Hourly notifications** with “Practice now” and “Snooze 10m”
- **Typed translation** (ZH → EN) with instant feedback
- **Local scoring** via semantic similarity (no API keys)
- **SRS-lite scheduling** (Again / Hard / Good / Easy)
- **Pre-loaded phrase set** (100 HSK-style phrases in `data/phrases.jsonl`)

## Prerequisites

- **Python 3.8+** (3.11 recommended)
- **Chrome** (or Chromium)
- ~2 GB free disk space for first-time model download

## Backend setup

1. **Create and activate a virtual environment:**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   # source .venv/bin/activate   # macOS/Linux
   ```

2. **Install dependencies:**

   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Start the server** (from the project root):

   ```bash
   uvicorn backend.app:app --reload
   ```

   Server runs at **http://localhost:8000**. The first run downloads translation and embedding models (~500 MB); later runs use the cache and work offline.

## Extension setup

1. Open **chrome://extensions**
2. Turn on **Developer mode**
3. Click **Load unpacked** and choose the **`extension`** folder
4. Ensure the backend is running so the popup can reach `http://localhost:8000`

## Usage

1. **Notifications** – About once per hour you get “ZhTrainer – Ready for your next phrase?” with **Practice now** (opens popup) or **Snooze 10m**.
2. **Practice** – Open the popup (toolbar icon or notification). You see a Chinese phrase and pinyin; type your English translation and click **Submit**.
3. **Feedback** – You get a score, verdict, model translation, and short reasons. Then choose **Again / Hard / Good / Easy** to schedule the next review.
4. **Next phrase** – After grading, the next phrase loads automatically.

## Phrase dataset

- **File:** `data/phrases.jsonl` (one JSON object per line).
- **Fields:** `id`, `zh`, `pinyin`, `en_gloss`, `tags`.
- **Content:** 100 HSK-style phrases (greetings, verbs, food, numbers, basics). No manual phrase entry needed for the first rendition.
- **SRS state** is stored in `data/srs.json` (created at runtime).

## License

MIT (see LICENSE).

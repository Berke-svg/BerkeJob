# BerkeJob | برکه

A Persian job and freelance search app with local bookmarks, Tehran-day filtering and optional multilingual ranking.

<div dir="rtl">

عنوان شغل را مستقیم وارد کنید، مثلاً «حسابدار»، «پرستار» یا «مدیر پروژه». برای کار فریلنسری «پروژه ترجمه» بنویسید یا نوع همکاری را دستی انتخاب کنید. در حالت «فقط امروز»، موارد بدون زمان قابل تشخیص حذف می‌شوند. برای دیدن آن‌ها «همهٔ تاریخ‌ها» را انتخاب کنید.

</div>

## Run on Windows with Python 3.13

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -q
.\run.cmd
```

Open http://127.0.0.1:5187/ and stop with Ctrl+C. On macOS or Linux use .venv/bin/python instead and run app.py directly.

### Optional semantic ranking

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\.venv\Scripts\python.exe fetch_model.py
```

Restart the app. Model weights and tokenizer (~135 MB) come from [Xenova multilingual MiniLM](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2). The downloader checks the pinned SHA-256 digests. Inference uses ONNX Runtime locally. Card texts are truncated to 128 tokens. Scores are cosine similarity, not hiring probabilities. If inference fails the app falls back to keyword matches.

## Sources and limits

- Job titles are sent to Jooiakar. Supported technical categories also use Quera Magnet. Jobinja and Jobvision open via browser search links.
- Projects use Karlancer and ParsCoders. Unsupported categories use general pages filtered locally. Each search reads the first available page per source, not a complete index.
- Today means the current calendar day in Tehran (UTC+03:30). The app interprets relative labels conservatively, excluding uncertain timestamps near midnight. Source timestamps can reflect listings being refreshed. Check the original before applying.
- For saved Jobinja or Karlancer HTML files (up to 5 MB), select all dates. No sign-in, application submission or background polling.
- City and compensation extraction depend on available metadata. Check source terms before use. HTML changes or outages can break individual providers.

## Architecture

Flask handles the form and Jinja templates. jobs.py handles intent and keywords. sources.py fetches public listings, parses cards with Beautiful Soup and ranks results. freshness.py interprets timestamps. semantic.py provides optional embeddings. storage.py stores one local profile and unique bookmarks in private.sqlite3. Do not expose the development server or share the unencrypted database.

The bundled Vazirmatn font is distributed under the SIL Open Font License in static/OFL.txt.

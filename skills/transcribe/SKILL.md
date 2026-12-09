---
name: transcribe
description: >
  Transcribe and summarize any video from a URL. Drop a link (or several) and get
  the spoken words as text plus a clean summary, saved as one markdown file per
  video. Runs locally and free: yt-dlp pulls the audio, faster-whisper does
  speech-to-text on this machine, then Claude summarizes. Works on YouTube,
  Shorts, TikTok, Reels, X/Twitter, Facebook and ~1000 other sites yt-dlp
  supports. Trigger: "/transcribe <url>", pasting one or more video links (often
  with notes), "transcribe this", "summarize this video", "what does this video say".
---

# /transcribe: drop link(s), get searchable notes

## What it does
The user pastes one or more video links, often with their own notes around some
of them. You transcribe each one locally and **write one markdown file per video**
with their note attached to the right video, a summary, search `topics`, and the
full transcript. Then show a short chat roll-up. No copy-paste, no third-party
transcription websites, no API keys.

## Where things live
- **SKILL_DIR** = the folder this `SKILL.md` is in (usually `~/.claude/skills/transcribe/`).
- **CLIPS_DIR** = where clip notes are saved. Default: a `clips/` folder in the
  current working directory. If the user has told you a different place (e.g. a
  folder in their Obsidian vault), use that. Create it if missing.

## FIRST-TIME SETUP (only if `SKILL_DIR/.venv` doesn't exist)
The script needs its own Python environment. Tell the user you're doing a one-time
setup, then run (Python 3.10+ required):

macOS / Linux:
```bash
cd "SKILL_DIR" && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```
Windows:
```powershell
cd "SKILL_DIR"; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
```
The first transcription also downloads the Whisper model once (~145 MB for `base`).

**Only ever install into this `.venv`.** Never pip-install these packages into the
user's system Python.

## THE ENGINE COMMAND
Run the bundled script with the venv's Python, passing ONE url or MANY separated by
spaces. Downloads run in parallel; transcription runs through one shared model.
Clean JSON goes to stdout, progress to stderr.

macOS / Linux: `"SKILL_DIR/.venv/bin/python" "SKILL_DIR/transcribe.py" "<URL1>" "<URL2>" ...`
Windows: `"SKILL_DIR\.venv\Scripts\python.exe" "SKILL_DIR\transcribe.py" "<URL1>" "<URL2>" ...`

Optional flags (rarely needed):
- `--model small`: slower but more accurate for noisy or musical audio.
  Default `auto` = `base` on CPU, `large-v3` if an NVIDIA (CUDA) GPU is detected.
- `--device cpu|cuda`: force a device (auto-detected by default).
- `--keep-audio`: keep the downloaded audio file.
- `--frames auto|N|0`: for NO-SPEECH videos only, how many still frames to pull
  (default `auto`, about 1 per 8s, 3–10). `0` disables.

Single-url output:
```json
{ "ok": true, "transcript": "...", "language": "en", "speech_detected": true,
  "transcript_path": "...", "slug": "...",
  "meta": { "title": "...", "uploader": "...", "duration": 47,
            "webpage_url": "...", "extractor": "TikTok", "description": "...",
            "thumbnail_local": "<cover.jpg>", "keyframes_local": [] } }
```
Many-url output is a batch wrapper. `results` is in the SAME order the urls were
passed, and each entry is independent (one failure doesn't sink the rest):
```json
{ "ok": true, "batch": true, "count": 6, "ok_count": 5,
  "results": [ { <same single-clip shape>, "url": "..." }, ... ] }
```

## WORKFLOW
1. **Pair links with notes** (see PAIRING) into an ordered list of `{ url, note }`.
2. **Run the engine** on ALL urls at once. Don't loop per link.
3. **Parse the JSON** and match each result back to its url/note by order.
4. **Write one clip file per successful video** into CLIPS_DIR (see THE CLIP FILE).
5. **Show the chat roll-up** (see ROLL-UP).

> If the user says "just tell me" / "don't save", skip the files and show the
> summary + transcript in chat only.

## PAIRING: links ↔ notes
Users often paste several links with notes around SOME of them, separating videos
with a **blank line**:

1. Find every URL in the message, in order.
2. Split the message into blocks separated by blank lines.
3. Within a block, all non-URL text is that video's note. Keep it **verbatim**.
4. A block that's just a URL has no note. Don't invent one.
5. **Surface ambiguity, never silently guess:** a text-only block with no URL →
   attach it to the nearest video and say so; two URLs sharing one block → attach
   the note to the first and say so.
6. Always reflect the pairing back in the roll-up.

## THE CLIP FILE
- **Path:** `CLIPS_DIR/<YYYY-MM-DD>-<slug>.md` (today's date + the script's `slug`).
  On a name collision append `-2`, `-3`. Never overwrite.
- **Template:**

```markdown
---
type: clip
created: <YYYY-MM-DD>
source: <webpage_url>
platform: <extractor, lowercased>
uploader: "<uploader>"
duration_sec: <duration>
language: <language>
topics: [<2–5 specific lowercase keywords from the content>]
---

# <title>

**Source:** [<uploader> on <platform>](<webpage_url>) · ~<duration>s · captured <YYYY-MM-DD>

## My notes
<the user's note for THIS video, verbatim. Omit the section if there was none.>

## Summary
**TL;DR:** one or two sentences on what the clip actually says.

**Key points**
- the substantive beats, in order; keep the creator's claims as claims and flag dubious ones

**Worth flagging** *(only if relevant)*: links, products, prices, dates, steps, or anything that looked off.

## Transcript
<the complete transcript, never truncated>
```

`topics` is what makes the folder searchable later. Use real, specific keywords,
not filler.

## ROLL-UP (chat, after writing files)
> **Transcribed N, saved N to `clips/`** (or "5 done, 1 was private")
>
> **1. [Title] (@uploader, ~Ns):** one-line TL;DR. _📝 your note attached_
> **2. ...**

Mark which clips had a note attached so a wrong pairing is obvious. Name failures
plainly ("#4 was private, couldn't pull it"). Offer: "Say a number for the full
breakdown, or 'all' for every transcript."

## SILENT / NO-SPEECH VIDEOS
If `speech_detected` is false, the video's message is usually **on-screen text**.
The engine then pulls still frames into `meta.keyframes_local`:
1. **Read every frame image.** Copy any on-screen words verbatim into the Summary
   under **"On-screen text"**, and describe what the stills show.
2. Copy the frames to `CLIPS_DIR/_attachments/<date>-<slug>-01.jpg`, `-02`, … and
   embed them under a `## Stills` section with `![](_attachments/...)`.
3. Note in `## Transcript` that there was no spoken audio.
If there are no frames, summarize from the video's `description` and `title`.

## PHOTO / SLIDESHOW POSTS (TikTok `/photo/` links)
The engine retries these as video to grab the audio track and cover image
(`meta.was_photo_post: true`). If there's narration, treat it like a normal clip.
If not, the content is on the slides. Download them with gallery-dl (installed in
the venv), read each image, and summarize from them:
```
"<venv python>" -m gallery_dl -D "<CLIPS_DIR>/_attachments" -f "{id}_{num:>02}.{extension}" "<photo-url>"
```

## FAILURE HANDLING
- **`ok:false`, stage `download`:** private, removed, region-locked or a bad URL.
  Say so; write no file. If many sites fail, yt-dlp is probably stale: upgrade it
  **in the venv** (`<venv python> -m pip install -U yt-dlp`).
- **`ok:false`, stage `transcribe`:** usually the wrong Python. Make sure you used the
  venv interpreter, then reinstall requirements into the venv.
- **Needs ffmpeg:** `imageio-ffmpeg` ships a static ffmpeg and is used automatically.

## NOTES
- Free and local. The only network use is fetching the video and the one-time model download.
- Have an NVIDIA GPU? The script auto-detects CUDA and uses the bigger, more accurate
  `large-v3` model. Everyone else gets `base` on CPU, which is fine for most clips.
- Only transcribe videos you're allowed to download, and respect each site's terms.

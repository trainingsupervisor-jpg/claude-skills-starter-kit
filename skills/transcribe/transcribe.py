#!/usr/bin/env python3
"""
transcribe.py - download a video's audio from (almost) any URL and transcribe it.

Used by the /transcribe Claude Code skill. Accepts ONE or MANY URLs.

Single URL  -> prints one JSON object   {ok, transcript, meta, ...}
Many URLs   -> prints one JSON wrapper  {ok, batch:true, count, results:[...]}

Progress goes to stderr so it never pollutes the JSON on stdout. Each result is
also written to transcript.txt + meta.json inside a per-clip work folder so it
can be saved as notes.

Engine:  yt-dlp (fetch audio + metadata)  ->  faster-whisper (speech-to-text)

Batch strategy (the whole point of multi-URL support):
  Phase 1 - download every clip's audio IN PARALLEL (network-bound, safe).
  Phase 2 - load the Whisper model ONCE and transcribe each clip serially
            through it. On CPU, running multiple models at once only thrashes
            the cores; one shared model is both faster and lighter.

No system ffmpeg required: yt-dlp grabs the native audio stream and
faster-whisper decodes it via PyAV. A pip-installed static ffmpeg
(imageio-ffmpeg) is used only as a fallback if a source needs remuxing.

Silent clips: if a video has NO detectable speech (and isn't a photo post),
a small <=720p copy is fetched and ffmpeg pulls evenly-spaced still frames
(returned as meta.keyframes_local) so on-screen text / visuals stay
referenceable. Spoken clips never trigger this second download.

Device: CPU + int8 by default. If a CUDA GPU is present it auto-switches to
float16 and (unless --model is set) bumps the default model to large-v3.
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

MAX_PARALLEL_DOWNLOADS = 4


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def emit(obj):
    """Emit the single machine-readable JSON result to stdout."""
    print(json.dumps(obj, ensure_ascii=False))


def slugify(text, maxlen=60):
    text = re.sub(r"[^\w\s-]", "", (text or "").lower()).strip()
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:maxlen].strip("-") or "clip"


def pick_device(requested):
    """Return (device, compute_type). 'auto' detects CUDA, else CPU."""
    if requested and requested != "auto":
        return requested, ("float16" if requested == "cuda" else "int8")
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:
        pass
    return "cpu", "int8"


def find_ffmpeg():
    """System ffmpeg if on PATH (return None so yt-dlp finds it), else a
    pip-installed static binary, else None."""
    if shutil.which("ffmpeg"):
        return None
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".image")

# Format selectors, tried in order, until one produces a file that REALLY has
# an audio track. The first entry is the fast path and handles almost every
# site; the rest exist because TikTok sometimes serves an H.265 ("bytevc1")
# variant whose METADATA advertises an AAC track but which is delivered with no
# audio stream at all. faster-whisper then dies deep inside PyAV with the
# useless message "tuple index out of range". Metadata can't be trusted here,
# so the actual file gets probed and we step down the ladder.
FORMAT_LADDER = (
    "bestaudio/best",
    "bestaudio[vcodec=none]/b[vcodec^=h264]/b[vcodec^=avc1]/b[ext=mp4]",
    "download",   # TikTok's own watermarked muxed mp4; absent elsewhere
    "best",
)


def has_audio_stream(path):
    """True if the file really carries an audio stream.

    PyAV ships with faster-whisper, so this costs no new dependency and asks
    exactly the question Whisper is about to ask. Unprobeable files return True
    (fail open) so an exotic-but-fine format never triggers a pointless
    re-download."""
    if not path or not os.path.exists(path):
        return False
    try:
        import av

        with av.open(path) as container:
            return len(container.streams.audio) > 0
    except Exception:
        return True


def download_audio(url, workdir):
    import re as _re

    import yt_dlp

    def _run(u, fmt, outdir):
        ydl_opts = {
            "format": fmt,
            "outtmpl": os.path.join(outdir, "%(id)s.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "writethumbnail": True,  # grab the cover image (slide for photo posts)
            "retries": 3,
            "remote_components": ["ejs:github"],  # YouTube JS-challenge solver script
        }
        ff = find_ffmpeg()
        if ff:
            ydl_opts["ffmpeg_location"] = ff
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(u, download=True)

    def _attempt(u, fmt, outdir):
        """One download into its own folder -> (audio_path, thumb_path, info)."""
        os.makedirs(outdir, exist_ok=True)
        info = _run(u, fmt, outdir)
        # ytsearch / playlist guards: unwrap to the first concrete entry
        if info.get("entries"):
            info = info["entries"][0]

        all_files = glob.glob(os.path.join(outdir, "*"))
        audio_path = None
        reqs = info.get("requested_downloads") or []
        if reqs and reqs[0].get("filepath"):
            audio_path = reqs[0]["filepath"]
        if not audio_path or not os.path.exists(audio_path):
            cands = [f for f in all_files
                     if not f.lower().endswith((".json",) + IMAGE_EXTS)]
            cands.sort(key=lambda f: os.path.getsize(f), reverse=True)
            audio_path = cands[0] if cands else None

        thumbs = [f for f in all_files if f.lower().endswith(IMAGE_EXTS)]
        thumbs.sort(key=lambda f: os.path.getsize(f), reverse=True)
        return audio_path, (thumbs[0] if thumbs else None), info

    was_photo = False
    target = url
    audio_path = thumb_path = info = None
    last_error = None
    found = False

    for i, fmt in enumerate(FORMAT_LADDER):
        outdir = os.path.join(workdir, "src%d" % i)
        try:
            audio_path, thumb_path, info = _attempt(target, fmt, outdir)
        except Exception as e:
            # TikTok photo / slideshow posts resolve to /photo/ URLs the video
            # extractor rejects ("Unsupported URL"); the same ID works under
            # /video/, which still carries the post's audio track.
            m = _re.search(r"https?://\S*?/photo/\S*", str(e))
            if m and not was_photo:
                was_photo = True
                target = m.group(0).replace("/photo/", "/video/")
                try:
                    audio_path, thumb_path, info = _attempt(target, fmt, outdir)
                except Exception as e2:
                    last_error = e2
                    continue
            else:
                last_error = e
                continue
        if audio_path and has_audio_stream(audio_path):
            found = True
            break
        log("   %r gave a file with no audio track - trying the next format" % fmt)

    if not found:
        if info is None:
            raise last_error or RuntimeError("download produced nothing")
        raise RuntimeError(
            "no downloadable audio track (tried %s)" % ", ".join(repr(f) for f in FORMAT_LADDER))

    meta = {
        "title": info.get("title"),
        "uploader": info.get("uploader") or info.get("channel") or info.get("uploader_id"),
        "duration": info.get("duration"),
        "webpage_url": info.get("webpage_url") or url,
        "description": info.get("description"),
        "extractor": info.get("extractor_key"),
        "upload_date": info.get("upload_date"),
        "was_photo_post": was_photo,
        "thumbnail_local": thumb_path,
    }
    return audio_path, meta


def ffmpeg_exe():
    """A concrete ffmpeg binary for direct frame extraction: system ffmpeg if
    on PATH, else the pip-installed static one (imageio-ffmpeg), else None."""
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def keyframe_count(duration, frames_arg):
    """How many stills to pull. 'auto' ~= 1 frame / 8s, clamped to 3..10.
    An explicit integer (incl. 0 to disable) overrides the auto formula."""
    if frames_arg not in (None, "auto"):
        try:
            return max(0, int(frames_arg))
        except (TypeError, ValueError):
            pass
    if not duration or duration <= 0:
        return 5
    return max(3, min(10, round(duration / 8)))


def download_video_lowres(url, workdir):
    """Fetch a small (<=720p) copy of the video purely so we can pull still
    frames from it. Returns the local path or None. Only used for no-speech
    clips, so the common (spoken) path never pays this extra download."""
    import yt_dlp

    ydl_opts = {
        "format": "bv*[height<=720]/b[height<=720]/b",
        "outtmpl": os.path.join(workdir, "vid_%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "retries": 3,
        "remote_components": ["ejs:github"],  # YouTube JS-challenge solver script
    }
    ff = find_ffmpeg()
    if ff:
        ydl_opts["ffmpeg_location"] = ff
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
    if info.get("entries"):
        info = info["entries"][0]
    reqs = info.get("requested_downloads") or []
    if reqs and reqs[0].get("filepath") and os.path.exists(reqs[0]["filepath"]):
        return reqs[0]["filepath"]
    vids = [f for f in glob.glob(os.path.join(workdir, "vid_*"))
            if not f.lower().endswith((".json",) + IMAGE_EXTS)]
    vids.sort(key=lambda f: os.path.getsize(f), reverse=True)
    return vids[0] if vids else None


def extract_keyframes(video_path, workdir, duration, n):
    """Pull n evenly-spaced JPG stills from video_path via ffmpeg. Returns the
    list of frame paths actually produced (<= n; individual failures skipped)."""
    ff = ffmpeg_exe()
    if not ff or not video_path or not os.path.exists(video_path) or n <= 0:
        return []
    dur = duration if (duration and duration > 0) else None
    frames = []
    for i in range(n):
        ts = (dur * (i + 0.5) / n) if dur else (i * 2.0)  # segment midpoints
        out = os.path.join(workdir, f"frame_{i + 1:02d}.jpg")
        cmd = [ff, "-y", "-ss", f"{ts:.2f}", "-i", video_path,
               "-frames:v", "1", "-q:v", "3", out]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=90, check=False)
        except Exception:
            continue
        if os.path.exists(out) and os.path.getsize(out) > 0:
            frames.append(out)
    return frames


def load_model(model_size, device, compute_type):
    from faster_whisper import WhisperModel

    return WhisperModel(model_size, device=device, compute_type=compute_type)


def transcribe_audio(model, audio_path):
    # faster-whisper's VAD filter (Silero) can raise "tuple index out of range"
    # on some audio (most often longer / montage-style clips). Run with VAD first
    # for cleaner output, then fall back to no-VAD so one clip can't sink the run.
    def _run(vad):
        segments, info = model.transcribe(audio_path, vad_filter=vad, beam_size=5)
        parts = [seg.text.strip() for seg in segments]
        text = " ".join(p for p in parts if p).strip()
        return text, info.language, info.language_probability

    try:
        return _run(True)
    except Exception:
        return _run(False)


def write_artifacts(sub, meta, text, lang, prob, model_size, device, slug):
    txt_path = os.path.join(sub, "transcript.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(text or "")
    meta_path = os.path.join(sub, "meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(
            {**meta, "language": lang, "language_probability": prob,
             "model": model_size, "device": device, "slug": slug},
            f, ensure_ascii=False, indent=2,
        )
    return txt_path, meta_path


def main():
    # Windows consoles default to cp1252; force UTF-8 so emoji / non-English
    # transcripts don't crash print() before we emit the JSON.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="Transcribe one or many video URLs (yt-dlp + faster-whisper).")
    ap.add_argument("urls", nargs="+", help="one or more video URLs")
    ap.add_argument("--model", default=os.environ.get("TRANSCRIBE_MODEL", "auto"),
                    help="auto (default), base, small, medium, large-v3, ...")
    ap.add_argument("--device", default=os.environ.get("TRANSCRIBE_DEVICE", "auto"),
                    help="auto (default), cpu, cuda")
    ap.add_argument("--keep-audio", action="store_true")
    ap.add_argument("--frames", default=os.environ.get("TRANSCRIBE_FRAMES", "auto"),
                    help="stills to pull from NO-SPEECH videos: auto (~1/8s, 3-10), an int, or 0 to disable")
    ap.add_argument("--workdir", default=None)
    args = ap.parse_args()
    urls = args.urls

    base = args.workdir or tempfile.mkdtemp(prefix="transcribe_")
    os.makedirs(base, exist_ok=True)

    device, compute_type = pick_device(args.device)
    model_size = args.model
    if model_size == "auto":
        model_size = "large-v3" if device == "cuda" else "base"

    # ---- Phase 1: parallel downloads -------------------------------------
    log(f"[1/2] Fetching audio for {len(urls)} item(s)...")

    def dl_task(url):
        sub = tempfile.mkdtemp(prefix="clip_", dir=base)
        try:
            audio_path, meta = download_audio(url, sub)
            if not audio_path:
                return {"ok": False, "stage": "download", "error": "no audio produced", "workdir": sub}
            return {"ok": True, "audio_path": audio_path, "meta": meta, "workdir": sub}
        except Exception as e:
            return {"ok": False, "stage": "download", "error": str(e), "workdir": sub}

    dl = {}
    with ThreadPoolExecutor(max_workers=min(MAX_PARALLEL_DOWNLOADS, len(urls))) as ex:
        futs = {ex.submit(dl_task, u): i for i, u in enumerate(urls)}
        for fut in as_completed(futs):
            dl[futs[fut]] = fut.result()

    # ---- Phase 2: one shared model, serial transcription -----------------
    model = None
    if any(d.get("ok") for d in dl.values()):
        log(f"[2/2] Transcribing (model={model_size}, device={device})...")
        model = load_model(model_size, device, compute_type)

    results = []
    for i, u in enumerate(urls):  # preserve the order the user gave them in
        d = dl[i]
        if not d.get("ok"):
            results.append({"ok": False, "url": u, "stage": d.get("stage", "download"),
                            "error": d.get("error")})
            continue
        audio_path, meta, sub = d["audio_path"], d["meta"], d["workdir"]
        try:
            text, lang, prob = transcribe_audio(model, audio_path)
        except Exception as e:
            results.append({"ok": False, "url": u, "stage": "transcribe", "error": str(e), "meta": meta})
            continue
        if not args.keep_audio:
            try:
                os.remove(audio_path)
            except Exception:
                pass
        # No speech on a normal video: the substance is on-screen (text cards,
        # captions, visuals). Pull stills so it stays referenceable. Photo posts
        # are handled separately (slides), so they're excluded here.
        n_frames = keyframe_count(meta.get("duration"), args.frames)
        keyframes = []
        if not text and not meta.get("was_photo_post") and n_frames > 0:
            try:
                log(f"   no speech detected -> pulling {n_frames} still frame(s)")
                vid = download_video_lowres(u, sub)
                keyframes = extract_keyframes(vid, sub, meta.get("duration"), n_frames)
                if vid and os.path.exists(vid):
                    try:
                        os.remove(vid)
                    except Exception:
                        pass
            except Exception as e:
                log(f"   keyframe extraction failed: {e}")
        meta["keyframes_local"] = keyframes
        slug = slugify(meta.get("title"))
        txt_path, meta_path = write_artifacts(sub, meta, text, lang, prob, model_size, device, slug)
        results.append({
            "ok": True, "url": u, "workdir": sub,
            "transcript_path": txt_path, "meta_path": meta_path, "slug": slug,
            "model": model_size, "device": device, "language": lang,
            "language_probability": round(prob or 0, 3), "speech_detected": bool(text),
            "meta": meta, "transcript": text,
        })

    log("Done.")

    if len(results) == 1:
        emit(results[0])
    else:
        ok_count = sum(1 for r in results if r.get("ok"))
        emit({"ok": ok_count > 0, "batch": True, "count": len(results),
              "ok_count": ok_count, "base_workdir": base, "results": results})

    if all(not r.get("ok") for r in results):
        sys.exit(2)


if __name__ == "__main__":
    main()

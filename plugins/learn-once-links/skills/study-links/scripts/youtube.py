#!/usr/bin/env python3
"""Read YouTube videos as text: details, transcript with times, playlist, single pictures.

Needs yt-dlp. The `frame` command also needs ffmpeg. Installs and downloads no programs itself.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from urllib.parse import parse_qs, urlparse

PARAGRAPH = 30  # seconds after which a new paragraph starts at the next sentence end


class Problem(Exception):
    pass


def video_id(url):
    if re.fullmatch(r"[\w-]{11}", url):
        return url
    parts = urlparse(url if "://" in url else f"https://{url}")
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.").removeprefix("music.")
    path = parts.path.strip("/").split("/")
    found = None
    if host == "youtu.be":
        found = path[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if path[0] == "watch":
            found = parse_qs(parts.query).get("v", [""])[0]
        elif path[0] in ("shorts", "live", "embed") and len(path) > 1:
            found = path[1]
        elif path[0] == "playlist":
            raise Problem("This is a playlist. Use `list` to see its videos, then take one video at a time.")
    if not found or not re.fullmatch(r"[\w-]{11}", found):
        raise Problem(f"Not a YouTube video address: {url} (put it in quotes)")
    return found


def seconds(text):
    if not re.fullmatch(r"(\d+:)?(\d+:)?\d+", text):
        raise Problem(f"Not a time: {text} (use 95, 1:35 or 1:02:35)")
    total = 0
    for part in text.split(":"):
        total = total * 60 + int(part)
    return total


def clock(value):
    hours, rest = divmod(int(value), 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60}:{rest % 60:02}"


def yt_dlp(*args):
    program = shutil.which("yt-dlp")
    if not program:
        raise Problem("yt-dlp isn't installed. The user can install it with: uv tool install yt-dlp   (or: pipx install yt-dlp)")
    try:
        done = subprocess.run([program, "--ignore-config", "--no-playlist", *args],
                              capture_output=True, text=True, encoding="utf-8", timeout=100)
    except subprocess.TimeoutExpired:
        raise Problem("YouTube didn't answer in time. Try again later.")
    if done.returncode:
        errors = [line for line in done.stderr.splitlines() if "ERROR" in line] or done.stderr.splitlines()[-1:]
        raise Problem("\n".join(errors) + "\nIf the video plays normally in a browser, yt-dlp may be out of date "
                      "or YouTube may be limiting requests: update it, or try later.")
    return done.stdout


def fetch(url):
    info = json.loads(yt_dlp("-J", "--", f"https://www.youtube.com/watch?v={video_id(url)}"))
    if info.get("live_status") in ("is_live", "is_upcoming"):
        raise Problem("This is a live stream that hasn't finished. Its captions can be read afterwards.")
    return info


def base(lang):
    return re.split(r"[-_]", lang)[0].lower()


def tracks(info):
    """Return (captions written by people, automatic ones in the spoken language, translated ones, spoken language)."""
    manual = [k for k, formats in (info.get("subtitles") or {}).items() if any(f.get("ext") == "json3" for f in formats)]
    machine = list(info.get("automatic_captions") or {})
    originals = [k for k in machine if k.endswith("-orig")]
    spoken = info.get("language") or (originals[0].removesuffix("-orig") if originals else None)
    if not originals and spoken:
        originals = [k for k in machine if base(k) == base(spoken)]
    if not spoken and len(manual) == 1:
        spoken = manual[0]
    return manual, originals, [k for k in machine if k not in originals], spoken


def choose(info, lang=None):
    """Return (kind, track): people's captions first, then automatic, then machine translated if asked for."""
    manual, originals, translated, spoken = tracks(info)
    wanted = lang or spoken
    if not manual and not originals:
        raise Problem("This video has no captions, so there is no text to read.")
    if wanted:
        for kind, names in (("written by people", manual), ("automatic", originals),
                            ("machine translated", translated if lang else [])):
            match = [k for k in names if k.removesuffix("-orig").lower() == wanted.lower()] \
                or [k for k in names if base(k) == base(wanted)]
            if match:
                return kind, match[0]
    raise Problem(f"No captions in {wanted or 'a known spoken language'}. "
                  f"Choose one with --lang: {', '.join(manual + originals)}")


def captions(info, track, kind):
    with tempfile.TemporaryDirectory() as folder:
        source = os.path.join(folder, "info.json")
        with open(source, "w", encoding="utf-8") as f:
            json.dump(info, f)
        yt_dlp("--load-info-json", source, "--skip-download", "--sub-format", "json3",
               "--write-subs" if kind == "written by people" else "--write-auto-subs",
               "--sub-langs", re.escape(track), "-o", os.path.join(folder, "captions"))
        files = [name for name in os.listdir(folder) if name.endswith(".json3")]
        if not files:
            raise Problem("YouTube sent no captions. Try again later.")
        with open(os.path.join(folder, files[0]), encoding="utf-8") as f:
            events = json.load(f).get("events", [])
    lines = []
    for event in events:
        text = " ".join("".join(s.get("utf8", "") for s in event.get("segs") or []).split())
        if text:
            lines.append((event.get("tStartMs", 0) / 1000, text))
    return lines


def chapters(info):
    return [(c["start_time"], c.get("end_time") or info.get("duration") or 0, c.get("title") or "Untitled")
            for c in info.get("chapters") or []]


def heading(info):
    date = info.get("upload_date") or ""
    out = [f"# {info.get('title')}", "",
           f"Channel: {info.get('channel') or info.get('uploader')}",
           f"Published: {date[:4]}-{date[4:6]}-{date[6:]}" if len(date) == 8 else "Published: unknown",
           f"Length: {clock(info.get('duration') or 0)}",
           f"Link: https://youtu.be/{info['id']} (add ?t=SECONDS for a moment)"]
    return out


def show_info(url):
    info = fetch(url)
    out = heading(info)
    manual, originals, _, spoken = tracks(info)
    out.append(f"Spoken language: {spoken or 'unknown'}")
    out.append(f"Captions by people: {', '.join(manual) or 'none'}")
    out.append(f"Automatic captions: {'yes' if originals else 'no'}")
    parts = chapters(info)
    out += ["", "## Chapters", ""] if parts else ["", "No chapters."]
    out += [f"{i}. {clock(start)}-{clock(end)} {title}" for i, (start, end, title) in enumerate(parts, 1)]
    if (info.get("description") or "").strip():
        out += ["", "## Description", "", info["description"].strip()]
    return "\n".join(out)


def show_transcript(url, lang, chapter, start, end):
    info = fetch(url)
    parts = chapters(info)
    if chapter is not None:
        if not 1 <= chapter <= len(parts):
            raise Problem(f"No chapter {chapter}: this video has {len(parts)}. Use `info` to see them, or --from and --to.")
        start, end = parts[chapter - 1][:2]
    start = start or 0
    end = float("inf") if end is None else end
    if start >= end:
        raise Problem("--from must be before --to")
    kind, track = choose(info, lang)
    lines = [(at, text) for at, text in captions(info, track, kind) if start <= at < end]
    if not lines:
        raise Problem("Nothing is said in that part of the video.")
    out = heading(info) + [f"Captions: {track}, {kind}"]
    if start or end != float("inf"):
        out.append(f"Part: {clock(start)}-{clock(min(end, info.get('duration') or end))}")
    current, began, paragraph = None, 0, []

    def flush():
        if paragraph:
            out.extend(["", f"[{clock(began)}] {' '.join(paragraph)}"])
            paragraph.clear()

    for at, text in lines:
        now = next((i for i, part in enumerate(parts) if part[0] <= at < part[1]), current)
        waited = at - began
        if now != current:
            flush()
            current = now
            out.extend(["", f"## {now + 1}. {parts[now][2]}"])
        elif paragraph and (waited >= 2 * PARAGRAPH or waited >= PARAGRAPH and re.search(r"[.?!…][\"')\]]*$", paragraph[-1])):
            flush()
        if not paragraph:
            began = at
        paragraph.append(text)
    flush()
    return "\n".join(out)


def show_list(url):
    parts = urlparse(url if "://" in url else f"https://{url}")
    name = parse_qs(parts.query).get("list", [""])[0]
    if not (parts.hostname or "").endswith("youtube.com") or not re.fullmatch(r"[\w-]+", name):
        raise Problem(f"Not a YouTube playlist address: {url} (put it in quotes)")
    data = json.loads(yt_dlp("--yes-playlist", "--flat-playlist", "-J", "--", f"https://www.youtube.com/playlist?list={name}"))
    videos = [v for v in data.get("entries") or [] if v]
    out = [f"# {data.get('title')}", "", f"{len(videos)} videos, {clock(sum(v.get('duration') or 0 for v in videos))} in all", ""]
    out += [f"{i}. {v.get('title')} ({clock(v['duration']) if v.get('duration') else '?'}) https://youtu.be/{v['id']}"
            for i, v in enumerate(videos, 1)]
    return "\n".join(out)


def save_frames(url, times, folder):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise Problem("ffmpeg isn't installed, so pictures can't be taken from the video. "
                      "The user can install it (Ubuntu: sudo apt install ffmpeg) or send a screenshot.")
    wanted = [seconds(t) for t in times]
    info = fetch(url)
    late = [clock(t) for t in wanted if t >= (info.get("duration") or float("inf"))]
    if late:
        raise Problem(f"The video is only {clock(info['duration'])} long: {', '.join(late)}")
    formats = [f for f in info.get("formats") or []
               if f.get("vcodec") not in (None, "none") and f.get("url") and (f.get("height") or 0) <= 1080]
    if not formats:
        raise Problem("YouTube offered no picture for this video. Updating yt-dlp may help.")
    best = max(formats, key=lambda f: (f.get("height") or 0, f.get("protocol") == "https"))
    folder = os.path.abspath(os.path.expanduser(folder)) if folder else tempfile.mkdtemp(prefix="youtube-")
    os.makedirs(folder, exist_ok=True)
    out = []
    for at in wanted:
        path = os.path.join(folder, f"{info['id']}-{at // 60}m{at % 60:02}s.png")
        try:
            done = subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-y", "-ss", str(at), "-i", best["url"],
                                   "-frames:v", "1", path], capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            raise Problem(f"Taking the picture at {clock(at)} took too long. Try again later.")
        if done.returncode or not os.path.isfile(path):
            reason = done.stderr.strip().splitlines()[-1:] or ["no picture there"]
            raise Problem(f"No picture at {clock(at)}: {reason[0][:200]}")
        out.append(f"{clock(at)}  {path}")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("info", help="title, length, captions, chapters, description").add_argument("url")
    commands.add_parser("list", help="the videos of a playlist").add_argument("url")
    t = commands.add_parser("transcript", help="what is said, with times and chapters")
    t.add_argument("url")
    t.add_argument("--lang", help="caption language, such as es; default: the spoken language")
    t.add_argument("--chapter", type=int, help="only this chapter, numbered as in `info`")
    t.add_argument("--from", dest="start", help="start time, such as 4:30")
    t.add_argument("--to", dest="end", help="end time")
    t.add_argument("-o", "--output", help="write to this file instead of the screen")
    f = commands.add_parser("frame", help="save the picture at one or more moments")
    f.add_argument("url")
    f.add_argument("times", nargs="+", metavar="TIME")
    f.add_argument("-d", "--dir", help="folder for the pictures; default: a new temporary one")
    a = parser.parse_args()
    try:
        if a.command == "info":
            print(show_info(a.url))
        elif a.command == "list":
            print(show_list(a.url))
        elif a.command == "frame":
            print(save_frames(a.url, a.times, a.dir))
        else:
            if a.chapter is not None and (a.start or a.end):
                raise Problem("Use --chapter or --from/--to, not both")
            text = show_transcript(a.url, a.lang, a.chapter,
                                   a.start and seconds(a.start), a.end and seconds(a.end))
            if a.output:
                with open(os.path.expanduser(a.output), "w", encoding="utf-8") as out:
                    out.write(text + "\n")
                print(f"Wrote {len(text.split())} words to {a.output}")
            else:
                print(text)
    except (Problem, OSError, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

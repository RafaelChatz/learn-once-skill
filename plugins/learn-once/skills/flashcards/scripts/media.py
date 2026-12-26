#!/usr/bin/env python3
"""Read a video or sound file that is saved on this computer: what is said, and pictures of the screen.

`speech` needs whisper-ctranslate2 or whisper, `frame` needs ffmpeg. Installs no programs itself. The file stays on this computer.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path


class Problem(Exception):
    pass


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


def run(names, install, args, timeout, instead=""):
    program = next((p for p in map(shutil.which, names) if p), None)
    if not program:
        raise Problem(f"{names[0]} isn't installed. The user can install it with: {install}   {instead}")
    try:
        return subprocess.run([program, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Problem(f"{names[0]} took too long. Try again later, or a shorter part.")


def new_folder(folder):
    path = Path(folder).expanduser().absolute() if folder else Path(tempfile.mkdtemp(prefix="media-"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def existing(file):
    path = Path(file).expanduser()
    if not path.is_file():
        raise Problem(f"No such file: {file}")
    return path.absolute()


def show_speech(file, lang, model):
    path = existing(file)
    with tempfile.TemporaryDirectory() as folder:
        words = [str(path), "--model", model, "--output_format", "json", "--output_dir", folder, *(["--language", lang] if lang else [])]
        for device in ([], ["--device", "cpu"]):  # a graphics card without its libraries makes the first try fail
            done = run(["whisper-ctranslate2", "whisper"], "uv tool install whisper-ctranslate2", words + device, 290,
                       "Without it: `frame` shows what is on the screen, and the user can say what was explained.")
            if files := list(Path(folder).glob("*.json")):  # whisper-ctranslate2 ends with 0 even when it failed
                break
        if not files:
            raise Problem(f"The speech couldn't be read: {(done.stderr.strip().splitlines() or ['no reason given'])[-1][:300]}")
        data = json.loads(files[0].read_text(encoding="utf-8"))
    lines = [(s["start"], " ".join(s["text"].split())) for s in data.get("segments") or [] if s["text"].strip()]
    if not lines:
        raise Problem("Nobody speaks in this video. Look at it with `frame`.")
    return "\n".join([f"# What is said in {path.name}", "", f"Language: {data.get('language', 'unknown')}. Written down by a program, so names, terms and numbers can be wrong.", "",
                      *(f"[{clock(at)}] {text}" for at, text in lines)])


def save_frames(file, times, folder):
    path, folder, out = existing(file), new_folder(folder), []
    for at in map(seconds, times):
        target = folder / f"{path.stem}-{at // 60}m{at % 60:02}s.png"
        done = run(["ffmpeg"], "sudo apt install ffmpeg   (Ubuntu)", ["-v", "error", "-nostdin", "-y", "-ss", str(at), "-i", str(path), "-frames:v", "1", str(target)], 90)
        if done.returncode or not target.is_file():
            raise Problem(f"No picture at {clock(at)}: {(done.stderr.strip().splitlines() or ['is the video that long?'])[-1][:200]}")
        out.append(f"{clock(at)}  {target}")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("speech", help="write down what is said in a video or sound file")
    p.add_argument("file")
    p.add_argument("--lang", help="such as en or el; default: found out by itself")
    p.add_argument("--model", default="small", help="tiny, base, small, medium: bigger is slower and better (default: small)")
    p.add_argument("-o", "--output", help="write to this file instead of the screen")
    p = commands.add_parser("frame", help="save the picture at one or more moments of a video")
    p.add_argument("file")
    p.add_argument("times", nargs="+", metavar="TIME")
    p.add_argument("-d", "--dir", help="folder for the pictures")
    a = parser.parse_args()
    try:
        if a.command == "frame":
            print(save_frames(a.file, a.times, a.dir))
            return 0
        text = show_speech(a.file, a.lang, a.model)
        if a.output:
            Path(a.output).expanduser().write_text(text + "\n", encoding="utf-8")
            print(f"Wrote {len(text.split())} words to {a.output}")
        else:
            print(text)
    except (Problem, OSError, ValueError, KeyError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

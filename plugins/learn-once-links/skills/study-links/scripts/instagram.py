#!/usr/bin/env python3
"""Read Instagram posts without logging in: caption, pictures, video. List the newest posts of a public account.

`post` needs yt-dlp, `account` needs instaloader. Installs and downloads no programs itself, and never uses the user's account.
"""
import argparse, datetime, ipaddress, json, os, re, shutil, socket, subprocess, sys, tempfile, urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.dont_write_bytecode = True  # keeps the skill's folder clean
sys.path.insert(0, str(Path(__file__).resolve().parent))
from youtube import Problem, clock

HOST = "www.instagram.com"
OTHER_WAY = "Without it: the user can paste the caption and send screenshots, or save the video and give the file."
POST_KINDS = ("p", "reel", "reels", "tv")


def reachable():
    """Many people block social media on purpose. Say so, and never go around it."""
    try:
        found = {ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(HOST, 443, proto=socket.IPPROTO_TCP)}
    except OSError:
        raise Problem(f"Instagram can't be found: no internet, or it is blocked on this computer or network. {OTHER_WAY}")
    if all(a.is_unspecified or a.is_loopback for a in found):
        raise Problem(f"Instagram is blocked on this computer (hosts file or DNS filter). Only the user can decide to change that. {OTHER_WAY}")


def link(url):
    """('post', code) or ('account', name)"""
    parts = urlparse(url if "://" in url else f"https://{url}")
    host = re.sub(r"^(www|m)\.", "", parts.hostname or "")
    path = [p for p in parts.path.split("/") if p]
    if host not in ("instagram.com", "instagr.am") or not path:
        raise Problem(f"Not an Instagram address: {url} (put it in quotes)")
    if path[0] in ("share", "s"):
        raise Problem("This is a short share link. The user can open it and copy the address of the post itself.")
    for n, part in enumerate(path[:2]):
        if part in POST_KINDS and len(path) > n + 1 and re.fullmatch(r"[\w-]+", path[n + 1]):
            return "post", path[n + 1]
    if path[0] == "stories":
        raise Problem("Stories can only be seen when logged in. The user can send screenshots.")
    if path[0] in (*POST_KINDS, "explore", "accounts", "direct") or not re.fullmatch(r"[\w.]{1,30}", path[0]):
        raise Problem(f"Not a post or an account: {url}")
    return "account", path[0].lower()


def run(names, install, args, timeout, instead=""):
    program = next((p for p in map(shutil.which, names) if p), None)
    if not program:
        raise Problem(f"{names[0]} isn't installed. The user can install it with: {install}   {instead}")
    try:
        return subprocess.run([program, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Problem(f"{names[0]} took too long. Try again later, or a shorter part.")


def yt_dlp(*args):
    reachable()
    done = run(["yt-dlp"], 'uv tool install "yt-dlp[default,curl-cffi]"', ["--ignore-config", *args], 280, OTHER_WAY)
    if done.returncode:
        lines = done.stderr.splitlines()
        reason = ([x for x in lines if "ERROR" in x] or lines[-1:] or ["no reason given"])[0].split("; please report")[0]
        raise Problem(f"Instagram didn't give this post: {reason[:300]}\nIt may be private, deleted, or Instagram limits requests: stop, and don't try again right away. {OTHER_WAY}")
    return done.stdout


def picture(url, path):
    host = urlparse(url).hostname or ""
    if not url.startswith("https://") or not host.endswith((".cdninstagram.com", ".fbcdn.net")):
        raise Problem("The picture isn't on Instagram's own servers, so it wasn't fetched.")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        path.write_bytes(r.read(30_000_000))


def new_folder(folder):
    path = Path(folder).expanduser().absolute() if folder else Path(tempfile.mkdtemp(prefix="instagram-"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def date(stamp):
    return datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date().isoformat() if stamp else "unknown"


def show_post(url, folder, video):
    kind, code = link(url)
    if kind != "post":
        raise Problem("This is an account, not a post. Use `account`.")
    address = f"https://{HOST}/p/{code}/"
    info = json.loads(yt_dlp("-J", "--ignore-no-formats-error", "--", address))
    parts = [p for p in info.get("entries") or [info] if p]
    folder = new_folder(folder)
    text = [f"# Instagram post by {info.get('channel') or info.get('uploader') or 'unknown'}", "", f"Link: {address}",
            f"Published: {date(info.get('timestamp') or parts[0].get('timestamp'))}", "", "## Caption", "",
            (info.get("description") or parts[0].get("description") or "(no caption)").strip()]
    seen, films, missing = [], [], []
    for n, part in enumerate(parts, 1):
        if part.get("formats") or part.get("url"):
            films.append(f"{n}" + (f" ({clock(part['duration'])})" if part.get("duration") else ""))
            continue
        best = max((t for t in part.get("thumbnails") or [] if t.get("url")), key=lambda t: t.get("width") or 0, default=None)
        try:
            if not best:
                raise Problem("no address")
            picture(best["url"], target := folder / f"{code}-{n:02}.jpg")
            seen.append(str(target))
        except (Problem, OSError) as e:
            missing.append(f"{n} ({e})")
    (folder / f"{code}.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    out = text + ["", f"Saved: {folder / f'{code}.md'}"]
    if seen:
        out += ["", "Pictures (the text is often in them, so look at each one):", *seen]
    if missing:
        out += ["", f"Pictures that couldn't be fetched: {', '.join(missing)}"]
    if films and video:
        yt_dlp("-f", "b/bv*+ba/bv*", "--no-overwrites", "-o", str(folder / f"{code}-%(playlist_index|1)s.%(ext)s"), "--", address)
        out += ["", "Videos:", *(str(f) for f in sorted(folder.glob(f"{code}-*")) if f.suffix not in (".jpg", ".md"))]
    elif films:
        out += ["", f"Video: part {', '.join(films)}. What is said and shown isn't in the caption: add --video, then use `speech` and `frame` of media.py."]
    return "\n".join(out)


def show_account(url, count):
    kind, name = link(url if "/" in url else f"{HOST}/{url.lstrip('@')}")
    if kind != "account":
        raise Problem("This is a post, not an account. Use `post`.")
    reachable()
    with tempfile.TemporaryDirectory() as folder:
        done = run(["instaloader"], "uv tool install instaloader",
                   ["--no-pictures", "--no-videos", "--no-video-thumbnails", "--no-profile-pic", "--no-captions", "--no-compress-json", "--no-resume",
                    "--count", str(count), "--max-connection-attempts", "1", "--abort-on", "400,401,403,429",
                    "--dirname-pattern", folder, "--filename-pattern", "{shortcode}", "--", name], 280, "Without it: the user can send the links of the posts they want.")
        posts = []
        for file in Path(folder).glob("*.json"):
            data = json.loads(file.read_text(encoding="utf-8"))
            if (data.get("instaloader") or {}).get("node_type") == "Post":
                posts.append(data["node"])
    if not posts:
        reason = (done.stderr.strip() or done.stdout.strip() or "no posts found").splitlines()[-1]
        raise Problem(f"Instagram didn't show the posts of {name}: {reason[:300]}\nIt may be private, or Instagram limits requests: stop, and don't try again right away. "
                      "The user can send the links of the posts they want.")
    stamp = lambda p: p.get("date") or p.get("taken_at_timestamp") or 0
    posts.sort(key=stamp, reverse=True)
    out = [f"# {name}: {len(posts)} posts", "", "Dates are UTC. An older post among them is pinned by the account." if len(posts) > 1 else ""]
    for n, p in enumerate(posts, 1):
        edges = (p.get("edge_media_to_caption") or {}).get("edges") or []
        caption = edges[0]["node"]["text"] if edges else p.get("caption") or ""
        what = {"GraphVideo": "video", "GraphSidecar": "several pictures"}.get(p.get("__typename"), "picture")
        out += [f"{n}. {date(stamp(p))}, {what}, https://{HOST}/p/{p.get('shortcode') or p.get('code')}/", "   " + (" ".join(caption.split())[:300] or "(no caption)")]
    if done.returncode:
        out += ["", "Instagram stopped before the end, so there may be more. Don't try again right away."]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("post", help="caption and pictures of a post or reel")
    p.add_argument("url")
    p.add_argument("--video", action="store_true", help="save the video too, for media.py")
    p.add_argument("-d", "--dir", help="folder for the files; default: a new temporary one")
    p = commands.add_parser("account", help="the newest posts of a public account")
    p.add_argument("url")
    p.add_argument("--count", type=int, default=12, choices=range(1, 51), metavar="1-50", help="default: 12")
    a = parser.parse_args()
    try:
        if a.command == "post":
            print(show_post(a.url, a.dir, a.video))
        else:
            print(show_account(a.url, a.count))
    except (Problem, OSError, ValueError, KeyError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

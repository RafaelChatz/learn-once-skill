#!/usr/bin/env python3
"""Take pictures of tutorials in the installed Anytype app, in a new offline account on a hidden screen.

It also presses the buttons of the permission window, as a user would. The app has no internet, an empty
home folder, and can't see the user's Anytype. Linux with apt, bwrap and uv only; about a minute.
    python3 tests/look_in_anytype.py PAGE.md ...      pictures: /tmp/anytype-look/shots/
"""
import asyncio, base64, json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

S = Path("/tmp/anytype-look")
APP = "/opt/Anytype/anytype"
BRAIN = os.environ.get("BRAIN_SCRIPT", str(Path(__file__).resolve().parents[1] / "plugins/learn-once/skills/second-brain/scripts/brain.py"))


def outside(pages):
    for name in ("home", "shots", "pages"):
        shutil.rmtree(S / name, ignore_errors=True)
        (S / name).mkdir(parents=True)
    (S / "deb").mkdir(exist_ok=True)
    (S / "rt").mkdir(mode=0o700, exist_ok=True)
    if not (S / "deb/x/usr/bin/Xvfb").exists():
        subprocess.run("apt-get download -qq xvfb libxfont2 && for d in *.deb; do dpkg-deb -x $d x; done", shell=True, check=True, cwd=S / "deb")
    if not (S / "venv/bin/python").exists():
        subprocess.run(["uv", "venv", "-q", S / "venv"], check=True)
        subprocess.run(["uv", "pip", "install", "-q", "--python", S / "venv/bin/python", "websockets"], check=True)
    shutil.copy(BRAIN, S / "brain.py")
    shutil.copy(__file__, S / "look.py")
    for i, page in enumerate(pages):
        shutil.copy(page, S / f"pages/{i:02}.md")
    command = ["timeout", "110", "bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc"]
    for hidden in ("/home", "/root", "/run", "/tmp"):
        command += ["--tmpfs", hidden]
    command += ["--bind", S, S, "--unshare-net", "--unshare-pid", "--die-with-parent", "--chdir", S]
    for k, v in {"HOME": S / "home", "XDG_CONFIG_HOME": S / "home/.config", "XDG_DATA_HOME": S / "home/.local/share", "XDG_RUNTIME_DIR": S / "rt", "DISPLAY": ":99"}.items():
        command += ["--setenv", k, v]
    for k in ("WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "XAUTHORITY"):
        command += ["--unsetenv", k]
    return subprocess.run([str(c) for c in command + [S / "venv/bin/python", S / "look.py", "--inside"]]).returncode


class Window:
    """One window of the app, through its debugging port."""
    def __init__(self, socket):
        self.socket, self.count = socket, 0

    async def send(self, method, **params):
        self.count += 1
        await self.socket.send(json.dumps({"id": self.count, "method": method, "params": params}))
        while True:
            reply = json.loads(await asyncio.wait_for(self.socket.recv(), 20))
            if reply.get("id") == self.count:
                return reply.get("result", {})

    async def js(self, code):
        return (await self.send("Runtime.evaluate", expression=code, returnByValue=True)).get("result", {}).get("value")

    async def where(self, text):
        return await self.js("(()=>{const e=[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&(e.innerText||'').trim()===%s).pop();"
                             "if(!e)return null;const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()" % json.dumps(text))

    async def tap(self, x, y):
        await self.send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
        for kind in ("mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)
        await asyncio.sleep(0.8)

    async def click(self, *texts, wait=10):
        """Press the first of these texts that is on the screen."""
        for _ in range(wait * 2):
            for text in texts:
                if place := await self.where(text):
                    await self.tap(*place)
                    return text
            await asyncio.sleep(0.5)
        return None

    async def open(self, name):
        for _ in range(8):  # the first click is sometimes ignored
            await self.click(name, wait=4)
            await asyncio.sleep(1)
            if (await self.js("document.title") or "").startswith(name):
                await asyncio.sleep(2.5)
                return
        print("Couldn't open", name)

    async def picture(self, name):
        data = (await self.send("Page.captureScreenshot", format="png"))["data"]
        (S / f"shots/{name}.png").write_bytes(base64.b64decode(data))


def windows():
    try:
        return [w for w in json.load(urllib.request.urlopen("http://127.0.0.1:9333/json")) if w["type"] == "page"]
    except OSError:
        return []


async def open_window(wanted):
    import websockets
    for _ in range(80):
        if found := [w for w in windows() if wanted in w["url"]]:
            return Window(await websockets.connect(found[0]["webSocketDebuggerUrl"], max_size=None))
        await asyncio.sleep(0.5)
    raise SystemExit(f"Anytype's window didn't open: {wanted}")


def brain(*words):
    done = subprocess.run(["/usr/bin/python3", S / "brain.py", *words], capture_output=True, text=True)
    print("$", *words, "\n" + done.stdout + done.stderr)
    return done.stdout


async def inside():
    log = open(S / "app.log", "w")
    os.makedirs("/tmp/.X11-unix", mode=0o1777, exist_ok=True)
    subprocess.Popen([S / "deb/x/usr/bin/Xvfb", ":99", "-screen", "0", "1400x1700x24", "-nolisten", "tcp", "-extension", "GLX"], stdout=log, stderr=log,
                     env={**os.environ, "LD_LIBRARY_PATH": str(S / "deb/x/usr/lib/x86_64-linux-gnu")})
    await asyncio.sleep(1)
    subprocess.Popen([APP, "--no-sandbox", "--disable-gpu", "--remote-debugging-port=9333", "--remote-allow-origins=*"], stdout=log, stderr=log)
    main = await open_window("index.html")
    await asyncio.sleep(4)
    for _ in range(8):  # the first clicks can come too early
        await main.click("I am new here", wait=1)
        await asyncio.sleep(1.5)
        if await main.where("Just me"):
            break
    await main.click("Just me")
    await main.click("Continue")
    for _ in range(12):
        await asyncio.sleep(1.5)
        if not await main.click("Continue", "Skip", "Next", "Start", "Got it", "Later", wait=1) and "main" in (await main.js("location.hash") or ""):
            break
    brain("connect")
    ask = await open_window("linkApproval")
    await ask.click("Get Started")
    await ask.js("(()=>{const s=document.querySelector('select');s.value=[...s.options].find(o=>/write/i.test(o.text)).value;"
                 "s.dispatchEvent(new Event('change',{bubbles:true}))})()")
    await ask.picture("permission")
    await ask.click("Allow")
    await asyncio.sleep(1.5)
    code = re.search(r"\d\s*\d\s*\d\s*\d", await ask.js("document.body.innerText"))
    brain("connect", re.sub(r"\s", "", code[0]))
    brain("use", "anytype")
    titles = [re.search(r"New page: (.+)", brain("save", str(p), "--apply")) for p in sorted((S / "pages").iterdir())]
    await main.send("Emulation.setDeviceMetricsOverride", width=1200, height=1600, deviceScaleFactor=1, mobile=False)
    await main.open("Tutorials")
    await main.picture("tutorials")
    for n, title in enumerate([t[1] for t in titles if t], 1):
        await main.open("Tutorials")
        await main.open(title)
        await main.picture(f"page{n}")
        place = await main.js("(()=>{const e=document.querySelector('.textToggle .markerToggle');if(!e)return null;e.scrollIntoView({block:'center'});"
                              "const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        if place:
            await main.tap(*place)
        await main.js("[...document.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+100&&/auto|scroll/.test(getComputedStyle(e).overflowY)).forEach(e=>e.scrollTop=e.scrollHeight)")
        await asyncio.sleep(1)
        await main.picture(f"page{n} (end)")
    print("Pictures:", *sorted(p.name for p in (S / "shots").iterdir()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--inside"]:
        asyncio.run(inside())
    elif sys.argv[1:]:
        sys.exit(outside(sys.argv[1:]))
    else:
        sys.exit(__doc__)

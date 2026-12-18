# site.py: builds the live demo on the launcher's web page (docs/demo/: the real launcher page against the stand-in for
# Android, with made-up apps, files and calendars) and takes the page's screenshots from it (docs/shots/).
#   python test/site.py
# Run it after changing web/ or test/mock.js, so the page shows the launcher as it is.
import json, os, shutil, threading, functools, http.server
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")
DEMO, SHOTS = os.path.join(DOCS, "demo"), os.path.join(DOCS, "shots")

# ---- the demo: the launcher page, the stand-in, and a phone's worth of made-up things --------------------------------
shutil.rmtree(DEMO, ignore_errors=True); os.makedirs(os.path.join(DEMO, "fonts")); os.makedirs(SHOTS, exist_ok=True)
for f in ("launcher.css", "launcher.js"): shutil.copy(os.path.join(ROOT, "web", f), DEMO)
for f in os.listdir(os.path.join(ROOT, "fonts")):
    if f.endswith(".woff2") or f == "OFL.txt": shutil.copy(os.path.join(ROOT, "fonts", f), os.path.join(DEMO, "fonts"))
shutil.copy(os.path.join(HERE, "mock.js"), DEMO); shutil.copy(os.path.join(ROOT, "rules.example.json"), os.path.join(DEMO, "rules.json"))
html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read()
html = html.replace("<title>Atlas</title>", "<title>Atlas launcher, live demo</title>\n<meta name=\"robots\" content=\"noindex\">")
html = html.replace('<script src="launcher.js">', '<script src="demo.js"></script><script src="mock.js"></script><script src="launcher.js">')
open(os.path.join(DEMO, "index.html"), "w", encoding="utf-8").write(html)
A_ = lambda pkg, label: {"key": pkg + "/.Main|0", "label": label}
P_ = lambda path, d=False: {"path": path, "name": path.rsplit("/", 1)[-1], "dir": d, "kind": "", "src": "phone"}
PINS = {"apps": [A_("com.google.android.apps.messaging", "Messages"), A_("com.android.chrome", "Chrome"), A_("com.google.android.GoogleCamera", "Camera"),
                 A_("com.google.android.apps.maps", "Maps"), A_("com.Slack", "Slack"), A_("com.whatsapp", "WhatsApp"), A_("io.homeassistant.companion.android", "Home Assistant"),
                 A_("com.instructure.candroid", "Canvas Student"), A_("com.united.mobile.android", "United Airlines"), A_("com.spotify.music", "Spotify")],
        "files": [P_("DCIM/Camera", True), P_("Download/Lunar surface operations.pdf"), P_("Documents/Courses/Syllabus.pdf"), P_("Pictures/Site visits", True),
                  P_("Recordings/Meeting notes.m4a"), P_("Download/Habitat module.stl"), P_("Documents/Home/Floor plan.pdf"), P_("Movies/Launch timelapse.mp4"),
                  P_("Download/Budget 2027.xlsx"), P_("Documents/Courses/Lecture 04 Lunar habitats.pptx")]}
PREFS = {"pins": PINS, "over": {}, "order": "apps-top", "tone": "red", "view": "treemap", "metric": "use",
         "swipeLeft": {"pkg": "io.homeassistant.companion.android", "label": "Home Assistant"}}
open(os.path.join(DEMO, "demo.js"), "w").write(
    "// The web page's demo: no Atlas server (the phone's own files, made up), files and contacts allowed, nothing behind the swipe up.\n"
    "window.MOCK_DEMO = true; window.MOCK_SERVER = ''; window.MOCK_PF_OK = true; window.MOCK_CONTACTS_OK = true; window.MOCK_SWIPE_UP = '';\n"
    "window.LauncherRig = { begin() {}, drag() {}, end() {} };\n"
    "window.MOCK_PREFS = " + json.dumps(PREFS) + ";\n")

# ---- the screenshots -------------------------------------------------------------------------------------------
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8813), functools.partial(http.server.SimpleHTTPRequestHandler, directory=DOCS))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()

def save(page, name):
    tmp = os.path.join(SHOTS, name + ".png")
    page.screenshot(path=tmp)
    Image.open(tmp).convert("RGB").save(os.path.join(SHOTS, name + ".webp"), "WEBP", quality=84, method=6)
    os.remove(tmp)

errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 892}, device_scale_factor=2, has_touch=True, is_mobile=True,
                        timezone_id="Europe/Lisbon", locale="en-US")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:8813/demo/index.html"); pg.wait_for_timeout(1200)
    js = pg.evaluate
    save(pg, "home")
    js("openDial('open')"); pg.wait_for_timeout(1700); save(pg, "dial")
    js("closeDial()"); pg.wait_for_timeout(600)
    js("openApps()"); pg.wait_for_timeout(500); save(pg, "apps")
    js("L.view = 'list'; setSeg('#views', 'v', 'list'); renderApps()"); pg.wait_for_timeout(300); save(pg, "apps-list")
    js("L.view = 'treemap'; setSeg('#views', 'v', 'treemap'); goHome()"); pg.wait_for_timeout(300)
    js("openFilesView()"); pg.wait_for_timeout(600); js("toast('')"); js("document.querySelector('#toast').hidden = true"); save(pg, "files")
    js("goHome()"); pg.wait_for_timeout(300)
    pg.fill("#q", "gra"); pg.wait_for_timeout(900); save(pg, "search")
    js("clearSearch(); $('#q').blur()"); pg.wait_for_timeout(300)
    js("openCal()"); pg.wait_for_timeout(1200); save(pg, "calendar")
    js("closeCal(true); show('settings')"); pg.wait_for_timeout(700); save(pg, "settings")
    js("document.querySelector('#s-swipes').scrollIntoView({block: 'center'})"); pg.wait_for_timeout(300); save(pg, "settings-swipes")
    js("goHome(); L.theme = { mode: 'gradient', a: { h: 252, c: .15 }, b: { h: 318, c: .16 } }; applyTheme()"); pg.wait_for_timeout(1200); save(pg, "gradient")
    js("L.theme = { mode: 'solid', a: { h: 160, c: .13 }, b: { h: 295, c: .15 } }; applyTheme()"); pg.wait_for_timeout(1200); save(pg, "solid-green")
    js("L.theme = { mode: 'solid', a: { h: 27, c: .17 }, b: { h: 295, c: .15 }, ivory: true }; applyTheme()"); pg.wait_for_timeout(1200); save(pg, "ivory")
    # Sun: Lisbon, a winter afternoon a little before sunset
    js("L.theme = { mode: 'sun', a: { h: 27, c: .17 }, b: { h: 295, c: .15 } }; window.MOCK_PLACE = { allowed: true, on: true, lat: 38.72, lon: -9.14, at: Date.now() }")
    js("loadPlace(true)"); pg.wait_for_timeout(400)
    js("""() => { const d0 = new Date(2026, 10, 20).getTime(), t = sunTimes(where(), d0, 864e5); window.__T = t.set - 30 * 6e4; Date.now = () => window.__T; applyTheme(); skyPaint(true); }""")
    pg.wait_for_timeout(1400); save(pg, "sun")
    js("() => { window.__T += 70 * 6e4; skyPaint(true); }"); pg.wait_for_timeout(1400); save(pg, "sun-dusk")
    b.close()
srv.shutdown()
print("errors:", errors or "none")
print("shots:", sorted(os.listdir(SHOTS)))

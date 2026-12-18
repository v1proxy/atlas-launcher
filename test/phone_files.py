# phone_files.py: the launcher without an Atlas server (1.10.0), against the stand-in for Android (mock.js): the Files box
# with the phone's own files, the Files screen (Treemap, List, folders, open, share, the dial), the search, and Settings
# (Files, Swipes). Prints each check and "failed: none" when all pass.
#   python test/phone_files.py                  shots go to test/shots
import json, os, shutil, sys, threading, functools, http.server
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE, SHOTS = os.path.join(HERE, "site-phone"), os.path.join(HERE, "shots")
shutil.rmtree(SITE, ignore_errors=True); os.makedirs(os.path.join(SITE, "fonts")); os.makedirs(SHOTS, exist_ok=True)
for f in ("launcher.css", "launcher.js"): shutil.copy(os.path.join(ROOT, "web", f), SITE)
html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read().replace(
    '<script src="launcher.js">', '<script src="prefs.js"></script><script src="mock.js"></script><script src="launcher.js">')
open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(html)
for f in os.listdir(os.path.join(ROOT, "fonts")):
    if f.endswith(".woff2"): shutil.copy(os.path.join(ROOT, "fonts", f), os.path.join(SITE, "fonts"))
shutil.copy(os.path.join(HERE, "mock.js"), SITE); shutil.copy(os.path.join(ROOT, "rules.example.json"), os.path.join(SITE, "rules.json"))
shutil.copy(os.path.join(HERE, "demo-map.json"), SITE)                     # for the step that connects an Atlas server
# A fresh install: no server, files not allowed yet, nothing chosen for the swipes.
open(os.path.join(SITE, "prefs.js"), "w").write("window.MOCK_SERVER = ''; window.MOCK_SWIPE_UP = ''; window.MOCK_PF_OK = false;\n"
    "window.MOCK_PREFS = " + json.dumps({"pins": {"apps": [], "files": []}, "over": {}, "order": "apps-top", "tone": "red"}) + ";")

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8812), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()

failed, errors = [], []
def check(name, ok, got=None):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  got: " + repr(got)))
    if not ok: failed.append(name)

def hswipe(page, x0, x1, y, ms=220):
    page.evaluate("""([x0, x1, y, ms]) => new Promise(done => {
        const el = document.elementFromPoint(x0, y), n = 8;
        const T = x => new Touch({ identifier: 8, target: el, clientX: x, clientY: y });
        const ev = (type, x, on) => el.dispatchEvent(new TouchEvent(type, { touches: on ? [T(x)] : [], changedTouches: [T(x)], bubbles: true, cancelable: true }));
        ev('touchstart', x0, true); let i = 0;
        const tick = () => { i++; const x = x0 + (x1 - x0) * i / n; ev('touchmove', x, true); if (i < n) setTimeout(tick, ms / n); else { ev('touchend', x, false); done(); } };
        setTimeout(tick, ms / n); })""", [x0, x1, y, ms])

def vswipe(page, x, y0, y1, ms=200):
    page.evaluate("""([x, y0, y1, ms]) => new Promise(done => {
        const el = document.elementFromPoint(x, y0), n = 8;
        const T = y => new Touch({ identifier: 7, target: el, clientX: x, clientY: y });
        const ev = (type, y, on) => el.dispatchEvent(new TouchEvent(type, { touches: on ? [T(y)] : [], changedTouches: [T(y)], bubbles: true, cancelable: true }));
        ev('touchstart', y0, true); let i = 0;
        const tick = () => { i++; const y = y0 + (y1 - y0) * i / n; ev('touchmove', y, true); if (i < n) setTimeout(tick, ms / n); else { ev('touchend', y, false); done(); } };
        setTimeout(tick, ms / n); })""", [x, y0, y1, ms])

def hold(page, loc):
    b = page.locator(loc).first.bounding_box()
    page.mouse.move(b["x"] + min(30, b["width"] / 2), b["y"] + min(16, b["height"] / 2)); page.mouse.down(); page.wait_for_timeout(650); page.mouse.up(); page.wait_for_timeout(250)

def tap(page, loc):
    page.locator(loc).first.click(); page.wait_for_timeout(250)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 412, "height": 915}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:8812/index.html"); pg.wait_for_timeout(900)
    t = lambda sel: pg.evaluate("s => (document.querySelector(s) || {}).textContent || ''", sel)

    # ---- the Files box before and after All files access
    check("fresh install: the Files box asks to show the phone's files", t("#v-files") == "Tap to show the files on this phone", t("#v-files"))
    tap(pg, "#box-files"); pg.wait_for_timeout(300)
    check("tapping it asks Android for All files access", pg.evaluate("MOCK_LOG.some(c => c[0] === 'pfiles.allow')"))
    check("allowed: the box counts the phone's files", "files" in t("#v-files") and "GB" in t("#v-files") and "folders" in t("#v-files"), t("#v-files"))
    pg.screenshot(path=os.path.join(SHOTS, "p1-home.png"))

    # ---- the Files screen: Treemap of the phone's top folders
    tap(pg, "#box-files"); pg.wait_for_timeout(300)
    check("Files opens in the launcher, titled Files", pg.evaluate("[L.screen, document.querySelector('#title').textContent]") == ["files", "Files"])
    check("path on top says This phone", t("#crumbs").strip() == "This phone", t("#crumbs"))
    names = pg.evaluate("[...document.querySelectorAll('#map .tile .n')].map(n => n.textContent)")
    big = pg.evaluate("[...F.data.folders].sort((a, b) => b.size - a.size).map(f => f.name)")
    check("the top folders are on the map, the biggest first", names[:3] == big[:3] and len(big) == 8 and "Download" in names, [names, big])
    check("folders are marked as folders", pg.evaluate("document.querySelectorAll('#map .tile.fold').length") >= 8)
    check("the frame counts what is on the phone", "on this phone" in t("#meta"), t("#meta"))
    check("the Treemap/List switch shows, the Apps one doesn't", pg.evaluate("[getComputedStyle(document.querySelector('#fviews')).display !== 'none', getComputedStyle(document.querySelector('#views')).display === 'none']") == [True, True])
    pg.screenshot(path=os.path.join(SHOTS, "p2-files.png"))
    pg.locator("#map .tile.fold", has_text="DCIM").first.click()
    pg.wait_for_timeout(300)
    check("into DCIM", pg.evaluate("F.path") == "DCIM" and t("#crumbs").replace(" ", "") == "Thisphone›DCIM", [pg.evaluate("F.path"), t("#crumbs")])
    pg.locator("#map .tile.fold", has_text="Camera").first.click(); pg.wait_for_timeout(300)
    n_cam = pg.evaluate("document.querySelectorAll('#map .tile').length")
    check("Camera: photos and videos on the map", n_cam == 73, n_cam)
    pg.screenshot(path=os.path.join(SHOTS, "p3-camera.png"))
    pg.locator("#map .tile").first.click(); pg.wait_for_timeout(250)
    opened = pg.evaluate("(window.MOCK_PF_OPENED || []).slice(-1)[0]")
    check("tapping a file opens it in its app", opened and opened[0] == "pfiles.open" and opened[1].startswith("DCIM/Camera/") and opened[1].endswith(".mp4"), opened)
    # ---- holding a file: the sheet, Share, Add to dial
    hold(pg, "#map .tile")
    check("holding a file shows its details", pg.evaluate("document.body.classList.contains('sheeton')") and "This phone/DCIM/Camera/" in t("#panel .path"), t("#panel .path"))
    tap(pg, "#f-share")
    check("Share hands it to Android's share sheet", pg.evaluate("(MOCK_PF_OPENED.slice(-1)[0] || [])[0]") == "pfiles.share")
    hold(pg, "#map .tile"); tap(pg, "#f-pin"); pg.evaluate("closeSheet()")
    check("Add to dial keeps it as a phone file", pg.evaluate("L.pins.files.length === 1 && L.pins.files[0].src === 'phone'"))
    # ---- Back goes up, then Home
    pg.evaluate("launcherBack()"); pg.wait_for_timeout(200)
    check("Back: up to DCIM", pg.evaluate("F.path") == "DCIM", pg.evaluate("F.path"))
    pg.evaluate("launcherBack()"); pg.wait_for_timeout(200)
    check("Back: up to This phone", pg.evaluate("F.path") == "" and pg.evaluate("L.screen") == "files")
    # ---- List view
    tap(pg, "#fviews button[data-v=list]"); pg.wait_for_timeout(200)
    rows = pg.evaluate("[...document.querySelectorAll('#map .lrow:not(.lhead) .t')].map(x => x.textContent)")
    check("List: folders by size", rows == big, [rows, big])
    pg.locator("#map .lrow", has_text="Documents").first.click(); pg.wait_for_timeout(250)
    rows2 = pg.evaluate("[...document.querySelectorAll('#map .lrow:not(.lhead) .t')].map(x => x.textContent)")
    check("List: into Documents, a row back up first", rows2[:1] == ["This phone"] and "Courses" in rows2, rows2)
    pg.screenshot(path=os.path.join(SHOTS, "p4-list.png"))
    check("the view is kept", pg.evaluate("MOCK_PREFS.fview") == "list")
    pg.evaluate("launcherBack(); launcherBack()"); pg.wait_for_timeout(250)
    check("Back from the top: Home", pg.evaluate("L.screen") == "home")

    # ---- the dial opens the pinned phone file
    pg.evaluate("openDial('open')"); pg.wait_for_timeout(1500)
    pg.locator("#dial .di[data-side=Files]").first.click(); pg.wait_for_timeout(300)
    check("the dial opens a phone file", pg.evaluate("(MOCK_PF_OPENED.slice(-1)[0] || [])[0]") == "pfiles.open")

    # ---- search finds the phone's files
    pg.fill("#q", "lease"); pg.wait_for_timeout(700)
    res = pg.evaluate("[...document.querySelectorAll('#results [data-f] .t')].map(x => x.textContent)")
    check("search: a file on the phone, with its folder", res == ["Lease agreement draft.docxDownload"], res)
    pg.locator("#results [data-f]").first.click(); pg.wait_for_timeout(250)
    check("tapping it opens it", pg.evaluate("MOCK_PF_OPENED.slice(-1)[0][1]") == "Download/Lease agreement draft.docx")
    pg.evaluate("clearSearch()")

    # ---- the swipes: nothing chosen, then chosen in Settings
    pg.evaluate("window.LauncherRig = { calls: [], begin() { this.calls.push('begin'); }, drag() { this.calls.push('drag'); }, end(g) { this.calls.push('end'); } }")
    vswipe(pg, 206, 640, 200); pg.wait_for_timeout(300)
    check("swipe up with no page chosen does nothing", pg.evaluate("LauncherRig.calls.length") == 0 and not pg.evaluate("PR.open"))
    hswipe(pg, 330, 80, 300); pg.wait_for_timeout(300)
    check("swipe left with no app chosen points to Settings", "Settings, Swipes" in t("#toast"), t("#toast"))
    pg.locator("#tonebtn").click(); pg.wait_for_timeout(500)
    check("Settings has Files and Swipes", pg.evaluate("[!!document.querySelector('#s-files'), !!document.querySelector('#s-swipes')]") == [True, True])
    check("Files: the phone's files, allowed, and Atlas offered", "files on this phone" in t("#s-files") and pg.locator("#o-srv").count() == 1 and pg.locator("#o-pf").count() == 0, t("#s-files"))
    pg.fill("#o-up", "example.org/board"); tap(pg, "#o-upsave"); pg.wait_for_timeout(300)
    check("swipe up: an address without https:// gets it", pg.evaluate("[MOCK_SWIPE_UP, L.swipeUp]") == ["https://example.org/board"] * 2, pg.evaluate("MOCK_SWIPE_UP"))
    tap(pg, "#o-left"); pg.fill("#ls-q", "spot"); pg.wait_for_timeout(150)
    pg.locator("#ls-list .lrow", has_text="Spotify").first.click(); pg.wait_for_timeout(300)
    check("swipe left: Spotify chosen and kept", pg.evaluate("[L.swipeLeft.pkg, MOCK_PREFS.swipeLeft.pkg]") == ["com.spotify.music"] * 2 and "Spotify" in t("#s-swipes"), t("#s-swipes"))
    pg.screenshot(path=os.path.join(SHOTS, "p5-settings-swipes.png"))
    pg.evaluate("goHome()"); pg.wait_for_timeout(300)
    n0 = pg.evaluate("MOCK_LOG.filter(c => c[0] === 'launch').length")
    hswipe(pg, 330, 80, 300); pg.wait_for_timeout(300)
    check("swipe left opens Spotify", pg.evaluate("MOCK_LOG.filter(c => c[0] === 'launch').slice(-1)[0][1].key").startswith("com.spotify.music") and pg.evaluate("MOCK_LOG.filter(c => c[0] === 'launch').length") == n0 + 1)
    vswipe(pg, 206, 640, 200); pg.wait_for_timeout(300)
    check("swipe up now moves the page's view", pg.evaluate("LauncherRig.calls[0]") == "begin" and pg.evaluate("LauncherRig.calls.slice(-1)[0]") == "end")
    pg.locator("#tonebtn").click(); pg.wait_for_timeout(500)
    tap(pg, "#o-upnone"); pg.wait_for_timeout(200)
    check("swipe up: Nothing clears it", pg.evaluate("[MOCK_SWIPE_UP, L.swipeUp]") == ["", ""])

    # ---- connecting an Atlas server, then back to the phone's files
    pg.fill("#o-srv", "atlas.example.ts.net"); tap(pg, "#o-pair"); pg.wait_for_timeout(600)
    check("Connect Atlas: the server is kept and Files switches to Atlas", pg.evaluate("[MOCK_SERVER, L.src]") == ["https://atlas.example.ts.net", "atlas"] and "Show this phone's files instead" in t("#s-files"), pg.evaluate("[MOCK_SERVER, L.src]"))
    tap(pg, "#o-phone"); pg.wait_for_timeout(500)
    check("and back to the phone's files", pg.evaluate("[MOCK_SERVER, L.src]") == ["", "phone"] and pg.locator("#o-srv").count() == 1)
    pg.evaluate("goHome()"); pg.wait_for_timeout(300)
    check("Home counts the phone's files again", "files" in t("#v-files") and "GB" in t("#v-files"), t("#v-files"))

    # ---- ivory and a narrow phone: the Files map still fits
    pg.set_viewport_size({"width": 360, "height": 780}); pg.wait_for_timeout(300)
    tap(pg, "#box-files"); pg.wait_for_timeout(300)
    tap(pg, "#fviews button[data-v=treemap]"); pg.wait_for_timeout(300)
    over = pg.evaluate("""(() => { const m = document.querySelector('#map').getBoundingClientRect();
        return [...document.querySelectorAll('#map .tile')].filter(t => { const r = t.getBoundingClientRect(); return r.right > m.right + 1 || r.bottom > m.bottom + 1 || r.left < m.left - 1; }).length; })()""")
    check("360 px wide: every tile inside the map", over == 0, over)
    b.close()

check("no page errors", not errors, errors)
print("failed:", ", ".join(failed) or "none")
srv.shutdown()
sys.exit(1 if failed else 0)

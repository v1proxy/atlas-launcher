# Atlas launcher

**Your Android home screen as names on a map.** Two boxes, Apps and Files, and a circle between them. No icons anywhere: every app and file is a name, placed and sized by how you use it, in colors you pick.

**[See it, and try it in your browser](https://v1proxy.github.io/atlas-launcher/)** · **[Download for Android](https://github.com/v1proxy/atlas-launcher/releases/latest/download/atlas-launcher.apk)** (Android 11 or later)

<p>
<img src="docs/shots/home.webp" width="200" alt="Home: the Apps box, the Files box and the circle between them">
<img src="docs/shots/dial.webp" width="200" alt="The dial open, names on three rings">
<img src="docs/shots/apps.webp" width="200" alt="Every app as a treemap, sized by use">
<img src="docs/shots/sun.webp" width="200" alt="Home in Sun mode, colored by the sky before sunset">
</p>

## What it does

- **The dial.** Tap the circle and your pinned apps and files swing out onto three rings, the most used nearest. Hold it to take names off; tap it twice for the camera.
- **Apps, as a map.** Treemap, Tree or List of every app, sized by use, in your own categories. Drag an app onto a category to move it.
- **Files.** The files on the phone as a map of folders sized by what they hold; tap to open, hold to share or pin. Or connect your own [Atlas](https://github.com/v1proxy/Atlas) server.
- **One search.** Apps, people (with the apps that reach them), files and Google; voice too.
- **Three swipes.** Right for every calendar on the phone, left for an app you choose, up for a web page you choose.
- **Your colors.** One color from a wheel, a two-color gradient, or Sun: colors that follow the sky where you are. Hold the Settings circle for ivory.

Everything is read on the phone and stays there. The [page](https://v1proxy.github.io/atlas-launcher/#privacy) lists each permission and when Android asks for it.

## Install

1. On the phone, download [atlas-launcher.apk](https://github.com/v1proxy/atlas-launcher/releases/latest/download/atlas-launcher.apk) from the latest release.
2. Open it. The first time, Android asks to let your browser install apps: allow it, then tap Install.
3. Open Atlas and accept **Make Atlas the Home screen**.
4. Later versions: Settings (the circle beside the search), Version, **Check for an update**, then **Update**. They come from this repository's releases, signed with the same key.

Some Xiaomi, Redmi and POCO phones switch gesture navigation off while a launcher other than their own is the Home screen.

## Build

The app is Kotlin with no libraries (`android/`), around a web page built into it (`web/`): the page draws everything, the app talks to Android through a small bridge. On a Windows PC, with nothing installed beforehand:

```
powershell -ExecutionPolicy Bypass -File build.ps1 -Public -Notes "what changed"
```

The first run downloads a JDK and Android's build tools into `%LOCALAPPDATA%\AtlasBuild` and makes a signing key in `%USERPROFILE%\.android\atlas-launcher.jks` (its password beside it). Back both up: Android installs an update only when it is signed with the same key.

- `-Public` builds with `launcher.example.json` and `rules.example.json`, so the app carries nobody's settings; it goes to `dist\public\`. Attach its `atlas-launcher.apk` and `latest.json` to a release tagged `v<version>`, and every phone finds it in Settings, Version.
- Without `-Public`, your own build uses `launcher.json` (your Atlas server, a pairing code, the swipes) and `rules.json` (how apps are placed in your categories). The app keeps those settings on the phone the first time it starts, so later public versions keep them. Both files stay out of git.
- Raise `atlasVersionCode` and `atlasVersionName` in `android/gradle.properties` for every version you hand out.

### Try and test the page without a phone

`test/mock.js` stands in for Android, with made-up apps, files, contacts and calendars.

```
python test/preview.py        # the whole launcher, against an Atlas server (screenshots in test/shots)
python test/phone_files.py    # without a server: the phone's own files, Settings, the swipes
python test/site.py           # rebuilds the live demo and the screenshots on the web page (docs/)
```

They need Python with Playwright (`pip install playwright pillow`, then `playwright install chromium`).

## Files

| | |
|---|---|
| `web/` | The page: `index.html`, `launcher.css`, `launcher.js` |
| `android/` | The app: Home screen activity, apps and usage, the phone's files (`PhoneFiles.kt`), calendars, contacts, voice, the swipe-up view, updates |
| `fonts/` | IBM Plex, under the SIL Open Font License |
| `rules.example.json` | How apps are placed in categories |
| `launcher.example.json` | The settings your own build can carry |
| `build.ps1` | Builds and signs the app on Windows |
| `test/` | The stand-in for Android and the tests |
| `docs/` | The web page, its live demo and screenshots (GitHub Pages) |

## Changes

- **1.10.0 (2026-12-18).** The launcher on its own: it runs with no server and updates from GitHub. The Files box shows the phone's own files as a map (Treemap or List; tap to open, hold to share or add to the dial), after Android's All files access; your Atlas server becomes an option in Settings, Files. The swipe left opens an app you choose and the swipe up a web page you choose (Settings, Swipes). Settings, Version and updates looks for new versions in this repository's releases, as well as on your Atlas server.
- **1.9.1 (2026-12-13).** Voice listens in English whatever the phone's language, and short pauses no longer cut it off: it stops a moment after you finish. While it listens, the mic sits in a thin circle like the Settings circle (the solid one sat a pixel off center).
- **1.9.0 (2026-12-12).** Voice in the home search: a mic at the end of the empty search. Tap it and speak; the words fill the search as you say them, and the results follow. Android asks once to allow the microphone.
- **1.8.0 (2026-12-03).** Swipe up on Home brings a live web page in a view of its own over Home, in place of the panel that showed the PC alone. It follows the finger as before; a pull down at the top of its page, Back or the Home button puts it away. Sign in once inside it.
- **1.7.1 (2026-11-30).** Pause all goes through Atlas's own switch instead of a marker folder in the cloud drive, and the numbers come from Atlas too, so both work while Google Drive is closed on the PC. The button shows what you pressed at once; if the PC is asleep or off, the line says the pause is waiting for it and Resume all takes it back, and after a restart it says nothing is frozen any more.
- **1.7.0 (2026-11-24).** Two quick taps on the circle open the phone's camera, ready for a photo. One tap still opens the dial, a quarter second later, once no second tap has come.
- **1.6.3 (2026-11-22).** Pause all in the Claude panel: freezes Claude's jobs on the PC (never the Claude app or its connectors) after a Sure?, and the same button then says Resume all. A line says what is paused since when, and paused requests are marked. The page can now ask Atlas for changes too (the app's bridge sends POSTs with Atlas's own header).
- **1.6.2 (2026-11-22).** Swipe left on Home opens Home Assistant straight away: the tile no longer comes in with the finger first.
- **1.6.1 (2026-11-22).** Swipe left on Home for Home Assistant: its tile, in the boxes' color or the sky, comes in from the right with the finger and the app opens when you let go. The mirror of the calendar on the right.
- **1.6.0 (2026-11-22).** Swipe right on Home for every calendar on the phone, personal and work, in one place, with Outlook's calendar as the model: Agenda, Day, 3 days and Month under a week strip; each calendar in its own color; details with Join, Accept, Tentative or Decline, the people and the notes; Calendars to show, hide or color each one; + for a new event. Read on the phone, where Android keeps every account's calendars.
- **1.5.1 (2026-11-22).** Updates also come from your cloud drive: Settings, Version and updates looks in `launcher.json`'s `updates` folder too (through Atlas), and build.ps1 puts each build there, so a new version needs nothing copied onto the server.
- **1.5.0 (2026-11-21).** Swipe up on Home for Claude on your PC: the processes, the memory, CPU and GPU they use, a ring of who uses what (CPU, GPU or memory) and the projects with their requests, from the numbers the PC saves every 2 minutes. It follows the finger; swipe down or Back puts it away. Its tiles take the boxes' color, or the sky in Sun mode.
- **1.4.0 (2026-11-20).** Sun, in Settings, Appearance: the colors follow the sky where you are, black at night, through dawn, sunrise, the day, sunset and dusk, flowing without steps. The maps follow it at their usual brightness. Uses the phone's approximate location, asked when you pick Sun.
- **1.3.1 (2026-11-20).** One Search Google row, at the end. WhatsApp, Signal and Telegram are found on more phones: each opens straight in its app, also where the phone's contacts app or a second copy of WhatsApp takes the same rows.
- **1.3.0 (2026-11-20).** Contacts in the search, between Apps and Files: under each name, a list of the apps that reach that person. Tap WhatsApp, Signal or Telegram to list Message, Call and Video call, or hold it to call; Phone calls at once, Messages starts a text, the name opens the contact. Google's suggestions are left out while a contact matches.
- **1.2.0 (2026-11-15).** Google in the search bar: a Search Google row under the results, Google's suggestions as you type, and Enter searches Google when no app matches. Results open in the browser.
- **1.1.1 (2026-11-15).** Settings: Check for an update turns into Update when there is one, instead of a second, black button; when there isn't, it says you have the latest version.
- **1.1.0 (2026-11-15).** Files: a tap shows a file in the launcher, with Add to dial, Share, Open in app and Details on top; holding a file opens it in its app. Word, Excel and PowerPoint files get previews. Files arrive much faster from a server (see Atlas's own README), and the viewer says when a file is still coming or can't come instead of staying black.
- **Since Baseline 1.** Swiping right goes back, in the launcher and in Files. Hold an app and drag it onto a category (treemap, tree or list); near the edges the list and the tree move by themselves. Categories: − beside each in the List view takes one out, Add a category at the bottom adds one. The Settings circle is as tall as the buttons, and its right edge is in line with the search field's. Two fingers move the maps as they pinch (launcher and Files), and a tree smaller than the screen can be moved anywhere on it instead of staying at the top.
- **Baseline 1 (2026-11-14).** Names only, no icons. The dial: tap to open (the cross spins while the names come out onto three rings by use), tap to close (the same in reverse), hold to take names off. The name on the left goes Home; the Home buttons are gone. The Settings circle beside the search: tap for Settings, hold for black or ivory. A color wheel and two-color gradients that run through every map. A black band with 1px line, ring and cross. Quit.

## License

MIT, see [LICENSE](LICENSE). IBM Plex is under the SIL Open Font License (`fonts/OFL.txt`).

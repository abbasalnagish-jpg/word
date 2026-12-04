# Code Zone IDE

A mobile Python & Flet code editor for Android, built with **Flet 1.1.4**.
It is the phone-sized member of the Code Zone family: create projects,
edit Python files in tabs, run plain-Python scripts, check syntax, and
browse the **real Flet API** (classes, properties, methods and enum
values) with one-tap code insertion.

All UI text is in English.

## Features and honest status

| Feature | Status |
|---|---|
| Project management (create / open / delete, recent projects) | ✅ Implemented |
| File explorer (create / rename / delete files, subfolders) | ✅ Implemented |
| Multi-tab editor, monospace, adjustable font size | ✅ Implemented |
| Dirty tracking + autosave (on tab switch / blur, configurable) | ✅ Implemented |
| Find & replace in current file (with match count) | ✅ Implemented |
| Go to line (moves the cursor to the line start) | ✅ Implemented |
| Run plain-Python files in-process, stdout/stderr in the output panel | ✅ Implemented (see limits) |
| Syntax check via `compile()` with error line, jumps to the line | ✅ Implemented |
| Flet API Browser: 613 classes, 134 enums, 1,305 values — searchable, with property/method docs | ✅ Implemented |
| One-tap insert of class snippets / property names / enum values at the cursor | ✅ Implemented |
| Quick-complete strip for `ft.` class names while typing | ✅ Implemented |
| Project templates (Hello, Counter, To-Do from the Code Zone course) + file templates | ✅ Implemented |
| Settings: dark/light theme, font size 12–24, word wrap (output/docs), autosave — persisted | ✅ Implemented |
| Run **Flet GUI apps** inside the IDE | ⛔ Not possible on mobile — refused with an explanation + syntax check instead |
| Pyright/Pylance language server, smart type inference, go-to-definition | ⛔ Not in the mobile version (needs a desktop-class runtime) |
| Step debugger (breakpoints, watches, call stack) | ⛔ Not in the mobile version |
| Integrated shell terminal / pip | ⛔ Not in the mobile version (runner is in-process Python only) |
| Git integration | ⛔ Not in the mobile version |
| Syntax highlighting | ✅ Colored view mode (v1.1): tap the highlight button to switch the editor to a read-only VS Code Dark+/Light+ colored view (Python `tokenize`-based, with line numbers), tap again to return to editing. Colors *while typing* are ⛔ not possible — Flet's `TextField` is plain text only |
| Extension marketplace | ⛔ Not in the mobile version (architecture is modular so features can grow) |

### Runner limitations (important)

- Plain-Python files run with `exec()` in a worker thread. Output is
  captured and shown in the Output panel. A 10-second timeout applies:
  if a script is still running, the IDE reports a *timeout* state. A
  timed-out daemon thread cannot be force-killed, so a runaway loop
  keeps spinning in the background until the app is closed.
- While a script runs, the UI waits for it (max 10 s).
- Scripts share the IDE's own Python interpreter and process.

## Flet API data

`assets/flet_api.json` is **generated, not hand-written**. It was built
by `gen_api_data.py` from the Flet 1.1.4 introspection references of the
Code Zone Flet reference books — data extracted by installing
`flet==1.1.4` plus its official extension packages and introspecting the
actual classes — then filtered to the **mobile class set** (613 of 645
classes; desktop/web-only classes removed) and merged with the mobile
enum set (134 enums, 1,305 values). Example: `ft.Text` lists its real
`value` property with its real type and default.

The JSON ships inside the app under `assets/` and is loaded at runtime
via a path relative to the application package, so it is included by
`flet build` together with the rest of the app source.

## Project structure

```
codezone-ide/
├── main.py            # entry point + app shell (views, dialogs, wiring)
├── storage.py         # projects/files CRUD under the app storage dir
├── editor.py          # editor tabs, dirty tracking, find & replace, go-to-line
├── runner.py          # in-process runner + syntax check + Flet-script guard
├── completion.py      # Flet API data access + ft. quick-complete index
├── templates.py       # project & file templates (real working code)
├── settings.py        # settings.json persistence
├── gen_api_data.py    # build-time generator for assets/flet_api.json
├── assets/
│   └── flet_api.json  # generated Flet 1.1.4 API data (613 classes)
├── icon.png
├── pyproject.toml
└── .github/workflows/build.yml   # APK build (GitHub Actions)
```

User data lives in the Flet app storage directory
(`FLET_APP_STORAGE_DATA`) under `projects/<ProjectName>/`, with
`recent.json` and `settings.json` next to it. On desktop it falls back
to `./app_data` (override with `CZIDE_STORAGE_ROOT`).

## Run on desktop

```bash
pip install flet==1.1.4
flet run            # from this folder, or: python main.py
```

## Build the APK (GitHub Actions)

Push this folder to a GitHub repository and run the **Build APK**
workflow (or push to `main`). It installs Flet 1.1.4 and runs
`flet build apk --yes`, then uploads the APK as the `app-apk` artifact.

## Verification performed

- `py_compile` on every module.
- 39 logic checks: storage CRUD + recent list + path-safety, settings
  round-trip, runner (stdout capture, traceback capture, 10 s timeout
  on an infinite loop, Flet-script detection/refusal, syntax-check line
  numbers), completion index (≥600 classes, `ft.Text.value` present),
  all templates compile.
- 45 construction/editor checks with real Flet controls (no live
  session): welcome/workspace/API-browser trees build, dialogs build,
  tab open/switch/close flows, find & replace correctness, go-to-line
  offsets, autosave on switch, suggestion strip apply, run/check
  handlers end-to-end on real files.
- The app was **not** run in a live Flet session in this environment;
  UI behaviour is verified by construction, as with previous Code Zone
  apps. First run on a device (or `flet run` on desktop) is the smoke
  test.

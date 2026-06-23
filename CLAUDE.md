# LatexOCR v2 — Development Rules

## Thread Rules (铁律)
- `pywebview` MUST run on the main thread
- `pystray`, `pynput`, model loading: `daemon=True` background threads
- `tkinter` (screenshot overlay): create on demand, destroy immediately after use
- NEVER call `tkinter` from the main thread while pywebview is running

## Communication Rules
- Frontend ↔ Python: ONLY via `window.pywebview.api.xxx()`
- NO `fetch()` to localhost in desktop mode
- Frontend MUST check `window.pywebview` existence before API calls
- Use `pywebviewready` event before first API call

## Directory Rules
- `frontend/` — Vue 3 project, builds to `frontend/dist/`
- `backend/` — Python code, loads `frontend/dist/index.html` in production
- `backend/web/dist/` — Vue build output (created by `npm run build`)

## Build Rules
- Vue builds with `base: './'` (relative paths for pywebview)
- PyInstaller entry point: `backend/main.py`
- Spec file collects `frontend/dist` as data files

## Style Rules
- Vue: `<script setup>`, Composition API only
- State: Pinia store, persist to localStorage
- UI: Element Plus components + custom dark theme

# Blobbit

A tiny transparent desktop pet that lives on your screen.

<br>

<img src="blobbit.png">

## Run

```bash
python3 blobbit.py
```

## Interactions
- Left click: boop/squish (and it says something)
- Rapid clicks: hyper burst
- Drag: move Blobbit around
- Double-click: spin/hop/talk
- Right-click: menu (skin, say something, reload lines, chill mode, sleep/wake, always-on-top, reset, quit)

## Custom lines
- Edit `blobbit_lines.txt` in this folder (one line per message). Blobbit reads from it and will pick up changes.

## Notes
- Uses Python + PyQt5 for a real transparent desktop window.
- State is saved to `blobbit_state.json` in this folder.
- Small, borderless, always-on-top blob icon.

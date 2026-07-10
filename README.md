# Configurable Autoclicker

A small Python autoclicker for repetitive farming-style workflows. It is safe by default: the example configuration uses `dry_run`, so it prints actions instead of moving or clicking the mouse.

> Use automation only where it is allowed by the application or game rules.

## Quick start

```bash
python3 autoclicker.py autoclicker.example.json
```

To enable real clicking:

1. Install the optional GUI dependency:
   ```bash
   python3 -m pip install pyautogui
   ```
2. Copy `autoclicker.example.json` to your own file.
3. Set `"dry_run": false`.
4. Update `points` with the screen coordinates you want to click.

## Configuration

| Field | Description |
| --- | --- |
| `dry_run` | `true` prints actions; `false` uses `pyautogui` to click. |
| `startup_delay_seconds` | Delay before clicking starts so you can focus the target window. |
| `interval_seconds` | Delay between completed cycles. |
| `random_jitter_seconds` | Random plus/minus variation added to each interval. |
| `cycles` | Number of cycles to run, or `null` to rely on `duration_seconds`. |
| `duration_seconds` | Maximum run time, or `null` to rely on `cycles`. |
| `move_duration_seconds` | Smooth movement time before each coordinate click. |
| `points` | Ordered click targets. Omit `x` and `y` to click at the current cursor position. |

Each point supports:

- `x`, `y`: integer screen coordinates.
- `button`: `left`, `middle`, or `right`.
- `clicks`: positive integer click count.

## Safety notes

- Keep `dry_run` enabled until the printed sequence looks correct.
- When using `pyautogui`, moving the mouse to a screen corner triggers its fail-safe abort.
- Prefer setting `cycles` or `duration_seconds` so the clicker stops automatically.

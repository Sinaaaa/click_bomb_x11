# Click Bomb X11

A small Xorg GUI (Python + Tkinter) that performs one automated left-click at a time and place (workspace) of your choosing.

## What it does

1. Pick a **countdown** (HH:MM:SS) or a **target time** (HH:MM:SS), then click **ARM**.
2. During a 3-second arming window, position the cursor on the target workspace/position — the app remembers both.
3. When the timer expires it switches to that workspace, moves the cursor there, fires a single left-click, and exits.

## Requirements

- Xorg (not Wayland)
- An EWMH-compliant window manager is required for workspace switching to work, I only tested awesomeWM.
- `xdotool`

## Install Dependencies(Arch)

`sudo pacman -S --needed tk xdotool`

# Cloudflare WARP GUI for Linux

A clean, modern desktop client for [Cloudflare WARP](https://1.1.1.1/) on Linux — replaces the official Zero Trust taskbar with a minimal, personal-use GUI that lives in your system tray.

![Status: Connected](https://img.shields.io/badge/status-working-brightgreen) ![Platform](https://img.shields.io/badge/platform-Linux%20%28X11%29-blue) ![Python](https://img.shields.io/badge/python-3.10%2B-blue)

---

## Features

- **System tray icon** — orange dot when connected, gray when disconnected, yellow while connecting
- **Animated toggle** — click to connect / disconnect
- **Auto-registration** — registers your device automatically on first use
- **Settings menu** — switch mode, protocol, and DNS families without a terminal
- **Auto-start** — launches on login
- **Single-instance** — clicking the launcher again just raises the existing window
- **Suppresses the Zero Trust taskbar** — removes the unwanted Cloudflare enterprise GUI

### Settings menu options

| Category | Options |
|---|---|
| Mode | WARP + DoH *(default)*, DNS only |
| Protocol | WireGuard *(default)*, MASQUE |
| DNS Families | Off, Malware filter, Full filter |

---

## Requirements

| Requirement | Notes |
|---|---|
| Ubuntu / Debian (apt-based) | Tested on Ubuntu 24.04 (Noble) |
| X11 / XCB display server | Wayland is **not** supported |
| Python 3.10+ | Usually pre-installed |
| `sudo` access | Needed to install packages and manage `warp-svc` |
| Internet connection | To download the Cloudflare WARP package |

---

## Install

```bash
git clone https://github.com/Songnamz/Cloudflare-WARP-on-Linux.git
cd Cloudflare-WARP-on-Linux
bash install.sh
```

The installer will:
1. Add the Cloudflare apt repository and install `cloudflare-warp`
2. Suppress the bundled Zero Trust taskbar
3. Start the `warp-svc` background daemon
4. Install PySide6 (Qt6 Python bindings)
5. Generate the app icon
6. Create a `warp-gui` terminal command
7. Register a desktop entry (app menu) and an autostart entry

> **Note:** If your distro codename is not in Cloudflare's repo, the installer automatically falls back to the `noble` (Ubuntu 24.04) packages.

---

## How to open the app

**From the app menu** — search for `WARP` in Activities / your app drawer (recommended)

**From a terminal:**
```bash
warp-gui
```

The app starts minimised to the system tray. Click the tray icon to open the panel.

---

## How to use

1. **First launch** — toggle the switch ON; the app registers your device automatically and connects.
2. **Connect / Disconnect** — click the toggle in the panel, or right-click the tray icon and choose **Connect** / **Disconnect**.
3. **Change settings** — click the ⚙ gear icon in the top-right corner of the panel.
4. **Quit** — right-click the tray icon → **Quit**, or close the terminal if launched from one.

### Tray icon colours

| Colour | Meaning |
|---|---|
| 🟠 Orange | Connected |
| ⚫ Gray | Disconnected |
| 🟡 Yellow | Connecting / Disconnecting |

---

## Uninstall

```bash
bash ~/Cloudflare-WARP-on-Linux/uninstall.sh
```

This removes:
- `cloudflare-warp` package and its apt repo / GPG key
- All PySide6 / Qt6 packages installed by the installer
- `warp-svc` service
- Desktop entry, autostart entry, and `~/.local/bin/warp-gui`
- All leftover system and user config files

> Your source files in `~/Cloudflare-WARP-on-Linux/` are **not** deleted. To reinstall, just run `bash install.sh` again.

---

## Troubleshooting

**warp-svc fails to start after install**
```bash
sudo systemctl unmask warp-svc
sudo systemctl start warp-svc
```

**App doesn't appear in the app menu**
```bash
update-desktop-database ~/.local/share/applications
```

**Terminal looks broken / no output after running a script**
```bash
stty sane
```

**"Not registered" even after toggling on**

The registration requires an active internet connection and can take up to 25 seconds. If it still fails, try:
```bash
sudo systemctl restart warp-svc
warp-gui
```

---

## Project structure

```
.
├── install.sh          # Full installer
├── uninstall.sh        # Full uninstaller
├── main.py             # GUI application (PySide6)
├── generate_icon.py    # Generates icon.png at install time
└── icon.png            # App icon (auto-generated)
```

---

## License

MIT — do whatever you want with it.

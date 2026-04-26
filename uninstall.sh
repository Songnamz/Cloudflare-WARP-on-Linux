#!/usr/bin/env bash
# Full uninstall of Cloudflare WARP and all Zero Trust remnants.
# Does NOT touch ~/Documents/warp-gui/

set -e
trap 'stty sane 2>/dev/null || true' EXIT

echo "════════════════════════════════════════"
echo " Cloudflare WARP — Uninstall"
echo "════════════════════════════════════════"

# ── 1. Stop and disable services ─────────────────────────────────────────────
echo ""
echo "==> Stopping services..."
systemctl --user stop    warp-taskbar.service 2>/dev/null || true
systemctl --user disable warp-taskbar.service 2>/dev/null || true
systemctl --user unmask  warp-taskbar.service 2>/dev/null || true
sudo systemctl stop    warp-svc.service 2>/dev/null || true
sudo systemctl disable warp-svc.service 2>/dev/null || true
sudo systemctl mask    warp-svc.service 2>/dev/null || true

# ── 2. Kill all warp processes ────────────────────────────────────────────────
echo "==> Killing warp processes..."
sudo pkill -9 -f "warp-taskbar" 2>/dev/null || true
sudo pkill -9 -f "warp-svc"     2>/dev/null || true
sudo pkill -9 -f "warp-cli"     2>/dev/null || true
sleep 1
stty sane 2>/dev/null || true

# ── 3. Remove package ─────────────────────────────────────────────────────────
echo "==> Removing cloudflare-warp package..."
sudo apt-get remove -y --purge cloudflare-warp 2>/dev/null || true
sudo apt-get autoremove -y 2>/dev/null || true

# ── 4. Remove apt repo and GPG key ───────────────────────────────────────────
echo "==> Removing apt repo and GPG key..."
sudo rm -f /etc/apt/sources.list.d/cloudflare-client.list
sudo rm -f /usr/share/keyrings/cloudflare-warp-archive-keyring.gpg
sudo apt-get update -qq 2>/dev/null || true

# ── 5. Remove system autostart files (main culprit for glitching) ─────────────
echo "==> Removing system autostart files..."
sudo rm -f /etc/xdg/autostart/com.cloudflare.WarpTaskbar.desktop
sudo rm -f /etc/xdg/autostart/warp-taskbar.desktop

# ── 6. Remove leftover system files not cleaned by apt purge ─────────────────
echo "==> Removing leftover system files..."
sudo rm -rf /var/lib/cloudflare-warp
sudo rm -f  /etc/systemd/system/multi-user.target.wants/warp-svc.service
sudo rm -f  /usr/lib/systemd/system/warp-svc.service
sudo rm -f  /usr/lib/systemd/user/warp-taskbar.service
sudo systemctl daemon-reload 2>/dev/null || true

# ── 7. Remove PySide6 ─────────────────────────────────────────────────────────
echo "==> Removing PySide6..."
sudo apt-get remove -y --purge \
    python3-pyside6.qtwidgets python3-pyside6.qtgui python3-pyside6.qtcore \
    libpyside6-py3-6.10 libshiboken6-py3-6.10 \
    libqt6widgets6 libqt6gui6 libqt6core6t64 libqt6dbus6 \
    libqt6network6 libqt6opengl6 libqt6qml6 libqt6quick6 \
    libqt6svg6 libqt6waylandclient6 libqt6waylandcompositor6 \
    libqt6qmlmodels6 libqt6qmlworkerscript6 libqt6qmlmeta6 \
    qt6-gtk-platformtheme qt6-qpa-plugins qt6-svg-plugins \
    qt6-translations-l10n qt6-wayland \
    libdouble-conversion3 libmd4c0 libts0t64 \
    libxcb-cursor0 libxcb-xinput0 libopengl0 libb2-1 libpcre2-16-0 \
    2>/dev/null || true
pip3 uninstall -y PySide6 2>/dev/null || true
sudo apt-get autoremove -y 2>/dev/null || true

# ── 8. Remove user-level files ────────────────────────────────────────────────
echo "==> Removing user files..."
rm -f "$HOME/.local/bin/warp-gui"
rm -f "$HOME/.local/bin/warp-taskbar"
rm -f "$HOME/.local/share/applications/warp-gui.desktop"
rm -f "$HOME/.local/share/applications/warp-taskbar.desktop"
rm -f "$HOME/.config/autostart/warp-gui.desktop"
rm -f "/tmp/warp-gui-$(id -u).sock"

# Clean any warp URL scheme entries from mimeapps.list
python3 - << 'PYEOF'
import os, configparser
path = os.path.expanduser("~/.config/mimeapps.list")
if not os.path.exists(path):
    exit()
cfg = configparser.RawConfigParser()
cfg.optionxform = str
cfg.read(path)
changed = False
for sec in cfg.sections():
    for key in list(cfg.options(sec)):
        if "cloudflare" in key.lower() or ("warp" in key.lower() and "scheme" in key.lower()):
            cfg.remove_option(sec, key)
            changed = True
if changed:
    with open(path, "w") as f:
        cfg.write(f, space_around_delimiters=False)
    print("   Cleaned mimeapps.list")
PYEOF

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

# ── 9. Verify nothing is left ─────────────────────────────────────────────────
echo ""
echo "==> Verifying cleanup..."
echo -n "  Processes : "; pgrep -a warp 2>/dev/null | grep -v "warpscript\|TurboWarp\|iwarp" || echo "none ✓"
echo -n "  Package   : "; dpkg -l cloudflare-warp 2>/dev/null | grep "^ii" || echo "removed ✓"
echo -n "  Service   : "; systemctl is-active warp-svc 2>/dev/null || echo "inactive ✓"
echo -n "  Autostart : "; ls /etc/xdg/autostart/*warp* 2>/dev/null || echo "none ✓"

echo ""
echo "════════════════════════════════════════"
echo " Uninstall complete — system is clean."
echo " Source files kept in ~/Documents/warp-gui/"
echo " To reinstall: bash ~/Documents/warp-gui/install.sh"
echo "════════════════════════════════════════"

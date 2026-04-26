#!/usr/bin/env bash
set -e
trap 'stty sane 2>/dev/null || true' EXIT
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"

# ── 1. cloudflare-warp ────────────────────────────────────────────────────────
if ! command -v warp-cli &>/dev/null; then
    echo "==> Installing Cloudflare WARP..."
    curl -fsSL https://pkg.cloudflareclient.com/pubkey.gpg \
        | sudo gpg --yes --dearmor \
          --output /usr/share/keyrings/cloudflare-warp-archive-keyring.gpg

    CODENAME=$(lsb_release -cs)
    REPO_URL="https://pkg.cloudflareclient.com/"
    if ! curl -sf "${REPO_URL}dists/${CODENAME}/Release" -o /dev/null; then
        echo "   '$CODENAME' not in repo — using 'noble' packages"
        CODENAME="noble"
    fi
    echo "deb [signed-by=/usr/share/keyrings/cloudflare-warp-archive-keyring.gpg] ${REPO_URL} ${CODENAME} main" \
        | sudo tee /etc/apt/sources.list.d/cloudflare-client.list
    sudo apt-get update -qq
    sudo apt-get install -y cloudflare-warp
else
    echo "✓ warp-cli already installed: $(warp-cli --version 2>/dev/null | head -1)"
fi

# ── 1b. Block Zero Trust taskbar (bundled in package, not wanted) ─────────────
echo "==> Suppressing warp-taskbar (Zero Trust GUI)..."
sudo pkill -9 -f "warp-taskbar" 2>/dev/null || true
stty sane 2>/dev/null || true
sudo rm -f /etc/xdg/autostart/com.cloudflare.WarpTaskbar.desktop
sudo rm -f /etc/xdg/autostart/warp-taskbar.desktop
systemctl --user stop    warp-taskbar.service 2>/dev/null || true
systemctl --user disable warp-taskbar.service 2>/dev/null || true
systemctl --user mask    warp-taskbar.service 2>/dev/null || true
# Hide from app launcher with a user-level override
mkdir -p "$HOME/.local/share/applications"
printf '[Desktop Entry]\nHidden=true\n' \
    > "$HOME/.local/share/applications/com.cloudflare.WarpTaskbar.desktop"
printf '[Desktop Entry]\nHidden=true\n' \
    > "$HOME/.local/share/applications/warp-taskbar.desktop"

# ── 1c. Start warp-svc daemon ─────────────────────────────────────────────────
echo "==> Starting warp-svc..."
sudo systemctl unmask  warp-svc 2>/dev/null || true
sudo systemctl enable  warp-svc 2>/dev/null || true
sudo systemctl restart warp-svc \
    || echo "   Warning: warp-svc failed to start — run: sudo systemctl start warp-svc"

# ── 2. PySide6 ────────────────────────────────────────────────────────────────
if ! python3 -c "import PySide6" &>/dev/null; then
    echo "==> Installing PySide6..."
    if apt-cache show python3-pyside6.qtwidgets &>/dev/null 2>&1; then
        sudo apt-get install -y python3-pyside6.qtwidgets python3-pyside6.qtcore python3-pyside6.qtgui
    else
        pip3 install --user PySide6
    fi
else
    echo "✓ PySide6 already installed"
fi

# ── 3. Generate icon ──────────────────────────────────────────────────────────
echo "==> Generating icon..."
QT_QPA_PLATFORM=offscreen python3 "$INSTALL_DIR/generate_icon.py"

# ── 4. Launcher ───────────────────────────────────────────────────────────────
echo "==> Creating launcher..."
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/warp-gui" << EOF
#!/usr/bin/env bash
export QT_QPA_PLATFORM=xcb
exec python3 "$INSTALL_DIR/main.py"
EOF
chmod +x "$HOME/.local/bin/warp-gui"

# ── 5. Desktop + autostart files ──────────────────────────────────────────────
ICON_PATH="$INSTALL_DIR/icon.png"
mkdir -p "$HOME/.local/share/applications"

cat > "$HOME/.local/share/applications/warp-gui.desktop" << EOF
[Desktop Entry]
Type=Application
Name=WARP
GenericName=Cloudflare WARP
Comment=Cloudflare 1.1.1.1 + WARP client
Exec=env QT_QPA_PLATFORM=xcb python3 $INSTALL_DIR/main.py
Icon=$ICON_PATH
Terminal=false
Categories=Network;VPN;
Keywords=cloudflare;warp;vpn;1.1.1.1;
StartupWMClass=warp-gui
EOF

mkdir -p "$HOME/.config/autostart"
cat > "$HOME/.config/autostart/warp-gui.desktop" << EOF
[Desktop Entry]
Type=Application
Name=WARP
Exec=env QT_QPA_PLATFORM=xcb python3 $INSTALL_DIR/main.py
Icon=$ICON_PATH
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
EOF

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

echo ""
echo "════════════════════════════════════════"
echo " WARP GUI installed successfully!"
echo "════════════════════════════════════════"
echo " Open via app menu:  search 'WARP'"
echo "   (Activities / app drawer / launcher)"
echo ""
echo " Or from a terminal:  warp-gui"
echo ""
echo " Auto-start:  enabled on next login"
echo "════════════════════════════════════════"

#!/usr/bin/env python3
"""
WARP GUI — Modern Cloudflare WARP client for Linux
Personal 1.1.1.1 + WARP only.
"""

import sys
import subprocess
import os
import socket as _socket
import threading

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QSystemTrayIcon, QMenu,
    QGraphicsDropShadowEffect, QFrame,
)
from PySide6.QtCore import (
    Qt, QTimer, QThread, Signal, Property,
    QPropertyAnimation, QEasingCurve, QPoint,
)
from PySide6.QtGui import (
    QIcon, QColor, QPainter, QPen, QBrush, QFont,
    QPixmap, QCursor, QLinearGradient, QAction,
)


# ── palette ───────────────────────────────────────────────────────────────────
BG        = QColor("#16161d")
BG_CARD   = QColor("#1e1e28")
ORANGE    = QColor("#f6821f")
ORANGE_DK = QColor("#c96a18")
GRAY      = QColor("#3a3a4a")
DIM       = QColor("#8888aa")
YELLOW    = QColor("#f1c40f")

# ── single-instance IPC ───────────────────────────────────────────────────────
_IPC_SOCK = f"/tmp/warp-gui-{os.getuid()}.sock"

def _ipc_send(msg: str) -> bool:
    try:
        s = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        s.settimeout(1)
        s.connect(_IPC_SOCK)
        s.sendall(msg.encode())
        s.close()
        return True
    except Exception:
        return False


# ── warp-cli ──────────────────────────────────────────────────────────────────
def _run(*args, timeout=12):
    try:
        r = subprocess.run(
            ["warp-cli", "--accept-tos", *args],
            capture_output=True, text=True, timeout=timeout,
        )
        return r.stdout.strip() or r.stderr.strip(), r.returncode
    except Exception:
        return "", 1


def warp_status() -> str:
    out, _ = _run("status")
    for kw, val in [("Connected", "connected"), ("Connecting", "connecting"),
                    ("Disconnecting", "disconnecting"),
                    ("Disconnected", "disconnected"), ("Registered", "disconnected")]:
        if kw in out:
            return val
    return "unregistered"


def warp_is_registered() -> bool:
    out, code = _run("registration", "show")
    if code != 0:
        return False
    lower = out.lower()
    if "not registered" in lower or "no registration" in lower:
        return False
    return bool(out.strip())


def warp_connect():    _run("connect")
def warp_disconnect(): _run("disconnect")
def warp_delete():     _run("registration", "delete")

def warp_register() -> tuple[bool, str]:
    subprocess.run(["sudo", "systemctl", "unmask",  "warp-svc"], capture_output=True, timeout=8)
    subprocess.run(["sudo", "systemctl", "restart", "warp-svc"], capture_output=True, timeout=10)
    out, code = _run("registration", "new", timeout=25)
    return code == 0, out or ("OK" if code == 0 else "Registration failed")


# ── status poller ─────────────────────────────────────────────────────────────
class Poller(QThread):
    changed = Signal(str)
    def run(self):
        last = None
        while True:
            s = warp_status()
            if s != last:
                last = s
                self.changed.emit(s)
            self.msleep(2000)


# ── animated toggle ───────────────────────────────────────────────────────────
class Toggle(QWidget):
    toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(72, 38)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self._on = False
        self._pos = 0.0
        self._locked = False
        self._anim = QPropertyAnimation(self, b"pos_val", self)
        self._anim.setDuration(260)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

    def get_pos_val(self): return self._pos
    def set_pos_val(self, v): self._pos = v; self.update()
    pos_val = Property(float, get_pos_val, set_pos_val)

    def setOn(self, on: bool):
        if self._on == on: return
        self._on = on
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def lock(self, locked: bool):
        self._locked = locked
        self.setEnabled(not locked)
        self.update()

    def mousePressEvent(self, _):
        if not self._locked:
            self.setOn(not self._on)
            self.toggled.emit(self._on)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = self._pos
        r = int(GRAY.red()   + (ORANGE.red()   - GRAY.red())   * t)
        g = int(GRAY.green() + (ORANGE.green() - GRAY.green()) * t)
        b = int(GRAY.blue()  + (ORANGE.blue()  - GRAY.blue())  * t)
        p.setBrush(QBrush(QColor(r, g, b, 110 if self._locked else 255)))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 3, 72, 32, 16, 16)
        p.setBrush(QBrush(QColor(255, 255, 255, 170 if self._locked else 255)))
        p.drawEllipse(int(4 + self._pos * 34), 7, 24, 24)


# ── helpers ───────────────────────────────────────────────────────────────────
def _sep():
    f = QFrame(); f.setFrameShape(QFrame.HLine)
    f.setStyleSheet("color:#2a2a3a;"); return f

def _lbl(text, size=13, bold=False, color="#ffffff", align=Qt.AlignLeft, wrap=False):
    w = QLabel(text)
    w.setStyleSheet(f"color:{color};font-size:{size}px;font-weight:{'700' if bold else '400'};")
    w.setAlignment(align); w.setWordWrap(wrap); return w

def _btn(text, height=40, style="orange"):
    b = QPushButton(text); b.setFixedHeight(height)
    b.setCursor(QCursor(Qt.PointingHandCursor))
    if style == "orange":
        b.setStyleSheet("""QPushButton{background:#f6821f;color:#fff;border-radius:11px;
            font-size:13px;font-weight:700;}
            QPushButton:hover{background:#e07418;}QPushButton:pressed{background:#c96a18;}""")
    elif style == "dim":
        b.setStyleSheet("""QPushButton{background:transparent;color:#555577;
            border:1px solid #2a2a3a;border-radius:8px;font-size:11px;}
            QPushButton:hover{color:#fff;border-color:#444466;}""")
    return b

def _tray_icon(status: str) -> QIcon:
    px = QPixmap(22, 22); px.fill(Qt.transparent)
    p = QPainter(px); p.setRenderHint(QPainter.Antialiasing)
    c = {"connected": ORANGE, "connecting": YELLOW}.get(status, GRAY)
    p.setBrush(QBrush(c)); p.setPen(Qt.NoPen); p.drawEllipse(3, 3, 16, 16); p.end()
    return QIcon(px)

def _logo(size=26) -> QPixmap:
    px = QPixmap(size, size); px.fill(Qt.transparent)
    p = QPainter(px); p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QBrush(ORANGE)); p.setPen(Qt.NoPen); s = size
    p.drawEllipse(int(s*.08), int(s*.38), int(s*.46), int(s*.46))
    p.drawEllipse(int(s*.30), int(s*.26), int(s*.54), int(s*.54))
    p.drawRect(int(s*.08), int(s*.55), int(s*.84), int(s*.28))
    p.end(); return px

def _status_pixmap(status: str, size=88) -> QPixmap:
    px = QPixmap(size, size); px.fill(Qt.transparent)
    p = QPainter(px); p.setRenderHint(QPainter.Antialiasing)
    outer, inner = {
        "connected":     (ORANGE, ORANGE_DK),
        "connecting":    (YELLOW, QColor("#b8900a")),
        "disconnecting": (YELLOW, QColor("#b8900a")),
    }.get(status, (GRAY, QColor("#2a2a3a")))
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, outer.lighter(115)); g.setColorAt(1, inner)
    p.setBrush(QBrush(g)); p.setPen(Qt.NoPen)
    p.drawEllipse(4, 4, size-8, size-8)
    p.setBrush(QBrush(BG_CARD))
    p.drawEllipse(16, 16, size-32, size-32)
    p.setPen(QPen(outer)); f = QFont(); f.setPixelSize(20); p.setFont(f)
    p.drawText(px.rect(), Qt.AlignCenter,
               {"connected": "🛡", "connecting": "⟳", "disconnecting": "⟳"}.get(status, "🔓"))
    p.end(); return px


# ── main window ───────────────────────────────────────────────────────────────
class WARPWindow(QWidget):
    _ipc_message = Signal(str)
    _reg_done    = Signal(bool, str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(360, 380)
        self._drag_pos = None

        self._build_ui()
        self._build_tray()

        self._poller = Poller(self)
        self._poller.changed.connect(self._on_status)
        self._poller.start()

        self._ipc_message.connect(self._on_ipc_message)
        self._reg_done.connect(self._on_reg_done)
        threading.Thread(target=self._ipc_server, daemon=True).start()

        if warp_is_registered():
            self._enter_registered()
        else:
            self._enter_unregistered()
        self._on_status(warp_status())

    # ── IPC (single-instance) ─────────────────────────────────────────────────
    def _ipc_server(self):
        try:
            os.unlink(_IPC_SOCK)
        except OSError:
            pass
        srv = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        srv.bind(_IPC_SOCK)
        srv.listen(5)
        while True:
            try:
                conn, _ = srv.accept()
                data = conn.recv(4096).decode().strip()
                conn.close()
                if data:
                    self._ipc_message.emit(data)
            except Exception:
                pass

    def _on_ipc_message(self, _msg: str):
        self._show_near_tray()

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        card = QWidget(self)
        card.setGeometry(12, 12, 336, 356)
        card.setStyleSheet(f"QWidget{{background:{BG_CARD.name()};border-radius:20px;}}")
        sh = QGraphicsDropShadowEffect(self)
        sh.setBlurRadius(32); sh.setOffset(0, 4); sh.setColor(QColor(0, 0, 0, 160))
        card.setGraphicsEffect(sh)

        root = QVBoxLayout(card)
        root.setContentsMargins(24, 18, 24, 16)
        root.setSpacing(0)

        # header
        hdr = QHBoxLayout()
        logo_lbl = QLabel(); logo_lbl.setPixmap(_logo(26)); hdr.addWidget(logo_lbl)
        brand = QLabel("WARP")
        brand.setStyleSheet("color:#f6821f;font-size:15px;font-weight:700;letter-spacing:2px;")
        hdr.addWidget(brand); hdr.addStretch()
        self._gear = QPushButton("⚙")
        self._gear.setFixedSize(30, 30)
        self._gear.setCursor(QCursor(Qt.PointingHandCursor))
        self._gear.setStyleSheet("""QPushButton{background:transparent;color:#8888aa;
            font-size:17px;border:none;border-radius:7px;}
            QPushButton:hover{background:#26263a;color:#fff;}""")
        self._gear.clicked.connect(self._settings_menu)
        hdr.addWidget(self._gear)
        root.addLayout(hdr)

        root.addSpacing(16)
        root.addWidget(_sep())
        root.addSpacing(20)

        # status icon
        self._icon_lbl = QLabel()
        self._icon_lbl.setAlignment(Qt.AlignCenter)
        self._icon_lbl.setFixedHeight(88)
        root.addWidget(self._icon_lbl)

        root.addSpacing(14)

        # status text
        self._lbl_main = _lbl("Disconnected", 21, bold=True, align=Qt.AlignCenter)
        self._lbl_sub  = _lbl("Your traffic is not protected", 12,
                               color=DIM.name(), align=Qt.AlignCenter, wrap=True)
        root.addWidget(self._lbl_main)
        root.addSpacing(4)
        root.addWidget(self._lbl_sub)
        root.addSpacing(22)

        # toggle
        row = QHBoxLayout(); row.addStretch()
        self._toggle = Toggle()
        self._toggle.toggled.connect(self._on_toggle)
        row.addWidget(self._toggle); row.addStretch()
        root.addLayout(row)

        root.addSpacing(22)
        root.addWidget(_sep())
        root.addSpacing(10)

        self._lbl_msg = _lbl("", 11, color="#e74c3c", align=Qt.AlignCenter, wrap=True)
        root.addWidget(self._lbl_msg)

        self._btn_reset = _btn("Reset registration", 32, "dim")
        self._btn_reset.clicked.connect(self._do_reset)
        root.addWidget(self._btn_reset)

        root.addStretch()

        # close bar
        close_row = QHBoxLayout(); close_row.addStretch()
        btn_close = _btn("✕  Close", 26, "dim")
        btn_close.setStyleSheet("""QPushButton{background:transparent;color:#555577;
            border:none;font-size:11px;}QPushButton:hover{color:#fff;}""")
        btn_close.clicked.connect(self.hide)
        close_row.addWidget(btn_close); close_row.addStretch()
        root.addLayout(close_row)

    # ── state transitions ─────────────────────────────────────────────────────
    def _enter_unregistered(self):
        self._gear.hide()
        self._lbl_msg.hide()
        self._btn_reset.hide()

    def _enter_registered(self):
        self._gear.show()
        self._lbl_msg.hide()
        self._btn_reset.show()

    # ── actions ───────────────────────────────────────────────────────────────
    def _do_reset(self):
        warp_delete()
        self._enter_unregistered()
        self._lbl_msg.hide()
        self._on_status("unregistered")

    # ── status ────────────────────────────────────────────────────────────────
    def _on_status(self, status: str):
        # auto-transition if background poller detects registration
        if not self._btn_reset.isVisible() and status not in ("unregistered",):
            self._enter_registered()

        self._icon_lbl.setPixmap(_status_pixmap(status))

        main, sub = {
            "connected":     ("Connected",      "Your traffic is secured by Cloudflare"),
            "connecting":    ("Connecting…",    "Establishing secure tunnel"),
            "disconnecting": ("Disconnecting…", "Closing secure tunnel"),
            "unregistered":  ("Not connected",  "Toggle on to start using WARP"),
        }.get(status, ("Disconnected", "Your traffic is not protected"))
        self._lbl_main.setText(main)
        self._lbl_sub.setText(sub)

        self._toggle.lock(status in ("connecting", "disconnecting"))
        self._toggle.setOn(status == "connected")

        label = {"connected": "Connected", "connecting": "Connecting…",
                 "disconnecting": "Disconnecting…",
                 "unregistered": "Not registered"}.get(status, "Disconnected")
        self._tray.setIcon(_tray_icon(status))
        self._tray.setToolTip(f"WARP — {label}")
        self._act_status.setText(f"Status: {label}")
        self._act_conn.setText("Disconnect" if status == "connected" else "Connect")

    def _on_toggle(self, on: bool):
        if not on:
            QTimer.singleShot(0, warp_disconnect)
            return
        if warp_is_registered():
            QTimer.singleShot(0, warp_connect)
        else:
            self._toggle.lock(True)
            self._lbl_main.setText("Registering…")
            self._lbl_sub.setText("Setting up your WARP account")
            self._lbl_msg.hide()
            threading.Thread(target=self._bg_register, daemon=True).start()

    def _bg_register(self):
        ok, msg = warp_register()
        self._reg_done.emit(ok, msg)

    def _on_reg_done(self, ok: bool, msg: str):
        if ok:
            self._enter_registered()
            warp_connect()
        else:
            self._toggle.lock(False)
            self._toggle.setOn(False)
            self._lbl_msg.setText(msg)
            self._lbl_msg.show()
            self._on_status("unregistered")

    # ── tray ──────────────────────────────────────────────────────────────────
    def _build_tray(self):
        self._tray = QSystemTrayIcon(self)
        self._tray.setIcon(_tray_icon("disconnected"))
        self._tray.setToolTip("WARP — Disconnected")

        m = QMenu()
        m.setStyleSheet("""QMenu{background:#1e1e28;color:#fff;border:1px solid #38385a;
            border-radius:8px;}QMenu::item{padding:8px 20px;font-size:13px;}
            QMenu::item:selected{background:#f6821f;color:#fff;border-radius:4px;}
            QMenu::separator{height:1px;background:#2a2a3a;margin:4px 0;}""")

        self._act_status = QAction("Status: –", self)
        self._act_status.setEnabled(False)
        m.addAction(self._act_status)
        m.addSeparator()
        self._act_conn = QAction("Connect", self)
        self._act_conn.triggered.connect(self._tray_toggle)
        m.addAction(self._act_conn)
        m.addAction(QAction("Open WARP", self, triggered=self._show_near_tray))
        m.addSeparator()
        m.addAction(QAction("Quit", self, triggered=QApplication.quit))

        self._tray.setContextMenu(m)
        self._tray.activated.connect(
            lambda r: self._show_near_tray() if r == QSystemTrayIcon.Trigger and not self.isVisible()
                      else self.hide() if r == QSystemTrayIcon.Trigger else None
        )
        self._tray.show()

    def _tray_toggle(self):
        warp_disconnect() if warp_status() == "connected" else warp_connect()

    # ── settings menu ─────────────────────────────────────────────────────────
    def _settings_menu(self):
        m = QMenu(self)
        m.setStyleSheet("""QMenu{background:#1e1e28;color:#fff;border:1px solid #38385a;
            border-radius:8px;}QMenu::item{padding:8px 20px;font-size:13px;}
            QMenu::item:selected{background:#f6821f;color:#fff;border-radius:4px;}
            QMenu::separator{height:1px;background:#2a2a3a;margin:4px 0;}""")
        m.addAction("Mode: WARP + DoH",    lambda: _run("mode", "warp+doh"))
        m.addAction("Mode: DNS only",      lambda: _run("mode", "doh"))
        m.addSeparator()
        m.addAction("Protocol: WireGuard", lambda: _run("tunnel", "protocol", "set", "WireGuard"))
        m.addAction("Protocol: MASQUE",    lambda: _run("tunnel", "protocol", "set", "MASQUE"))
        m.addSeparator()
        m.addAction("Families: Off",       lambda: _run("dns", "families", "off"))
        m.addAction("Families: Malware",   lambda: _run("dns", "families", "malware"))
        m.addAction("Families: Full",      lambda: _run("dns", "families", "full"))
        m.exec(self._gear.mapToGlobal(QPoint(0, 32)))

    # ── window movement ───────────────────────────────────────────────────────
    def _show_near_tray(self):
        geo = QApplication.primaryScreen().availableGeometry()
        self.move(geo.right() - self.width() - 16, geo.bottom() - self.height() - 16)
        self.show(); self.raise_(); self.activateWindow()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag_pos and e.buttons() == Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, _): self._drag_pos = None
    def paintEvent(self, _): pass


# ── entry ─────────────────────────────────────────────────────────────────────
def main():
    if _ipc_send("focus"):
        sys.exit(0)

    app = QApplication(sys.argv)
    app.setApplicationName("WARP GUI")
    app.setQuitOnLastWindowClosed(False)
    win = WARPWindow()
    win._show_near_tray()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

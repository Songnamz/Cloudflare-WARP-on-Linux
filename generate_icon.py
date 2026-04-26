#!/usr/bin/env python3
"""Generates the app icon (icon.png) — run once after installing PySide6."""
import sys, os
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPixmap, QPainter, QColor, QBrush, QLinearGradient, QFont
from PySide6.QtCore import Qt

app = QApplication(sys.argv)

size = 256
px = QPixmap(size, size)
px.fill(Qt.transparent)
p = QPainter(px)
p.setRenderHint(QPainter.Antialiasing)

# background circle
grad = QLinearGradient(0, 0, size, size)
grad.setColorAt(0, QColor("#f6821f"))
grad.setColorAt(1, QColor("#c96a18"))
p.setBrush(QBrush(grad))
p.setPen(Qt.NoPen)
p.drawEllipse(8, 8, size - 16, size - 16)

# inner dark circle
p.setBrush(QBrush(QColor("#1e1e28")))
p.drawEllipse(40, 40, size - 80, size - 80)

# shield text
f = QFont()
f.setPixelSize(80)
p.setFont(f)
p.setPen(QColor("#f6821f"))
p.drawText(px.rect(), Qt.AlignCenter, "🛡")

p.end()

out = os.path.join(os.path.dirname(__file__), "icon.png")
px.save(out)
print(f"Saved icon → {out}")

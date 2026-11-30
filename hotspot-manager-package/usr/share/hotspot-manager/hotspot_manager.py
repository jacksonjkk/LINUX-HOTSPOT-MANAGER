import sys
import subprocess
import tempfile
import os
import math
from PyQt5 import QtWidgets, QtCore, QtGui

# Configuration will be loaded from /etc/hotspot-manager/config.conf
CONFIG_FILE = "/etc/hotspot-manager/config.conf"
START_SCRIPT = "/usr/share/hotspot-manager/start-hotspot.sh"
STOP_SCRIPT = "/usr/share/hotspot-manager/stop-hotspot.sh"
HOSTAPD_CONF = "/etc/hostapd/hotspot-dongle.conf"
DNSMASQ_CONF = "/etc/dnsmasq-hotspot-dongle.conf"
ICON_PATH = "/usr/share/icons/hicolor/256x256/apps/hotspot-manager.png"

def load_config():
    """Load configuration from file or use defaults"""
    config = {
        "HOTSPOT_NAME": "jaksonjk-hotspot",
        "HOTSPOT_PASSWORD": "jaksonjk-2026",
        "INTERNET_ADAPTER": "wlo1",
        "HOTSPOT_ADAPTER": "wlx20235199be72"
    }
    
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '=' in line:
                            key, value = line.split('=', 1)
                            config[key.strip()] = value.strip()
    except Exception as e:
        print(f"Warning: Could not load config: {e}")
    
    return config

config = load_config()
HOTSPOT_NAME = config["HOTSPOT_NAME"]
HOTSPOT_PASSWORD = config["HOTSPOT_PASSWORD"]
INTERNET_ADAPTER = config["INTERNET_ADAPTER"]
HOTSPOT_ADAPTER = config["HOTSPOT_ADAPTER"]
AP_IF = HOTSPOT_ADAPTER


class GlowingPowerButton(QtWidgets.QWidget):
    """
    Modern animated circular power button with dynamic cyber glowing effects.
    Supports idle, hovering, running (pulsing), and transition states.
    """
    clicked = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(140, 140)
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.is_running = False
        self.is_transitioning = False
        self.hovered = False
        self.pressed = False
        
        # Pulse animation phase
        self.pulse_phase = 0.0
        self.anim_timer = QtCore.QTimer(self)
        self.anim_timer.timeout.connect(self._on_anim_tick)
        self.anim_timer.start(35)  # ~30 fps smooth pulse

    def _on_anim_tick(self):
        if self.is_running or self.is_transitioning or self.hovered:
            self.pulse_phase = (self.pulse_phase + 0.08) % (2 * math.pi)
            self.update()
        else:
            if self.pulse_phase != 0.0:
                self.pulse_phase = 0.0
                self.update()

    def set_state(self, running=False, transitioning=False):
        self.is_running = running
        self.is_transitioning = transitioning
        self.update()

    def enterEvent(self, event):
        self.hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hovered = False
        self.pressed = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.pressed = True
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton and self.pressed:
            self.pressed = False
            self.update()
            if self.rect().contains(event.pos()):
                self.clicked.emit()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        
        rect = self.rect()
        cx = rect.width() / 2.0
        cy = rect.height() / 2.0
        
        # Animation pulse intensity (0.0 to 1.0)
        pulse = (math.sin(self.pulse_phase) + 1.0) / 2.0

        # Colors based on state
        if self.is_transitioning:
            glow_color = QtGui.QColor(255, 170, 0)     # Cyber amber
            accent_color = QtGui.QColor(255, 185, 30)
            bg_start = QtGui.QColor(48, 36, 16)
            bg_end = QtGui.QColor(24, 18, 8)
            status_text = "WAIT..."
        elif self.is_running:
            glow_color = QtGui.QColor(255, 55, 95)     # Cyber neon crimson/coral
            accent_color = QtGui.QColor(255, 80, 115)
            bg_start = QtGui.QColor(52, 18, 28)
            bg_end = QtGui.QColor(26, 10, 16)
            status_text = "STOP"
        else:
            glow_color = QtGui.QColor(0, 240, 255)     # Cyber electric cyan
            accent_color = QtGui.QColor(0, 225, 240)
            bg_start = QtGui.QColor(16, 32, 48)
            bg_end = QtGui.QColor(10, 18, 28)
            status_text = "START"

        # Scale slightly when pressed
        press_scale = 0.96 if self.pressed else 1.0
        painter.save()
        painter.translate(cx, cy)
        painter.scale(press_scale, press_scale)
        painter.translate(-cx, -cy)

        # 1. Outer Glow rings
        if self.is_running or self.is_transitioning or self.hovered:
            glow_alpha = int(45 + pulse * 65) if (self.is_running or self.is_transitioning) else (60 if self.hovered else 30)
            glow_rad = 64 + (pulse * 4 if (self.is_running or self.is_transitioning) else 2)
            
            glow_brush = QtGui.QRadialGradient(cx, cy, glow_rad)
            glow_col_outer = QtGui.QColor(glow_color)
            glow_col_outer.setAlpha(glow_alpha)
            glow_col_edge = QtGui.QColor(glow_color)
            glow_col_edge.setAlpha(0)
            
            glow_brush.setColorAt(0.7, glow_col_outer)
            glow_brush.setColorAt(1.0, glow_col_edge)
            painter.setBrush(QtGui.QBrush(glow_brush))
            painter.setPen(QtCore.Qt.NoPen)
            painter.drawEllipse(QtCore.QPointF(cx, cy), glow_rad, glow_rad)

        # 2. Outer Border Ring
        border_radius = 56
        border_pen = QtGui.QPen(accent_color, 2.5)
        painter.setPen(border_pen)
        
        # Disc gradient
        disc_grad = QtGui.QRadialGradient(cx, cy - 10, border_radius)
        disc_grad.setColorAt(0.0, bg_start)
        disc_grad.setColorAt(1.0, bg_end)
        painter.setBrush(QtGui.QBrush(disc_grad))
        painter.drawEllipse(QtCore.QPointF(cx, cy), border_radius, border_radius)

        # 3. Inner Subtle Ring
        inner_pen = QtGui.QPen(QtGui.QColor(255, 255, 255, 25), 1.0)
        painter.setPen(inner_pen)
        painter.setBrush(QtCore.Qt.NoBrush)
        painter.drawEllipse(QtCore.QPointF(cx, cy), border_radius - 6, border_radius - 6)

        # 4. Icon (Standard IEC Power Symbol)
        icon_pen = QtGui.QPen(QtGui.QColor(255, 255, 255), 3.2)
        icon_pen.setCapStyle(QtCore.Qt.RoundCap)
        painter.setPen(icon_pen)
        
        icon_r = 17
        icon_y_center = cy - 11
        arc_rect = QtCore.QRectF(cx - icon_r, icon_y_center - icon_r, icon_r * 2, icon_r * 2)
        # Gap is centered at top (90 deg). Start at 125 deg and span 290 deg counter-clockwise.
        painter.drawArc(arc_rect, 125 * 16, 290 * 16)
        # Power Notch stem coming down through the top gap
        painter.drawLine(QtCore.QPointF(cx, icon_y_center - icon_r - 3), QtCore.QPointF(cx, icon_y_center + 1))

        # 5. Text Label
        text_color = QtGui.QColor(255, 255, 255)
        painter.setPen(QtGui.QPen(text_color))
        font = QtGui.QFont("Segoe UI, Cantarell, Roboto, sans-serif", 10, QtGui.QFont.Bold)
        font.setLetterSpacing(QtGui.QFont.AbsoluteSpacing, 1.2)
        painter.setFont(font)
        
        text_rect = QtCore.QRectF(cx - 50, cy + 14, 100, 24)
        painter.drawText(text_rect, QtCore.Qt.AlignCenter, status_text)

        painter.restore()


class ShareHotspotDialog(QtWidgets.QDialog):
    """
    Modern modal dialog displaying the QR code, Network SSID, and Passcode.
    Single-point authentication ensures credentials and QR code are unlocked together.
    """
    def __init__(self, ssid, password, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Share Hotspot")
        self.setFixedSize(420, 580)
        self.setStyleSheet("""
            QDialog {
                background-color: #0d1117;
                color: #f0f6fc;
                font-family: 'Segoe UI', Cantarell, Roboto, sans-serif;
            }
            #qr_card {
                background-color: #ffffff;
                border-radius: 12px;
            }
            #details_card {
                background-color: #161b22;
                border: 1px solid #21262d;
                border-radius: 8px;
            }
            #details_card QLabel {
                background: transparent;
                border: none;
            }
            QPushButton[class="copy_btn"] {
                background-color: #21262d;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 5px;
                padding: 5px 12px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton[class="copy_btn"]:hover {
                background-color: #30363d;
                color: #00f0ff;
                border-color: #00f0ff;
            }
        """)
        self.ssid = ssid
        self.password = password
        self.setup_ui()

    def generate_qr_pixmap(self, target_size=190):
        wifi_str = f"WIFI:T:WPA;S:{self.ssid};P:{self.password};;"
        try:
            import qrcode
            qr = qrcode.QRCode(box_size=8, border=2)
            qr.add_data(wifi_str)
            qr.make(fit=True)
            matrix = qr.get_matrix()

            dim = len(matrix)
            img = QtGui.QImage(dim, dim, QtGui.QImage.Format_RGB32)
            img.fill(QtGui.QColor(255, 255, 255))
            for y, row in enumerate(matrix):
                for x, val in enumerate(row):
                    if val:
                        img.setPixelColor(x, y, QtGui.QColor(10, 15, 20))

            scale = max(1, target_size // dim)
            scaled_dim = dim * scale
            return QtGui.QPixmap.fromImage(img).scaled(
                scaled_dim, scaled_dim, QtCore.Qt.KeepAspectRatio, QtCore.Qt.FastTransformation
            )
        except Exception:
            pix = QtGui.QPixmap(target_size, target_size)
            pix.fill(QtGui.QColor(255, 255, 255))
            p = QtGui.QPainter(pix)
            p.setPen(QtGui.QColor(0, 0, 0))
            p.drawText(pix.rect(), QtCore.Qt.AlignCenter, "QR Code unavailable\n(install python3-qrcode)")
            p.end()
            return pix

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        # Header Title
        title_box = QtWidgets.QVBoxLayout()
        title_box.setSpacing(3)
        title = QtWidgets.QLabel("Share Hotspot")
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #f0f6fc;")
        
        subtitle = QtWidgets.QLabel("Scan the QR code or use the credentials below")
        subtitle.setAlignment(QtCore.Qt.AlignCenter)
        subtitle.setStyleSheet("font-size: 12px; color: #8b949e;")
        
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        layout.addLayout(title_box)

        # White QR Code Card
        qr_card = QtWidgets.QFrame()
        qr_card.setObjectName("qr_card")
        qr_card.setFixedSize(220, 220)
        qr_layout = QtWidgets.QVBoxLayout(qr_card)
        qr_layout.setAlignment(QtCore.Qt.AlignCenter)
        qr_layout.setContentsMargins(0, 0, 0, 0)

        qr_label = QtWidgets.QLabel()
        qr_label.setPixmap(self.generate_qr_pixmap(190))
        qr_label.setAlignment(QtCore.Qt.AlignCenter)
        qr_layout.addWidget(qr_label)
        layout.addWidget(qr_card, alignment=QtCore.Qt.AlignCenter)

        # Credentials Details Card
        det_card = QtWidgets.QFrame()
        det_card.setObjectName("details_card")
        det_layout = QtWidgets.QVBoxLayout(det_card)
        det_layout.setContentsMargins(14, 12, 14, 12)
        det_layout.setSpacing(10)

        # SSID Row
        r1 = QtWidgets.QHBoxLayout()
        s_box = QtWidgets.QVBoxLayout()
        s_box.setSpacing(1)
        s_title = QtWidgets.QLabel("NETWORK NAME (SSID)")
        s_title.setStyleSheet("font-size: 9px; color: #8b949e; font-weight: 700; letter-spacing: 0.5px;")
        s_val = QtWidgets.QLabel(self.ssid)
        s_val.setStyleSheet("font-size: 13px; font-weight: bold; color: #00f0ff;")
        s_box.addWidget(s_title)
        s_box.addWidget(s_val)
        r1.addLayout(s_box)
        r1.addStretch()

        self.copy_s_btn = QtWidgets.QPushButton("Copy SSID")
        self.copy_s_btn.setProperty("class", "copy_btn")
        self.copy_s_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.copy_s_btn.clicked.connect(self._copy_ssid)
        r1.addWidget(self.copy_s_btn)
        det_layout.addLayout(r1)

        # Divider
        sep = QtWidgets.QFrame()
        sep.setFrameShape(QtWidgets.QFrame.HLine)
        sep.setStyleSheet("background-color: #21262d; max-height: 1px; border: none;")
        det_layout.addWidget(sep)

        # Password Row
        r2 = QtWidgets.QHBoxLayout()
        p_box = QtWidgets.QVBoxLayout()
        p_box.setSpacing(1)
        p_title = QtWidgets.QLabel("PASSCODE")
        p_title.setStyleSheet("font-size: 9px; color: #8b949e; font-weight: 700; letter-spacing: 0.5px;")
        p_val = QtWidgets.QLabel(self.password)
        p_val.setStyleSheet("font-size: 13px; font-weight: bold; color: #f0f6fc; font-family: monospace;")
        p_box.addWidget(p_title)
        p_box.addWidget(p_val)
        r2.addLayout(p_box)
        r2.addStretch()

        self.copy_p_btn = QtWidgets.QPushButton("Copy Passcode")
        self.copy_p_btn.setProperty("class", "copy_btn")
        self.copy_p_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.copy_p_btn.clicked.connect(self._copy_pass)
        r2.addWidget(self.copy_p_btn)
        det_layout.addLayout(r2)

        layout.addWidget(det_card)

        # Done Button
        done_btn = QtWidgets.QPushButton("Done")
        done_btn.setCursor(QtCore.Qt.PointingHandCursor)
        done_btn.setStyleSheet("""
            QPushButton {
                background-color: #21262d;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 10px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #30363d;
                color: #ffffff;
            }
        """)
        done_btn.clicked.connect(self.accept)
        layout.addWidget(done_btn)

    def _copy_ssid(self):
        QtWidgets.QApplication.clipboard().setText(self.ssid)
        self.copy_s_btn.setText("✓ Copied")
        QtCore.QTimer.singleShot(1500, lambda: self.copy_s_btn.setText("Copy SSID"))

    def _copy_pass(self):
        QtWidgets.QApplication.clipboard().setText(self.password)
        self.copy_p_btn.setText("✓ Copied")
        QtCore.QTimer.singleShot(1500, lambda: self.copy_p_btn.setText("Copy Passcode"))


class AdvancedSettingsDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setWindowTitle("Hotspot Settings")
        self.setFixedSize(450, 480)
        self.setup_ui()
        
    def setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0d1117;
                color: #f0f6fc;
                font-family: 'Segoe UI', Cantarell, Roboto, sans-serif;
            }
            QLabel {
                color: #f0f6fc;
            }
            QLineEdit {
                background-color: #161b22;
                color: #ffffff;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #00f0ff;
                background-color: #1b212c;
            }
            QCheckBox {
                color: #8b949e;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid #30363d;
                background-color: #161b22;
            }
            QCheckBox::indicator:hover {
                border: 1px solid #00f0ff;
            }
            QCheckBox::indicator:checked {
                background-color: #00f0ff;
                border: 1px solid #00f0ff;
            }
        """)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(24, 24, 24, 24)

        # Header Title
        title_box = QtWidgets.QHBoxLayout()
        icon_lbl = QtWidgets.QLabel("⚙️")
        icon_lbl.setStyleSheet("font-size: 20px;")
        title_label = QtWidgets.QLabel("Hotspot Configuration")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #f0f6fc;")
        title_box.addWidget(icon_lbl)
        title_box.addWidget(title_label)
        title_box.addStretch()
        layout.addLayout(title_box)

        sub_label = QtWidgets.QLabel("Configure the network name and security passphrase for your hotspot.")
        sub_label.setWordWrap(True)
        sub_label.setStyleSheet("color: #8b949e; font-size: 12px; margin-bottom: 4px;")
        layout.addWidget(sub_label)

        # Form Card
        form_card = QtWidgets.QFrame()
        form_card.setObjectName("form_card")
        form_card.setStyleSheet("""
            QFrame#form_card {
                background-color: #161b22;
                border: 1px solid #21262d;
                border-radius: 8px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
        """)
        form_layout = QtWidgets.QVBoxLayout(form_card)
        form_layout.setContentsMargins(14, 14, 14, 14)
        form_layout.setSpacing(12)

        # SSID input
        ssid_label = QtWidgets.QLabel("Network Name (SSID)")
        ssid_label.setStyleSheet("color: #00f0ff; font-weight: 600; font-size: 12px;")
        self.ssid_input = QtWidgets.QLineEdit()
        self.ssid_input.setText(HOTSPOT_NAME)
        self.ssid_input.setPlaceholderText("Enter hotspot name")
        form_layout.addWidget(ssid_label)
        form_layout.addWidget(self.ssid_input)

        # Password input
        pass_label = QtWidgets.QLabel("WPA2 Password (min. 8 characters)")
        pass_label.setStyleSheet("color: #00f0ff; font-weight: 600; font-size: 12px;")
        self.password_input = QtWidgets.QLineEdit()
        self.password_input.setText(HOTSPOT_PASSWORD)
        self.password_input.setPlaceholderText("Enter at least 8 characters")
        self.password_input.setEchoMode(QtWidgets.QLineEdit.Password)
        form_layout.addWidget(pass_label)
        form_layout.addWidget(self.password_input)

        # Show password checkbox
        self.show_password_check = QtWidgets.QCheckBox("Reveal password characters")
        self.show_password_check.toggled.connect(self.toggle_password_visibility)
        form_layout.addWidget(self.show_password_check)

        layout.addWidget(form_card)

        # Adapter info badge
        adapter_box = QtWidgets.QFrame()
        adapter_box.setObjectName("adapter_box")
        adapter_box.setStyleSheet("""
            QFrame#adapter_box {
                background-color: #131720;
                border: 1px solid #21262d;
                border-radius: 6px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
        """)
        adapter_layout = QtWidgets.QHBoxLayout(adapter_box)
        adapter_layout.setContentsMargins(10, 8, 10, 8)
        
        info_txt = f"🌐 WAN: <b style='color:#f0f6fc'>{INTERNET_ADAPTER}</b>   |   📡 AP: <b style='color:#f0f6fc'>{HOTSPOT_ADAPTER}</b>"
        adapter_lbl = QtWidgets.QLabel(info_txt)
        adapter_lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
        adapter_layout.addWidget(adapter_lbl)
        layout.addWidget(adapter_box)

        # Status / Error label
        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #ff5577; font-size: 12px; font-weight: 500;")
        layout.addWidget(self.status_label)

        layout.addStretch()

        # Action Buttons
        button_layout = QtWidgets.QHBoxLayout()
        button_layout.setSpacing(12)
        
        self.cancel_btn = QtWidgets.QPushButton("Cancel")
        self.cancel_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #21262d;
                color: #c9d1d9;
                border: 1px solid #30363d;
                padding: 10px 18px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #30363d;
                color: #ffffff;
            }
        """)
        self.cancel_btn.clicked.connect(self.reject)

        self.save_btn = QtWidgets.QPushButton("Save Changes")
        self.save_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #00f0ff;
                color: #0d1117;
                border: none;
                padding: 10px 22px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #33f3ff;
            }
            QPushButton:pressed {
                background-color: #00c0cc;
            }
        """)
        self.save_btn.clicked.connect(self.save_settings)

        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.save_btn)
        layout.addLayout(button_layout)
    
    def toggle_password_visibility(self, checked):
        if checked:
            self.password_input.setEchoMode(QtWidgets.QLineEdit.Normal)
        else:
            self.password_input.setEchoMode(QtWidgets.QLineEdit.Password)
    
    def save_settings(self):
        new_ssid = self.ssid_input.text().strip()
        new_password = self.password_input.text().strip()
        
        if not new_ssid:
            self.status_label.setText("⚠️ SSID cannot be empty")
            return
        
        if not new_password:
            self.status_label.setText("⚠️ Password cannot be empty")
            return
        
        if len(new_password) < 8:
            self.status_label.setText("⚠️ Password must be at least 8 characters")
            return
        
        # Create script to update configuration
        script_content = f"""#!/bin/bash
# Update hotspot configuration
echo "Updating hotspot configuration..."
echo "HOTSPOT_NAME={new_ssid}" > {CONFIG_FILE}
echo "HOTSPOT_PASSWORD={new_password}" >> {CONFIG_FILE}
echo "INTERNET_ADAPTER={INTERNET_ADAPTER}" >> {CONFIG_FILE}
echo "HOTSPOT_ADAPTER={HOTSPOT_ADAPTER}" >> {CONFIG_FILE}
echo "Configuration updated successfully"
"""
        
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
                f.write(script_content)
                script_path = f.name
            
            os.chmod(script_path, 0o755)
            result = self.parent.run_as_root([script_path])
            
            try:
                os.unlink(script_path)
            except:
                pass
            
            if result.returncode == 0:
                global HOTSPOT_NAME, HOTSPOT_PASSWORD
                HOTSPOT_NAME = new_ssid
                HOTSPOT_PASSWORD = new_password
                
                # Update parent's UI credentials card
                if hasattr(self.parent, "update_credentials_display"):
                    self.parent.update_credentials_display()

                if self.parent.circular_btn.is_running:
                    QtWidgets.QMessageBox.information(
                        self, "Restart Required", 
                        "Hotspot configuration updated.\n\n"
                        "Please restart the hotspot for changes to take effect."
                    )
                
                self.accept()
            else:
                self.status_label.setText(f"Failed to update configuration: {result.stderr}")
                
        except Exception as e:
            self.status_label.setText(f"Error: {str(e)}")


class HotspotManager(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hotspot Manager")
        self.resize(540, 730)
        self.setMinimumSize(480, 640)
        
        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QtGui.QIcon(ICON_PATH))

        self.is_authenticated = False
        self.password_revealed = False

        self.apply_theme()
        self.setup_ui()
        
        # Periodic device scan & status check
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_devices)
        self.timer.start(5000)

        # Initial check
        QtCore.QTimer.singleShot(150, self.update_devices)

    def apply_theme(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #0d1117;
                color: #f0f6fc;
                font-family: 'Segoe UI', Cantarell, Roboto, 'Helvetica Neue', sans-serif;
            }
            #power_card, #cred_card, #devices_card {
                background-color: #161b22;
                border: 1px solid #21262d;
                border-radius: 10px;
            }
            #wan_chip, #ap_chip, #ip_chip {
                background-color: #161b22;
                border: 1px solid #283344;
                border-radius: 6px;
            }
            QTableWidget {
                background-color: #161b22;
                border: 1px solid #21262d;
                border-radius: 8px;
                gridline-color: #21262d;
                outline: none;
            }
            QTableWidget::item {
                padding: 8px 12px;
                border-bottom: 1px solid #21262d;
                color: #f0f6fc;
                font-size: 13px;
            }
            QTableWidget::item:selected {
                background-color: #1f2e42;
                color: #00f0ff;
            }
            QHeaderView::section {
                background-color: #12161f;
                color: #8b949e;
                padding: 8px 12px;
                border: none;
                border-bottom: 1px solid #30363d;
                font-weight: 600;
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            QScrollBar:vertical {
                background: #161b22;
                width: 8px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #30363d;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #00f0ff;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

    def setup_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setSpacing(14)
        main_layout.setContentsMargins(24, 20, 24, 20)

        # 1. Top Header Bar
        header_layout = QtWidgets.QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        title_box = QtWidgets.QVBoxLayout()
        title_box.setSpacing(2)
        
        app_title = QtWidgets.QLabel("HOTSPOT MANAGER")
        app_title.setStyleSheet("font-size: 18px; font-weight: 800; color: #f0f6fc; letter-spacing: 1.5px;")
        
        subtitle = QtWidgets.QLabel("Linux Wireless Access Point")
        subtitle.setStyleSheet("font-size: 12px; color: #8b949e; font-weight: 500;")
        
        title_box.addWidget(app_title)
        title_box.addWidget(subtitle)
        header_layout.addLayout(title_box)
        
        header_layout.addStretch()

        # Status Badge Pill in Header
        self.status_pill = QtWidgets.QLabel("● OFFLINE")
        self.status_pill.setStyleSheet("""
            QLabel {
                background-color: #21262d;
                color: #8b949e;
                font-size: 11px;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 12px;
                border: 1px solid #30363d;
                letter-spacing: 0.5px;
            }
        """)
        header_layout.addWidget(self.status_pill)

        # Settings icon button in header
        self.header_settings_btn = QtWidgets.QPushButton("⚙️")
        self.header_settings_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.header_settings_btn.setToolTip("Open Hotspot Settings")
        self.header_settings_btn.setStyleSheet("""
            QPushButton {
                background-color: #21262d;
                border: 1px solid #30363d;
                border-radius: 6px;
                font-size: 14px;
                padding: 6px 10px;
            }
            QPushButton:hover {
                background-color: #30363d;
                border: 1px solid #00f0ff;
            }
        """)
        self.header_settings_btn.clicked.connect(self.show_advanced_settings)
        header_layout.addWidget(self.header_settings_btn)

        main_layout.addLayout(header_layout)

        # 2. Network Interface & IP Chips Row
        chips_layout = QtWidgets.QHBoxLayout()
        chips_layout.setSpacing(10)

        # WAN Chip
        wan_chip = QtWidgets.QFrame()
        wan_chip.setObjectName("wan_chip")
        wan_layout = QtWidgets.QVBoxLayout(wan_chip)
        wan_layout.setContentsMargins(10, 8, 10, 8)
        wan_layout.setSpacing(2)
        wan_title = QtWidgets.QLabel("WAN / INTERNET")
        wan_title.setStyleSheet("font-size: 10px; color: #8b949e; font-weight: 700; letter-spacing: 0.5px;")
        self.wan_val = QtWidgets.QLabel(f"🌐 {INTERNET_ADAPTER}")
        self.wan_val.setStyleSheet("font-size: 12px; color: #f0f6fc; font-weight: 600;")
        wan_layout.addWidget(wan_title)
        wan_layout.addWidget(self.wan_val)
        chips_layout.addWidget(wan_chip, 1)

        # AP Interface Chip
        ap_chip = QtWidgets.QFrame()
        ap_chip.setObjectName("ap_chip")
        ap_layout = QtWidgets.QVBoxLayout(ap_chip)
        ap_layout.setContentsMargins(10, 8, 10, 8)
        ap_layout.setSpacing(2)
        ap_title = QtWidgets.QLabel("HOTSPOT ADAPTER")
        ap_title.setStyleSheet("font-size: 10px; color: #8b949e; font-weight: 700; letter-spacing: 0.5px;")
        self.ap_val = QtWidgets.QLabel(f"📡 {HOTSPOT_ADAPTER}")
        self.ap_val.setStyleSheet("font-size: 12px; color: #f0f6fc; font-weight: 600;")
        ap_layout.addWidget(ap_title)
        ap_layout.addWidget(self.ap_val)
        chips_layout.addWidget(ap_chip, 1)

        # Gateway IP Chip
        ip_chip = QtWidgets.QFrame()
        ip_chip.setObjectName("ip_chip")
        ip_layout = QtWidgets.QVBoxLayout(ip_chip)
        ip_layout.setContentsMargins(10, 8, 10, 8)
        ip_layout.setSpacing(2)
        ip_title = QtWidgets.QLabel("GATEWAY IP")
        ip_title.setStyleSheet("font-size: 10px; color: #8b949e; font-weight: 700; letter-spacing: 0.5px;")
        self.ip_val = QtWidgets.QLabel("⚡ 10.42.0.1")
        self.ip_val.setStyleSheet("font-size: 12px; color: #00f0ff; font-weight: 600;")
        ip_layout.addWidget(ip_title)
        ip_layout.addWidget(self.ip_val)
        chips_layout.addWidget(ip_chip, 1)

        main_layout.addLayout(chips_layout)

        # 3. Main Power Control & Status Card
        power_card = QtWidgets.QFrame()
        power_card.setObjectName("power_card")
        power_layout = QtWidgets.QVBoxLayout(power_card)
        power_layout.setContentsMargins(16, 20, 16, 18)
        power_layout.setSpacing(12)
        power_layout.setAlignment(QtCore.Qt.AlignCenter)

        # Glowing Power Button
        self.circular_btn = GlowingPowerButton()
        self.circular_btn.clicked.connect(self.toggle_hotspot)
        power_layout.addWidget(self.circular_btn, alignment=QtCore.Qt.AlignCenter)

        # Status text below button
        self.status_detail = QtWidgets.QLabel("Hotspot is stopped. Press to broadcast.")
        self.status_detail.setAlignment(QtCore.Qt.AlignCenter)
        self.status_detail.setWordWrap(True)
        self.status_detail.setStyleSheet("color: #8b949e; font-size: 13px; font-weight: 500; padding: 0 10px;")
        power_layout.addWidget(self.status_detail)

        main_layout.addWidget(power_card)

        # 4. Hotspot Credentials Card with single "Share Hotspot" action
        self.cred_card = QtWidgets.QFrame()
        self.cred_card.setObjectName("cred_card")
        cred_layout = QtWidgets.QHBoxLayout(self.cred_card)
        cred_layout.setContentsMargins(18, 14, 18, 14)
        cred_layout.setSpacing(14)

        # SSID Section
        s_box = QtWidgets.QVBoxLayout()
        s_box.setSpacing(2)
        s_head = QtWidgets.QLabel("BROADCAST NETWORK (SSID)")
        s_head.setStyleSheet("font-size: 10px; color: #8b949e; font-weight: 700; letter-spacing: 0.8px;")
        self.ssid_display = QtWidgets.QLabel(HOTSPOT_NAME)
        self.ssid_display.setStyleSheet("font-size: 15px; font-weight: bold; color: #00f0ff;")
        s_box.addWidget(s_head)
        s_box.addWidget(self.ssid_display)
        cred_layout.addLayout(s_box)

        cred_layout.addStretch()

        # Single Share Hotspot Button
        self.share_btn = QtWidgets.QPushButton("Share Hotspot 📱")
        self.share_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.share_btn.setToolTip("Authenticate to view passcode and QR code")
        self.share_btn.setStyleSheet("""
            QPushButton {
                background-color: #21262d;
                color: #f0f6fc;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 9px 18px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #30363d;
                color: #00f0ff;
                border-color: #00f0ff;
            }
            QPushButton:pressed {
                background-color: #161b22;
            }
        """)
        self.share_btn.clicked.connect(self.open_share_hotspot_modal)
        cred_layout.addWidget(self.share_btn)

        main_layout.addWidget(self.cred_card)

        # 5. Connected Devices Card
        devices_card = QtWidgets.QFrame()
        devices_card.setObjectName("devices_card")
        devices_card_layout = QtWidgets.QVBoxLayout(devices_card)
        devices_card_layout.setContentsMargins(14, 12, 14, 14)
        devices_card_layout.setSpacing(10)

        # Header with Devices Count Badge
        dev_header = QtWidgets.QHBoxLayout()
        dev_title = QtWidgets.QLabel("CONNECTED CLIENTS")
        dev_title.setStyleSheet("font-size: 11px; font-weight: 700; color: #8b949e; letter-spacing: 0.8px;")
        
        self.dev_count_pill = QtWidgets.QLabel("0 devices")
        self.dev_count_pill.setStyleSheet("""
            QLabel {
                background-color: #21262d;
                color: #8b949e;
                font-size: 11px;
                font-weight: 600;
                padding: 3px 8px;
                border-radius: 10px;
                border: 1px solid #30363d;
            }
        """)
        dev_header.addWidget(dev_title)
        dev_header.addStretch()
        dev_header.addWidget(self.dev_count_pill)
        devices_card_layout.addLayout(dev_header)

        # Table Widget
        self.devices_table = QtWidgets.QTableWidget()
        self.devices_table.setColumnCount(2)
        self.devices_table.setHorizontalHeaderLabels(["IPv4 Address", "Hardware MAC"])
        self.devices_table.horizontalHeader().setStretchLastSection(True)
        self.devices_table.horizontalHeader().setDefaultSectionSize(170)
        self.devices_table.verticalHeader().setVisible(False)
        self.devices_table.setShowGrid(False)
        self.devices_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.devices_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        devices_card_layout.addWidget(self.devices_table)

        # Empty State Label
        self.empty_devices_lbl = QtWidgets.QLabel("No clients connected to this hotspot.")
        self.empty_devices_lbl.setAlignment(QtCore.Qt.AlignCenter)
        self.empty_devices_lbl.setStyleSheet("color: #484f58; font-size: 12px; padding: 16px 0;")
        devices_card_layout.addWidget(self.empty_devices_lbl)

        main_layout.addWidget(devices_card, 1)

        # 6. Bottom Settings / Advanced Action Bar
        bottom_layout = QtWidgets.QHBoxLayout()
        self.advanced_btn = QtWidgets.QPushButton("Configure Hotspot Settings ⚙️")
        self.advanced_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.advanced_btn.setStyleSheet("""
            QPushButton {
                background-color: #161b22;
                color: #c9d1d9;
                border: 1px solid #30363d;
                padding: 10px 16px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #21262d;
                border: 1px solid #00f0ff;
                color: #00f0ff;
            }
        """)
        self.advanced_btn.clicked.connect(self.show_advanced_settings)
        bottom_layout.addWidget(self.advanced_btn)
        main_layout.addLayout(bottom_layout)

    def _action_btn_style(self, compact=False):
        padding = "5px 8px" if compact else "5px 12px"
        return f"""
            QPushButton {{
                background-color: #21262d;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 5px;
                padding: {padding};
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: #30363d;
                color: #00f0ff;
                border-color: #00f0ff;
            }}
            QPushButton:pressed {{
                background-color: #161b22;
            }}
        """

    def update_credentials_display(self):
        self.ssid_display.setText(HOTSPOT_NAME)

    def open_share_hotspot_modal(self):
        """Require system authentication (Polkit), then open the Share Hotspot modal with passcode and QR code."""
        result = self.run_as_root(["true"])
        if result.returncode != 0:
            self.status_detail.setText("Authentication cancelled. Share details remain protected.")
            return

        # Restore status detail
        if self.circular_btn.is_running:
            self.status_detail.setText(f"Broadcasting '{HOTSPOT_NAME}' on {HOTSPOT_ADAPTER}")
        else:
            self.status_detail.setText("Hotspot is stopped. Press to broadcast.")

        dialog = ShareHotspotDialog(HOTSPOT_NAME, HOTSPOT_PASSWORD, parent=self)
        dialog.exec_()

    def show_advanced_settings(self):
        dialog = AdvancedSettingsDialog(self)
        dialog.exec_()

    def toggle_hotspot(self):
        if self.circular_btn.is_transitioning:
            return

        if self.circular_btn.is_running:
            self.stop_hotspot()
        else:
            self.start_hotspot()

    def run_as_root(self, command):
        """Run a command using Polkit (graphical root prompt)."""
        full_command = ["pkexec"] + command
        return subprocess.run(full_command, capture_output=True, text=True)

    def create_stop_script(self):
        """Return the installed stop script (no temporary create_ap script)."""
        return STOP_SCRIPT

    def start_hotspot(self):
        self.circular_btn.set_state(running=False, transitioning=True)
        self.status_pill.setText("● STARTING...")
        self.status_pill.setStyleSheet("""
            background-color: #3d2800;
            color: #ffab00;
            font-size: 11px;
            font-weight: bold;
            padding: 6px 12px;
            border-radius: 12px;
            border: 1px solid #ffab00;
        """)
        self.status_detail.setText("Starting hostapd and dnsmasq services...")
        QtWidgets.QApplication.processEvents()

        result = self.run_as_root(["bash", START_SCRIPT])
        if result.returncode == 0:
            self.circular_btn.set_state(running=True, transitioning=False)
            self.status_pill.setText("● ACTIVE")
            self.status_pill.setStyleSheet("""
                background-color: #042e14;
                color: #00e676;
                font-size: 11px;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 12px;
                border: 1px solid #00e676;
            """)
            self.status_detail.setText(f"Broadcasting '{HOTSPOT_NAME}' on {HOTSPOT_ADAPTER}")
            self.update_devices()
        else:
            self.circular_btn.set_state(running=False, transitioning=False)
            err = (result.stderr or result.stdout or "Process returned error").strip()
            self.status_pill.setText("● ERROR")
            self.status_pill.setStyleSheet("""
                background-color: #3b1219;
                color: #ff3366;
                font-size: 11px;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 12px;
                border: 1px solid #ff3366;
            """)
            self.status_detail.setText(f"Failed to start: {err[:60]}...")

    def stop_hotspot(self):
        """Stop the hotspot with one polished script (single auth prompt)."""
        try:
            self.circular_btn.set_state(running=True, transitioning=True)
            self.status_pill.setText("● STOPPING...")
            self.status_pill.setStyleSheet("""
                background-color: #3d2800;
                color: #ffab00;
                font-size: 11px;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 12px;
                border: 1px solid #ffab00;
            """)
            self.status_detail.setText("Shutting down hotspot services...")
            QtWidgets.QApplication.processEvents()

            result = self.run_as_root(["bash", STOP_SCRIPT])

            if result.returncode != 0 and (result.stderr or "").strip():
                self.show_stop_error([("stop_script", result.returncode, result.stdout, result.stderr)])
                return

            QtCore.QTimer.singleShot(1500, self.verify_stop_status)

        except Exception as e:
            self.show_stop_error([("script_execution", -1, "", str(e))])

    def verify_stop_status(self):
        """Verify if hotspot actually stopped after the script execution"""
        still_running = self.is_hotspot_running()
        
        if not still_running:
            self.circular_btn.set_state(running=False, transitioning=False)
            self.status_pill.setText("● OFFLINE")
            self.status_pill.setStyleSheet("""
                background-color: #21262d;
                color: #8b949e;
                font-size: 11px;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 12px;
                border: 1px solid #30363d;
            """)
            self.status_detail.setText("Hotspot is stopped. Press to broadcast.")
            self.devices_table.setRowCount(0)
            self.dev_count_pill.setText("0 devices")
            self.dev_count_pill.setStyleSheet("background-color: #21262d; color: #8b949e; border: 1px solid #30363d;")
            self.empty_devices_lbl.show()
        else:
            self.fallback_stop_method()

    def fallback_stop_method(self):
        """Fallback method if the script approach fails - uses safe commands only"""
        logs = []
        r = self.run_as_root(["bash", STOP_SCRIPT])
        logs.append(("stop_script", r.returncode, r.stdout, r.stderr))
        QtCore.QTimer.singleShot(2000, lambda: self.final_stop_verification(logs))

    def final_stop_verification(self, logs):
        """Final verification after fallback method"""
        still_running = self.is_hotspot_running()
        
        if not still_running:
            self.circular_btn.set_state(running=False, transitioning=False)
            self.status_pill.setText("● OFFLINE")
            self.status_pill.setStyleSheet("""
                background-color: #21262d;
                color: #8b949e;
                font-size: 11px;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 12px;
                border: 1px solid #30363d;
            """)
            self.status_detail.setText("Hotspot is stopped. Press to broadcast.")
            self.devices_table.setRowCount(0)
            self.dev_count_pill.setText("0 devices")
            self.dev_count_pill.setStyleSheet("background-color: #21262d; color: #8b949e; border: 1px solid #30363d;")
            self.empty_devices_lbl.show()
        else:
            self.show_stop_error(logs)

    def show_stop_error(self, logs):
        """Display detailed error information when stopping fails"""
        detailed = []
        for tag, rc, out, err in logs:
            entry = f"--- {tag} (return code: {rc}) ---"
            if out:
                entry += f"\nstdout: {out}"
            if err:
                entry += f"\nstderr: {err}"
            detailed.append(entry)

        dlg = QtWidgets.QMessageBox(self)
        dlg.setWindowTitle("Failed to Stop Hotspot")
        dlg.setIcon(QtWidgets.QMessageBox.Critical)
        dlg.setText("The hotspot could not be stopped. This might be due to:\n\n"
                   "• hostapd/dnsmasq not responding\n"
                   "• Network interface busy\n\n"
                   "Try stopping it manually from terminal with:\n"
                   f"sudo bash {STOP_SCRIPT}")
        dlg.setDetailedText("\n\n".join(detailed) or "No additional output")
        dlg.exec_()

    def is_hotspot_running(self):
        """Check for our specific hostapd + dnsmasq instances."""
        try:
            p1 = subprocess.run(["pgrep", "-f", f"hostapd {HOSTAPD_CONF}"],
                                capture_output=True, text=True)
            p2 = subprocess.run(["pgrep", "-f", f"dnsmasq --conf-file={DNSMASQ_CONF}"],
                                capture_output=True, text=True)
            return bool(p1.stdout.strip()) and bool(p2.stdout.strip())
        except Exception as e:
            print(f"Error checking hotspot status: {e}")
        return False

    def update_devices(self):
        # Refresh status based on actual running state
        current_status = self.is_hotspot_running()
        
        # Don't overwrite if we are currently mid-transition
        if not self.circular_btn.is_transitioning:
            if current_status != self.circular_btn.is_running:
                self.circular_btn.set_state(running=current_status, transitioning=False)
                
            if current_status:
                self.status_pill.setText("● ACTIVE")
                self.status_pill.setStyleSheet("""
                    background-color: #042e14;
                    color: #00e676;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 6px 12px;
                    border-radius: 12px;
                    border: 1px solid #00e676;
                """)
                self.status_detail.setText(f"Broadcasting '{HOTSPOT_NAME}' on {HOTSPOT_ADAPTER}")
            else:
                self.status_pill.setText("● OFFLINE")
                self.status_pill.setStyleSheet("""
                    background-color: #21262d;
                    color: #8b949e;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 6px 12px;
                    border-radius: 12px;
                    border: 1px solid #30363d;
                """)
                self.status_detail.setText("Hotspot is stopped. Press to broadcast.")

        if current_status:
            devices = self.get_connected_devices()
            count = len(devices)
            self.devices_table.setRowCount(count)
            self.dev_count_pill.setText(f"{count} {'device' if count == 1 else 'devices'}")
            
            if count > 0:
                self.dev_count_pill.setStyleSheet("""
                    background-color: #042e14;
                    color: #00e676;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 3px 8px;
                    border-radius: 10px;
                    border: 1px solid #00e676;
                """)
                self.empty_devices_lbl.hide()
            else:
                self.dev_count_pill.setStyleSheet("""
                    background-color: #21262d;
                    color: #8b949e;
                    font-size: 11px;
                    font-weight: 600;
                    padding: 3px 8px;
                    border-radius: 10px;
                    border: 1px solid #30363d;
                """)
                self.empty_devices_lbl.show()

            for row, device in enumerate(devices):
                item_ip = QtWidgets.QTableWidgetItem(device["IP"])
                item_mac = QtWidgets.QTableWidgetItem(device["MAC"])
                item_ip.setFont(QtGui.QFont("Consolas, DejaVu Sans Mono, monospace", 10))
                item_mac.setFont(QtGui.QFont("Consolas, DejaVu Sans Mono, monospace", 10))
                self.devices_table.setItem(row, 0, item_ip)
                self.devices_table.setItem(row, 1, item_mac)
        else:
            self.devices_table.setRowCount(0)
            self.dev_count_pill.setText("0 devices")
            self.dev_count_pill.setStyleSheet("""
                background-color: #21262d;
                color: #8b949e;
                font-size: 11px;
                font-weight: 600;
                padding: 3px 8px;
                border-radius: 10px;
                border: 1px solid #30363d;
            """)
            self.empty_devices_lbl.show()

    def get_connected_devices(self):
        """List clients actually seen on the hotspot interface."""
        devices = []
        try:
            with open("/proc/net/arp", "r") as f:
                for line in f.readlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 6 and parts[5] == AP_IF:
                        ip = parts[0]
                        mac = parts[3]
                        if mac != "00:00:00:00:00:00" and parts[2] != "0x0":
                            devices.append({"IP": ip, "MAC": mac})
        except (FileNotFoundError, OSError):
            pass
        return devices

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = HotspotManager()
    window.show()
    sys.exit(app.exec_())

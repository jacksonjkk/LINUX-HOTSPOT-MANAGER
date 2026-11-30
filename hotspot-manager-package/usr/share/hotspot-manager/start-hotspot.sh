#!/usr/bin/env bash
#
# Use the USB Realtek RTL8188EUS dongle as a Wi-Fi hotspot, sharing the
# internet connection already on wlo1.
#
# Note: we use hostapd directly instead of create_ap, because create_ap's
# channel check expects "2437 MHz [6]" while this driver reports
# "2437.0 MHz [6]" -- so create_ap rejects every channel on this adapter.
#
# Run with:  sudo bash /home/jaksonjk/setup-dongle-hotspot.sh

set -euo pipefail

# Hotspot Manager reads these values from /etc/hotspot-manager/config.conf,
# so changing SSID/password in the app's Advanced dialog takes effect here.
CONFIG_FILE="/etc/hotspot-manager/config.conf"
cfg_get() {
  [ -r "$CONFIG_FILE" ] || return 0
  grep -m1 "^$1=" "$CONFIG_FILE" 2>/dev/null | cut -d= -f2-
}

SSID="$(cfg_get HOTSPOT_NAME)";        SSID="${SSID:-jaksonjk-hotspot}"
PASSPHRASE="$(cfg_get HOTSPOT_PASSWORD)"; PASSPHRASE="${PASSPHRASE:-jaksonjk-2026}"
UPSTREAM="$(cfg_get INTERNET_ADAPTER)"; UPSTREAM="${UPSTREAM:-wlo1}"
CHANNEL="6"                      # AP channel (dongle is a separate radio)
DONGLE_DRIVER="8188eu"           # find dongle by driver, not MAC
AP_IP="10.42.0.1"
DHCP_START="10.42.0.10"
DHCP_END="10.42.0.100"

log() { printf '\n[*] %s\n' "$*"; }
die() { printf '\n[!] %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "Must be run as root: sudo bash $0"
for c in iw ip modprobe hostapd dnsmasq nft ufw sysctl nmcli; do
  command -v "$c" >/dev/null 2>&1 || die "Missing required command: $c"
done
ip link show "$UPSTREAM" >/dev/null 2>&1 || die "Upstream interface $UPSTREAM not found"

# --- 0. Clean up leftovers from earlier attempts --------------------------
log "Cleaning up previous attempts"
pkill -f 'hostapd /etc/hostapd/hotspot-dongle.conf' >/dev/null 2>&1 || true
pkill -f 'dnsmasq --conf-file=/etc/dnsmasq-hotspot-dongle.conf' >/dev/null 2>&1 || true
ip link show wlanhot >/dev/null 2>&1 && iw dev wlanhot del 2>/dev/null || true
nft delete table inet hotspot_nat >/dev/null 2>&1 || true

# --- 1. Make the dongle use the AP-capable driver --------------------------
cat > /etc/modprobe.d/99-dongle-hotspot.conf <<'EOF'
# RTL8188EUS dongle: use AP-capable DKMS 8188eu driver, not rtl8xxxu.
blacklist rtl8xxxu
install rtl8xxxu /bin/false
EOF
mkdir -p /etc/modules-load.d
printf '8188eu\n' > /etc/modules-load.d/8188eu-hotspot.conf

log "Ensuring dongle uses driver $DONGLE_DRIVER"
modprobe -r rtl8xxxu >/dev/null 2>&1 || true
sleep 1
modprobe "$DONGLE_DRIVER" || die "Failed to load $DONGLE_DRIVER driver"
sleep 2

AP_IF=""
for d in /sys/class/net/*; do
  drv=$(basename "$(readlink -f "$d/device/driver" 2>/dev/null)")
  if [ "$drv" = "$DONGLE_DRIVER" ]; then
    AP_IF=$(basename "$d")
    break
  fi
done
[ -n "$AP_IF" ] || die "Could not find an interface using driver $DONGLE_DRIVER"

PHY=$(basename "$(readlink -f "/sys/class/net/$AP_IF/phy80211" 2>/dev/null)")
[ -n "$PHY" ] || die "Could not find phy for $AP_IF"
iw "$PHY" info | grep -q '\* AP' || die "Driver on $AP_IF does not advertise AP mode"
log "Dongle: $AP_IF on $PHY, driver $DONGLE_DRIVER, AP capable"

# --- 2. Disconnect it from NetworkManager ---------------------------------
# NM auto-connects it to DigiTech HD, which prevents AP mode.
log "Disconnecting $AP_IF from NetworkManager and marking it unmanaged"
nmcli dev disconnect "$AP_IF" >/dev/null 2>&1 || true
nmcli dev set "$AP_IF" managed no >/dev/null 2>&1 || true
iw dev "$AP_IF" disconnect >/dev/null 2>&1 || true
ip addr flush dev "$AP_IF" >/dev/null 2>&1 || true
ip link set "$AP_IF" down >/dev/null 2>&1 || true
sleep 1

# --- 3. hostapd ------------------------------------------------------------
mkdir -p /etc/hostapd
cat > /etc/hostapd/hotspot-dongle.conf <<EOF
interface=$AP_IF
driver=nl80211
ssid=$SSID
hw_mode=g
channel=$CHANNEL
ieee80211n=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_passphrase=$PASSPHRASE
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
# Phones go to sleep briefly; hostapd's default 300s inactivity timeout kicks
# them off, and this Realtek driver often cannot re-associate them afterwards.
skip_inactivity_poll=1
ap_max_inactivity=3600
max_num_sta=16
EOF

# Keep the USB radio awake; autosuspend can silently kill the AP after idle.
mkdir -p /etc/udev/rules.d
cat > /etc/udev/rules.d/99-hotspot-dongle.rules <<'EOF'
ACTION=="add", SUBSYSTEM=="usb", ATTR{idVendor}=="0bda", ATTR{idProduct}=="8179", ATTR{power/autosuspend_delay_ms}="-1", ATTR{power/control}="on"
EOF
SYS=$(readlink -f "/sys/class/net/$AP_IF/device" 2>/dev/null)
if [ -n "$SYS" ]; then
  USBDEV=$(dirname "$SYS")
  echo -1 > "$USBDEV/power/autosuspend_delay_ms" 2>/dev/null || true
  echo on > "$USBDEV/power/control" 2>/dev/null || true
fi
iw dev "$AP_IF" set power_save off >/dev/null 2>&1 || true

log "Starting hostapd on $AP_IF (channel $CHANNEL)"
hostapd /etc/hostapd/hotspot-dongle.conf -B -f /var/log/hostapd-hotspot.log || die "hostapd failed to start"
sleep 2

# --- 4. Address + DHCP -----------------------------------------------------
ip link set "$AP_IF" up
ip addr add "$AP_IP/24" dev "$AP_IF" 2>/dev/null || true

cat > /etc/dnsmasq-hotspot-dongle.conf <<EOF
interface=$AP_IF
listen-address=$AP_IP
bind-interfaces
dhcp-range=$DHCP_START,$DHCP_END,255.255.255.0,24h
dhcp-authoritative
domain=hotspot.local
pid-file=/run/dnsmasq-hotspot-dongle.pid
EOF
log "Starting dnsmasq on $AP_IF"
dnsmasq --conf-file=/etc/dnsmasq-hotspot-dongle.conf

# --- 5. Forwarding + NAT ---------------------------------------------------
sysctl -w net.ipv4.ip_forward=1 >/dev/null
printf 'net.ipv4.ip_forward=1\n' > /etc/sysctl.d/99-hotspot.conf
ufw allow in on "$AP_IF" >/dev/null 2>&1 || true
ufw route allow in on "$AP_IF" out on "$UPSTREAM" >/dev/null 2>&1 || true
ufw route allow in on "$UPSTREAM" out on "$AP_IF" >/dev/null 2>&1 || true
nft add table inet hotspot_nat 2>/dev/null || true
nft flush table inet hotspot_nat 2>/dev/null || true
nft add chain inet hotspot_nat POSTROUTING '{ type nat hook postrouting priority srcnat; policy accept; }' 2>/dev/null || true
nft add rule inet hotspot_nat POSTROUTING oifname "$UPSTREAM" masquerade 2>/dev/null || true

# --- 6. Report -------------------------------------------------------------
sleep 2
log "STATUS"
echo "  SSID.......... $SSID"
echo "  Password...... $PASSPHRASE"
echo "  AP interface.. $AP_IF ($AP_IP/24), channel $CHANNEL"
echo "  Upstream...... $UPSTREAM -> $(iw dev "$UPSTREAM" link 2>/dev/null | awk -F': ' '/SSID:/{print $2}')"
echo
ip -br addr show "$AP_IF"
echo
iw dev "$AP_IF" link 2>/dev/null || true
echo
pgrep -a hostapd || echo "hostapd NOT running"
pgrep -a dnsmasq || echo "dnsmasq NOT running"
echo
nft list table inet hotspot_nat 2>/dev/null || true
echo
log "Done. Join '$SSID' with password '$PASSPHRASE'."
log "Driver switch is persistent across reboot; the hotspot itself is not yet."

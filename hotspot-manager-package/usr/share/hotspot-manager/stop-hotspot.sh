#!/usr/bin/env bash
# Stop the hotspot created by setup-dongle-hotspot.sh
set -u

echo "[*] Stopping hotspot"

pkill -f 'hostapd /etc/hostapd/hotspot-dongle.conf' >/dev/null 2>&1 && echo "  hostapd stopped" || echo "  hostapd was not running"
pkill -f 'dnsmasq --conf-file=/etc/dnsmasq-hotspot-dongle.conf' >/dev/null 2>&1 && echo "  dnsmasq stopped" || echo "  dnsmasq was not running"

nft delete table inet hotspot_nat >/dev/null 2>&1 && echo "  NAT rule removed" || true

AP_IF=""
for d in /sys/class/net/*; do
  drv=$(basename "$(readlink -f "$d/device/driver" 2>/dev/null)")
  if [ "$drv" = "8188eu" ]; then
    AP_IF=$(basename "$d")
    break
  fi
done

if [ -n "$AP_IF" ]; then
  ip addr flush dev "$AP_IF" >/dev/null 2>&1 || true
  iw dev "$AP_IF" disconnect >/dev/null 2>&1 || true
  nmcli dev set "$AP_IF" managed yes >/dev/null 2>&1 || true
  echo "  $AP_IF released back to NetworkManager"
fi

echo "[*] Done. The dongle stays on the AP-capable 8188eu driver."

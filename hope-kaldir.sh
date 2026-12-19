#!/bin/bash
# hope-kur.sh'in kurduğu her şeyi kaldırır, sistemi tabanın (Aurora) kendi hâline döndürür.
#   sudo ./hope-kaldir.sh            # /etc/hope ayarları (MYLife anahtarı) korunur
#   sudo ./hope-kaldir.sh --hepsi    # ayarlar ve /var/lib/hope verisi de silinir
set -uo pipefail
R="${HOPE_ROOT:-}"
if [ -z "$R" ] && [ "$(id -u)" -ne 0 ]; then echo "Root gerekli: sudo $0 $*"; exit 1; fi

if [ -z "$R" ]; then
  systemctl disable --now hoped.service hope-firstboot.service hope-app.service 2>/dev/null
fi
rm -f  "$R/etc/systemd/system/hoped.service" "$R/etc/systemd/system/hope-firstboot.service" "$R/etc/systemd/system/hope-app.service" \
       "$R/etc/systemd/resolved.conf.d/10-hope-cloudflare.conf" \
       "$R/etc/NetworkManager/conf.d/10-hope-dns.conf" \
       "$R/usr/local/bin/hope-open" \
       "$R/usr/local/share/applications/hope.desktop" \
       "$R/usr/local/share/icons/hicolor/512x512/apps/hope.png"
rm -rf "$R/usr/local/lib/hope" "$R/usr/local/share/hope" "$R/usr/local/share/fonts/hope" "$R/usr/local/share/sounds/hope" \
       "$R/usr/local/share/plasma/look-and-feel/org.hopeos.desktop"
[ "${1:-}" = "--hepsi" ] && rm -rf "$R/etc/hope" "$R/var/lib/hope"

if [ -z "$R" ]; then
  systemctl daemon-reload
  systemctl restart systemd-resolved NetworkManager
  fc-cache -f >/dev/null 2>&1 || true
fi
echo "✓ Hope kaldırıldı$([ "${1:-}" = "--hepsi" ] && echo " (ayarlar dahil)")"

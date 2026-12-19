#!/bin/bash
# Hope'u ÇALIŞAN bir HopeOS/Aurora'ya kurar ya da günceller — imaj derlemeden, birkaç saniyede.
# Fedora Atomic'te /usr salt okunurdur; bu yüzden dosyalar /usr/local ve /etc altına gider.
#
#   sudo ./hope-kur.sh            # kur / güncelle
#   sudo ./hope-kur.sh --tema     # + HopeOS masaüstü düzenini senin kullanıcına uygula
#
# Kod değiştikçe: git pull && sudo ./hope-kur.sh
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)/files/system"
R="${HOPE_ROOT:-}"            # test için sahte kök klasör; boşsa gerçek sistem
TEMA=0; [ "${1:-}" = "--tema" ] && TEMA=1

if [ -z "$R" ] && [ "$(id -u)" -ne 0 ]; then
  echo "Root gerekli: sudo $0 $*"; exit 1
fi

kopyala() {  # kopyala <kaynak (files/system altı)> <hedef> [izin]
  install -D -m "${3:-0644}" "$SRC/$1" "$R$2"
}

echo "▸ Hope servisi"
kopyala usr/lib/hope/hoped.py          /usr/local/lib/hope/hoped.py 0755
kopyala usr/lib/hope/hope-firstboot.sh /usr/local/lib/hope/hope-firstboot.sh 0755
kopyala usr/bin/hope-open              /usr/local/bin/hope-open 0755
for svc in hoped hope-firstboot hope-app; do
  install -d "$R/etc/systemd/system"
  sed -e 's|/usr/lib/hope/|/usr/local/lib/hope/|g' -e 's|/usr/share/hope/|/usr/local/share/hope/|g' "$SRC/usr/lib/systemd/system/$svc.service" > "$R/etc/systemd/system/$svc.service"
done

echo "▸ Hope uygulaması (gömülü)"
rm -rf "$R/usr/local/share/hope/app"
install -d "$R/usr/local/share/hope"
cp -r "$SRC/usr/share/hope/app" "$R/usr/local/share/hope/app"

echo "▸ Ayarlar"
if [ -e "$R/etc/hope/hope.json" ]; then
  echo "  /etc/hope/hope.json zaten var, korunuyor (MYLife anahtarı içinde olabilir)"
else
  kopyala etc/hope/hope.json /etc/hope/hope.json
fi

echo "▸ Cloudflare DNS"
kopyala etc/systemd/resolved.conf.d/10-hope-cloudflare.conf /etc/systemd/resolved.conf.d/10-hope-cloudflare.conf
kopyala etc/NetworkManager/conf.d/10-hope-dns.conf          /etc/NetworkManager/conf.d/10-hope-dns.conf

echo "▸ Görünüm (ikon, font, ses, uygulama, masaüstü düzeni)"
kopyala usr/share/applications/hope.desktop                 /usr/local/share/applications/hope.desktop
kopyala usr/share/icons/hicolor/512x512/apps/hope.png       /usr/local/share/icons/hicolor/512x512/apps/hope.png
kopyala usr/share/fonts/hope/hope-display.woff2             /usr/local/share/fonts/hope/hope-display.woff2
kopyala usr/share/fonts/hope/OFL.txt                        /usr/local/share/fonts/hope/OFL.txt
kopyala usr/share/sounds/hope/hope_notify.wav               /usr/local/share/sounds/hope/hope_notify.wav
LNF=plasma/look-and-feel/org.hopeos.desktop
kopyala usr/share/$LNF/metadata.json                    /usr/local/share/$LNF/metadata.json
kopyala usr/share/$LNF/contents/layouts/org.kde.plasma.desktop-layout.js /usr/local/share/$LNF/contents/layouts/org.kde.plasma.desktop-layout.js
[ -n "$R" ] && { echo "✓ Test kökü: $R"; exit 0; }

echo "▸ Servisler"
fc-cache -f /usr/local/share/fonts/hope >/dev/null || true
gtk-update-icon-cache -f /usr/local/share/icons/hicolor >/dev/null 2>&1 || true
systemctl daemon-reload
systemctl enable --now systemd-resolved.service >/dev/null
systemctl restart systemd-resolved NetworkManager
systemctl enable hope-firstboot.service >/dev/null
systemctl start --no-block hope-firstboot.service
systemctl enable hoped.service >/dev/null
systemctl restart hoped.service
systemctl enable hope-app.service >/dev/null
systemctl restart hope-app.service

if [ "$TEMA" = 1 ] && [ -n "${SUDO_USER:-}" ]; then
  echo "▸ Masaüstü düzeni ($SUDO_USER)"
  U=$(id -u "$SUDO_USER")
  runuser -u "$SUDO_USER" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$U/bus" \
    lookandfeeltool -a org.hopeos.desktop --resetLayout || echo "  uygulanamadı; Sistem Ayarları → Genel Görünüm → HopeOS"
fi

sleep 2
echo
systemctl is-active --quiet hope-app && echo "✓ Hope uygulaması: http://127.0.0.1:4960/" || echo "✗ hope-app çalışmıyor: journalctl -u hope-app"
systemctl is-active --quiet hoped && echo "✓ hoped çalışıyor" || { echo "✗ hoped çalışmıyor:"; journalctl -u hoped -n 20 --no-pager; exit 1; }
resolvectl status | grep -q "cloudflare-dns.com" && echo "✓ DNS: Cloudflare (şifreli)" || echo "✗ DNS ayarı görünmüyor: resolvectl status"
echo "Durum: cat /run/hope/status.json   Kayıt: journalctl -fu hoped"

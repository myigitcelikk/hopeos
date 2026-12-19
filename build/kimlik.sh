#!/bin/bash
# Sistemin kimliği: her yerde "HopeOS" görünsün (Aurora'nın adı, logosu ve güncelleme adresi yerine).
set -euo pipefail
REF="ghcr.io/myigitcelikk/hopeos"

# /usr/lib/os-release: ad ve logo HopeOS; ID=fedora (ISO aracı ve paket araçları ona bakar), sürüm numaraları kalır
python3 - "$REF" <<'PY'
import re, sys
ref = sys.argv[1]
yol = "/usr/lib/os-release"
satirlar = open(yol, encoding="utf-8").read().splitlines()
surum = next((s.split("=", 1)[1].strip('"') for s in satirlar if s.startswith("VERSION_ID=")), "")
eski_id = next((s.split("=", 1)[1].strip('"') for s in satirlar if s.startswith("ID=")), "fedora")
benzer = next((s.split("=", 1)[1].strip('"') for s in satirlar if s.startswith("ID_LIKE=")), "").split()
benzer = [x for x in [eski_id] + benzer if x != "fedora"] + ["fedora"]
yeni = {
    # Kurulum ISO'sunu üreten araç yalnızca bildiği dağıtımları tanır ("aurora-45" değil "fedora-45");
    # ekranda görünen ad yine HopeOS (NAME/PRETTY_NAME)
    "ID": "fedora",
    "ID_LIKE": " ".join(dict.fromkeys(benzer)),
    "NAME": "HopeOS",
    "PRETTY_NAME": f"HopeOS {surum}".strip(),
    "LOGO": "hope",
    "DEFAULT_HOSTNAME": "hopeos",
    "HOME_URL": "https://github.com/myigitcelikk/hopeos",
    "SUPPORT_URL": "https://github.com/myigitcelikk/hopeos",
    "BUG_REPORT_URL": "https://github.com/myigitcelikk/hopeos/issues",
    "VARIANT": "HopeOS",
    "VARIANT_ID": "hopeos",
}
cikti = []
for s in satirlar:
    k = s.split("=", 1)[0]
    if k in yeni:
        continue
    cikti.append(s)
cikti += [f'{k}="{v}"' for k, v in yeni.items()]
open(yol, "w", encoding="utf-8").write("\n".join(cikti) + "\n")

# Universal Blue'nun güncelleme araçları imajın adresini buradan okur: güncellemeler bizden gelsin
import json, os
bilgi = "/usr/share/ublue-os/image-info.json"
if os.path.exists(bilgi):
    d = json.load(open(bilgi))
    d.update({"image-name": "hopeos", "image-vendor": "myigitcelikk",
              "image-ref": f"ostree-unverified-registry:{ref}", "image-tag": "latest"})
    json.dump(d, open(bilgi, "w"), indent=2)
PY

# KDE "Bu Sistem Hakkında": logo ve adres
install -d /etc/xdg
cat > /etc/xdg/kcm-about-distrorc <<'INI'
[General]
LogoPath=/usr/share/icons/hicolor/512x512/apps/hope.png
Website=https://github.com/myigitcelikk/hopeos
Variant=Aurora tabanlı
INI

# Yeni kullanıcılar HopeOS masaüstü düzeniyle başlasın
python3 - <<'PY'
yol = "/etc/xdg/kdeglobals"
import os
satirlar = open(yol, encoding="utf-8").read().splitlines() if os.path.exists(yol) else []
cikti, bolum, yazildi = [], None, False
for s in satirlar:
    if s.startswith("["):
        if bolum == "[KDE]" and not yazildi:
            cikti.append("LookAndFeelPackage=org.hopeos.desktop"); yazildi = True
        bolum = s.strip()
    if bolum == "[KDE]" and s.startswith("LookAndFeelPackage="):
        continue
    cikti.append(s)
if not yazildi:
    if bolum != "[KDE]":
        cikti += ["", "[KDE]"]
    cikti.append("LookAndFeelPackage=org.hopeos.desktop")
open(yol, "w", encoding="utf-8").write("\n".join(cikti) + "\n")
PY

echo "hopeos" > /etc/hostname 2>/dev/null || true

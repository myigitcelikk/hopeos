# HopeOS

Hope sistemi gömülü Linux dağıtımı. **Aurora** (Universal Blue: Fedora Atomic + KDE Plasma) üstüne kurulur.
Güncellemeler ve sürücüler Aurora'dan gelir; Hope'a ait her şey bu repodadır. Sistem her yerde "HopeOS"
adıyla ve Hope logosuyla görünür, kendi kurulum ISO'su vardır ve güncellemeleri bu repodan alır.

## Kurulum (laptop)

1. GitHub → **Actions** → en son başarılı `hopeos-build` çalıştırması → **Artifacts** → `HopeOS-…iso` indir.
2. ISO'yu USB'ye yaz (Fedora Media Writer ya da Rufus, "DD modu").
3. Laptopu USB'den aç; kurulumda dil, disk ve kullanıcı seç. **Seçilen disk silinir.**
4. Kurulumdan sonra sistem güncellemeleri `ghcr.io/myigitcelikk/hopeos:latest`'ten kendisi alır.

Yeni ISO için: `git tag v0.x.y && git push origin v0.x.y` (ya da Actions'tan elle, "ISO" işaretli).

## İçinde ne var

| Parça | Dosya |
|---|---|
| HopeOS kimliği (ad, logo, "Bu Sistem Hakkında", güncelleme adresi, varsayılan masaüstü) | `build/kimlik.sh` |
| Kurulum ISO ayarı (etkileşimli kurulum) | `disk_config/iso.toml` |
| Cloudflare DNS (1.1.1.1, şifreli DNS-over-TLS, modemin DNS'i yok sayılır) | `files/system/etc/systemd/resolved.conf.d/`, `etc/NetworkManager/conf.d/` |
| Hope servisi `hoped` (root, kullanıcı kapatamaz, her açılışta başlar) | `files/system/usr/lib/hope/hoped.py`, `hoped.service` |
| Hope ayarları (oyun sınırı, oyun listesi, MYLife adresi) | `files/system/etc/hope/hope.json` |
| "Hope'yi aç" uygulaması, ikon, Hope fontu, bildirim sesi | `usr/bin/hope-open`, `usr/share/...` |
| Masaüstü düzeni (üst bar + ortalı dock) | `usr/share/plasma/look-and-feel/org.hopeos.desktop/` |
| İlk açılışta Brave kurulumu | `usr/lib/hope/hope-firstboot.sh` |

## Geliştirirken (ISO beklemeden, saniyeler içinde)

Kurulu HopeOS'ta: `git clone https://github.com/myigitcelikk/hopeos.git && cd hopeos && sudo ./hope-kur.sh`,
değişiklikten sonra `git pull && sudo ./hope-kur.sh`. Dosyalar `/etc` ve `/usr/local`'a gider.

## Oyun sınırı nasıl çalışıyor

- Steam/Proton ile açılan **her** oyunu otomatik tanır (listeye eklemeye gerek yok); Steam dışı oyunlar için `game_processes`.
- Yarı sınıra 30 dk kala, yarı sınırda, sınır dolunca ve sonra 15 dakikada bir sağ üstte bildirim.
- **Oyunu asla kapatmaz, küçültmez, odağı çalmaz.** Windows'taki gibi Hope'un oyun sırasında kapanmasına gerek yok: Linux'ta çekirdek seviyesi anti-cheat yok.
- Durum `/run/hope/status.json`'da; biten oyun oturumları MYLife sunucusuna gönderilmek üzere kuyruğa yazılır.

## Test

`python tests/test_hoped.py`: Linux gerekmez, Windows'ta da ~10 sn'de çalışır. Sahte /proc, sahte bildirim ve sahte MYLife sunucusuyla oyun algılama, sınır bildirimleri, durum dosyası ve senkronu dener.

## Bilinen eksikler / sıradakiler

- MYLife sunucusunda `POST /api/hope/game-sessions` uç noktası henüz yok; şimdilik oturumlar `/var/lib/hope/pending_sessions.jsonl`'da birikir.
- Masaüstündeki saat + "Günaydın, Mehmet Yiğit" + "Bugün kendin için ne yaptın?" widget'ı henüz yok (Plasma widget'ı olarak yazılacak). Mockup'ta saat 22:46 iken "Günaydın" yazıyor: widget saate göre selam vermeli.
- Kredi/baraj kilidi, görev modu, site engeli (`process_guard`, `lock_screen`) henüz taşınmadı; şu an sadece oyun sınırı var.
- `dns=none` yüzünden otel/okul Wi-Fi giriş sayfaları (captive portal) açılmayabilir.

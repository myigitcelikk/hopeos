# HopeOS

Hope sistemi gömülü, oyun dostu Linux dağıtımı. **Bazzite** üstüne kurulur
(Fedora Atomic + KDE Plasma + Steam + Proton hazır gelir). Sıfırdan dağıtım
yazmak yerine bunun üstüne kendi katmanımızı koyuyoruz: güncellemeler, sürücüler
ve Steam/Proton Bazzite'ten gelir; Hope'a ait her şey bu repodadır. İmaj `Containerfile`'dan derlenir (yerelde: `podman build -t hopeos .`).

## İçinde ne var

| Parça | Dosya |
|---|---|
| Cloudflare DNS (1.1.1.1, şifreli DNS-over-TLS, modemin DNS'i yok sayılır) | `files/system/etc/systemd/resolved.conf.d/`, `etc/NetworkManager/conf.d/` |
| Steam + Proton ("wine" dediğin şey) | Bazzite'te hazır |
| Hope servisi `hoped` (root, kullanıcı kapatamaz, her açılışta başlar) | `files/system/usr/lib/hope/hoped.py`, `hoped.service` |
| Hope ayarları (oyun sınırı, hatırlatma aralığı, oyun listesi, MYLife adresi) | `files/system/etc/hope/hope.json` |
| "Hope'yi aç" uygulaması, ikon, Hope fontu, bildirim sesi | `usr/bin/hope-open`, `usr/share/...` |
| Masaüstü düzeni (üst bar + ortalı dock) | `usr/share/plasma/look-and-feel/org.hopeos.desktop/` |

## Oyun sınırı nasıl çalışıyor

- Steam/Proton ile açılan **her** oyunu otomatik tanır (listeye eklemeye gerek yok); Steam dışı oyunlar için `game_processes`.
- Yarı sınıra 30 dk kala, yarı sınırda, sınır dolunca ve sonra 15 dakikada bir sağ üstte bildirim.
- **Oyunu asla kapatmaz, küçültmez, odağı çalmaz.** Windows'taki gibi Hope'un oyun sırasında kapanmasına gerek yok: Linux'ta çekirdek seviyesi anti-cheat yok.
- Durum `/run/hope/status.json`'da; biten oyun oturumları MYLife sunucusuna gönderilmek üzere kuyruğa yazılır.

## Derleme ve kurulum

1. Bu klasörü GitHub'a yükle. `.github/workflows/build.yml` imajı her push'ta ve her sabah derleyip `ghcr.io/<kullanıcı>/hopeos` olarak yayınlar. İlk derlemeden sonra GitHub → Packages → hopeos → Package settings → **Public** yap (laptop şifresiz çekebilsin).
2. Laptopa önce normal Bazzite kur (NVIDIA ise `bazzite-nvidia`), sonra:
   ```
   sudo bootc switch ghcr.io/<kullanıcı>/hopeos:latest
   ```
3. Yeniden başlat. Kontrol: `systemctl status hoped`, `resolvectl status`.

## Test

`python tests/test_hoped.py`: Linux gerekmez, Windows'ta da ~10 sn'de çalışır. Sahte /proc, sahte bildirim ve sahte MYLife sunucusuyla oyun algılama, sınır bildirimleri, durum dosyası ve senkronu dener.

## Bilinen eksikler / sıradakiler

- MYLife sunucusunda `POST /api/hope/game-sessions` uç noktası henüz yok; şimdilik oturumlar `/var/lib/hope/pending_sessions.jsonl`'da birikir.
- Masaüstündeki saat + "Günaydın, Mehmet Yiğit" + "Bugün kendin için ne yaptın?" widget'ı henüz yok (Plasma widget'ı olarak yazılacak). Mockup'ta saat 22:46 iken "Günaydın" yazıyor: widget saate göre selam vermeli.
- Kredi/baraj kilidi, görev modu, site engeli (`process_guard`, `lock_screen`) henüz taşınmadı; şu an sadece oyun sınırı var.
- Steam'in "Oyun Modu"nda (gamescope oturumu) KDE bildirimleri görünmez; bildirimler masaüstü modunda çalışır.
- `dns=none` yüzünden otel/okul Wi-Fi giriş sayfaları (captive portal) açılmayabilir.

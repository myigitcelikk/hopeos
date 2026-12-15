#!/usr/bin/python3
"""hoped — HopeOS sistem servisi (root olarak çalışır, kullanıcı kapatamaz).

Windows'taki game_watch.ps1'in Linux karşılığı, ama işletim sisteminin içinde:
  - Oyunları /proc üzerinden algılar: Steam/Proton ile açılan HER oyun (SteamGameId
    ortam değişkeni) + hope.json içindeki game_processes listesi.
  - Günlük oyun süresini sayar, gece yarısı sıfırlar.
  - Yarı sınıra yaklaşınca, yarı sınırda, sınır dolunca ve sonra her N dakikada
    sağ üstte bildirim gösterir.
  - OYUNU ASLA KAPATMAZ, odağı çalmaz, oyunu küçültmez. Linux'ta çekirdek seviyesi
    anti-cheat olmadığı için Hope oyun sırasında kapanmak zorunda değil.
  - Durumu /run/hope/status.json'a yazar (masaüstü widget'ı ve MYLife bunu okur).
  - Biten oyun oturumlarını /var/lib/hope/pending_sessions.jsonl kuyruğuna yazar,
    mylife_url ayarlıysa MYLife sunucusuna gönderir.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime

# HOPE_* ortam değişkenleri sadece test içindir (root olmadan, geçici klasörde çalıştırmak için)
CONFIG_PATH = os.environ.get("HOPE_CONFIG", "/etc/hope/hope.json")
STATE_DIR = os.environ.get("HOPE_STATE_DIR", "/var/lib/hope")
STATE_PATH = os.path.join(STATE_DIR, "state.json")
QUEUE_PATH = os.path.join(STATE_DIR, "pending_sessions.jsonl")
RUN_DIR = os.environ.get("HOPE_RUN_DIR", "/run/hope")
PROC = os.environ.get("HOPE_PROC", "/proc")
# İmajda /usr/share, hope-kur.sh ile kurulunca /usr/local/share altında olur
SOUND = next((p for p in ("/usr/share/sounds/hope/hope_notify.wav", "/usr/local/share/sounds/hope/hope_notify.wav")
              if os.path.exists(p)), "")
STATUS_PATH = os.path.join(RUN_DIR, "status.json")

DEFAULTS = {
    "game_limit_minutes": 180,
    "game_reminder_minutes": 15,
    "pre_half_minutes": 30,
    "half_limit_bonus_points": 25,
    "poll_seconds": 5,
    "game_processes": ["overwatch.exe"],
    "ignore_steam_app_ids": ["0", "769"],  # 769 = Steam'in kendi yardımcı süreci
    "mylife_url": "",
    "mylife_token": "",
}


def log(msg):
    print(f"[hoped] {msg}", flush=True)


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except FileNotFoundError:
        log(f"{CONFIG_PATH} yok, varsayılanlar kullanılıyor")
    except Exception as e:  # bozuk ayar dosyası servisi düşürmesin
        log(f"ayar okunamadı: {e}")
    cfg["game_processes"] = [g.lower() for g in cfg["game_processes"]]
    return cfg


def atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        st = {}
    today = date.today().isoformat()
    if st.get("day") != today:
        st = {"day": today, "game_seconds": 0.0, "flags": {}, "last_reminder": 0.0}
    return st


# ---------------------------------------------------------------- oyun algılama

def _read(path, mode="r"):
    try:
        with open(path, mode) as f:
            return f.read()
    except Exception:
        return None


def running_game(cfg):
    """Çalışan oyunun adını döndürür, yoksa None."""
    for pid in os.listdir(PROC):
        if not pid.isdigit():
            continue
        base = os.path.join(PROC, pid)
        cmd = _read(base + "/cmdline", "rb")
        if not cmd:
            continue
        exe = cmd.split(b"\0", 1)[0].decode("utf-8", "replace")
        name = exe.replace("\\", "/").rsplit("/", 1)[-1].lower()
        # comm 15 karakterle kesildiği için cmdline'daki tam adı kullanıyoruz
        if name in cfg["game_processes"]:
            return name
        # Proton/Wine altında çalışan Windows oyunu: .exe ve SteamGameId taşır
        if not name.endswith(".exe"):
            continue
        env = _read(base + "/environ", "rb")
        if not env:
            continue
        for item in env.split(b"\0"):
            if item.startswith(b"SteamGameId="):
                appid = item.split(b"=", 1)[1].decode()
                if appid and appid not in cfg["ignore_steam_app_ids"]:
                    return name
    return None


# ---------------------------------------------------------------- bildirim

def graphical_users():
    """Grafik oturumu açık kullanıcıların (uid, isim) listesi."""
    users = set()
    try:
        out = subprocess.run(
            ["loginctl", "list-sessions", "--no-legend", "-o", "json"],
            capture_output=True, text=True, timeout=5,
        ).stdout
        for s in json.loads(out or "[]"):
            sid = s.get("session")
            t = subprocess.run(
                ["loginctl", "show-session", str(sid), "-p", "Type", "-p", "Active", "--value"],
                capture_output=True, text=True, timeout=5,
            ).stdout.split()
            if t[:1] and t[0] in ("wayland", "x11") and "yes" in t:
                users.add((int(s["uid"]), s["user"]))
    except Exception as e:
        log(f"oturumlar okunamadı: {e}")
    return users


def notify(title, body, sticky=False):
    """Sağ üstte bildirim. Odak çalmaz, oyunu küçültmez; KDE bildirimi oyunun
    üstünde küçük bir kart olarak görünür. sticky=True ise kullanıcı kapatana
    kadar kalır (sınır doldu mesajı için)."""
    for uid, user in graphical_users():
        env = {
            "DBUS_SESSION_BUS_ADDRESS": f"unix:path=/run/user/{uid}/bus",
            "XDG_RUNTIME_DIR": f"/run/user/{uid}",
            "HOME": __import__("pwd").getpwuid(uid).pw_dir,
            "PATH": "/usr/bin:/bin",
        }
        args = [
            "runuser", "-u", user, "--", "notify-send",
            "--app-name=Hope", "--icon=hope",
            "-h", "string:desktop-entry:hope",
            "-h", f"string:sound-file:{SOUND}",
            "-u", "normal", "-t", "0" if sticky else "12000",
            title, body,
        ]
        try:
            subprocess.run(args, env=env, timeout=10, check=False)
        except Exception as e:
            log(f"bildirim gönderilemedi ({user}): {e}")


# ---------------------------------------------------------------- MYLife senkron

def queue_session(game, seconds):
    rec = {"game": game, "seconds": round(seconds), "ended": datetime.now().astimezone().isoformat(timespec="seconds")}
    with open(QUEUE_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def flush_queue(cfg):
    url = cfg.get("mylife_url")
    if not url or not os.path.exists(QUEUE_PATH):
        return
    with open(QUEUE_PATH, encoding="utf-8") as f:
        lines = [l for l in f if l.strip()]
    if not lines:
        return
    body = json.dumps({"sessions": [json.loads(l) for l in lines]}).encode()
    req = urllib.request.Request(
        url.rstrip("/") + "/api/hope/game-sessions", data=body, method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {cfg.get('mylife_token', '')}"},
    )
    try:
        urllib.request.urlopen(req, timeout=8)
        os.remove(QUEUE_PATH)
    except Exception as e:
        log(f"MYLife'a gönderilemedi, sonra tekrar denenecek: {e}")


# ---------------------------------------------------------------- ana döngü

def fmt(sec):
    m = int(sec // 60)
    return f"{m // 60} sa {m % 60} dk" if m >= 60 else f"{m} dk"


def check_thresholds(cfg, st, now):
    used = st["game_seconds"]
    limit = cfg["game_limit_minutes"] * 60
    half = limit / 2
    flags = st["flags"]

    if not flags.get("pre_half") and half - cfg["pre_half_minutes"] * 60 <= used < half:
        flags["pre_half"] = True
        notify("Yarı sınıra az kaldı", f"{fmt(half - used)} sonra yarı sınırdasın. Orada bırakırsan yarın +{cfg['half_limit_bonus_points']} puan.")
    if not flags.get("half") and used >= half:
        flags["half"] = True
        notify("Yarı sınır doldu", f"Bugün {fmt(used)} oynadın. Şimdi bırakırsan bonus senin.")
    if not flags.get("full") and used >= limit:
        flags["full"] = True
        st["last_reminder"] = now
        notify("Oyun sınırı doldu", f"Bugünkü {fmt(limit)} bitti. Oyunun kapatılmayacak, karar senin.", sticky=True)
    elif flags.get("full") and now - st["last_reminder"] >= cfg["game_reminder_minutes"] * 60:
        st["last_reminder"] = now
        notify("Hâlâ oyundasın", f"Sınırın {fmt(used - limit)} üstündesin. Oyunu kapatmayı düşün.")


def main():
    os.makedirs(STATE_DIR, exist_ok=True)
    os.makedirs(RUN_DIR, exist_ok=True)
    cfg = load_config()
    st = load_state()
    current, session_start = None, None
    last = time.monotonic()
    last_flush = 0.0  # 0 = bir sonraki turda gönder
    log("başladı")

    while True:
        time.sleep(cfg["poll_seconds"])
        mono = time.monotonic()
        dt = min(mono - last, cfg["poll_seconds"] * 3)  # uyku/askıya almadan dönüşte sayma
        last = mono

        if st["day"] != date.today().isoformat():
            cfg = load_config()  # her gün ayarları yeniden oku
            st = load_state()

        game = running_game(cfg)
        if game:
            st["game_seconds"] += dt
            if current != game:
                if current:
                    queue_session(current, mono - session_start)
                current, session_start = game, mono
                log(f"oyun başladı: {game}")
            check_thresholds(cfg, st, time.time())
        elif current:
            queue_session(current, mono - session_start)
            log(f"oyun bitti: {current} ({fmt(mono - session_start)})")
            current = None
            last_flush = 0.0  # biten oturumu hemen gönder

        atomic_write(STATE_PATH, st)
        atomic_write(STATUS_PATH, {
            "day": st["day"],
            "game": current,
            "game_seconds": round(st["game_seconds"]),
            "game_limit_seconds": cfg["game_limit_minutes"] * 60,
            "updated": datetime.now().isoformat(timespec="seconds"),
        })

        if not current and (last_flush == 0.0 or mono - last_flush > 60):
            last_flush = mono
            flush_queue(cfg)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)

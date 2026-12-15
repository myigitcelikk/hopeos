"""hoped testleri — Linux gerekmez, Windows'ta da çalışır:  python tests/test_hoped.py

Sahte bir /proc klasörü, sahte bildirim ve sahte MYLife sunucusuyla servisin
oyun algılamasını, sınır bildirimlerini, durum dosyasını ve senkronu dener.
Sınır saniyelere indirildiği için tamamı ~10 saniye sürer.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="hope-test-")
PROC = os.path.join(TMP, "proc")
os.makedirs(PROC)
os.environ.update(
    HOPE_PROC=PROC,
    HOPE_CONFIG=os.path.join(TMP, "hope.json"),
    HOPE_STATE_DIR=os.path.join(TMP, "state"),
    HOPE_RUN_DIR=os.path.join(TMP, "run"),
)
sys.path.insert(0, os.path.join(ROOT, "files", "system", "usr", "lib", "hope"))
import hoped  # noqa: E402

NOTES = []
hoped.notify = lambda title, body, sticky=False: NOTES.append((title, sticky))
hoped.log = lambda msg: None


def add_proc(pid, cmd, env=None):
    d = os.path.join(PROC, str(pid))
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "cmdline"), "wb") as f:
        f.write(cmd.encode() + b"\0--flag\0")
    with open(os.path.join(d, "environ"), "wb") as f:
        f.write(b"\0".join(f"{k}={v}".encode() for k, v in (env or {}).items()) + b"\0")


def clear_proc():
    shutil.rmtree(PROC)
    os.makedirs(PROC)


class Received(BaseHTTPRequestHandler):
    bodies = []

    def do_POST(self):
        n = int(self.headers["Content-Length"])
        Received.bodies.append((self.path, self.headers["Authorization"], json.loads(self.rfile.read(n))))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


class OyunAlgilama(unittest.TestCase):
    def setUp(self):
        clear_proc()
        self.cfg = hoped.load_config()

    def test_oyun_yokken_none(self):
        add_proc(1, "/usr/lib/systemd/systemd")
        add_proc(2, "/usr/bin/plasmashell")
        add_proc(3, "/usr/bin/steam", {"SteamGameId": "0"})
        self.assertIsNone(hoped.running_game(self.cfg))

    def test_proton_listede_olan(self):
        add_proc(10, r"Z:\home\deck\.steam\steamapps\common\Overwatch\Overwatch.exe")
        self.assertEqual(hoped.running_game(self.cfg), "overwatch.exe")

    def test_listede_olmayan_steam_oyunu(self):
        add_proc(20, r"C:\Program Files\Hollow\Hollow.exe", {"SteamGameId": "367520"})
        self.assertEqual(hoped.running_game(self.cfg), "hollow.exe")

    def test_steam_yardimci_surecleri_sayilmaz(self):
        add_proc(30, r"C:\Steam\steamwebhelper.exe", {"SteamGameId": "769"})
        add_proc(31, r"C:\windows\system32\winedevice.exe")  # SteamGameId yok
        self.assertIsNone(hoped.running_game(self.cfg))

    def test_bozuk_surec_coker_mi(self):
        os.makedirs(os.path.join(PROC, "40"))  # cmdline yok (süreç o an bitti)
        os.makedirs(os.path.join(PROC, "self"))
        self.assertIsNone(hoped.running_game(self.cfg))


class GunDegisimi(unittest.TestCase):
    def test_dunku_durum_sifirlanir(self):
        os.makedirs(hoped.STATE_DIR, exist_ok=True)
        with open(hoped.STATE_PATH, "w") as f:
            json.dump({"day": "2000-01-01", "game_seconds": 9999, "flags": {"full": True}, "last_reminder": 5}, f)
        st = hoped.load_state()
        self.assertEqual(st["game_seconds"], 0)
        self.assertEqual(st["flags"], {})


class UctanUca(unittest.TestCase):
    """Servisi gerçekten çalıştırır: oyun açılır, sınır dolar, oyun kapanır, MYLife'a gider."""

    def test_tam_dongu(self):
        srv = HTTPServer(("127.0.0.1", 0), Received)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        with open(hoped.CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({
                "game_limit_minutes": 0.05,      # 3 sn
                "game_reminder_minutes": 0.02,   # 1.2 sn
                "pre_half_minutes": 0.01,
                "poll_seconds": 0.2,
                "mylife_url": f"http://127.0.0.1:{srv.server_port}",
                "mylife_token": "test-token",
            }, f)
        shutil.rmtree(hoped.STATE_DIR, ignore_errors=True)
        clear_proc()
        NOTES.clear()
        Received.bodies.clear()

        threading.Thread(target=hoped.main, daemon=True).start()
        time.sleep(0.6)
        add_proc(50, r"Z:\games\Overwatch\Overwatch.exe")
        time.sleep(5)

        with open(os.path.join(hoped.RUN_DIR, "status.json"), encoding="utf-8") as f:
            status = json.load(f)
        self.assertEqual(status["game"], "overwatch.exe")
        self.assertGreaterEqual(status["game_seconds"], 4)

        clear_proc()  # oyun kapandı
        time.sleep(1.5)

        titles = [t for t, _ in NOTES]
        self.assertEqual(titles[:3], ["Yarı sınıra az kaldı", "Yarı sınır doldu", "Oyun sınırı doldu"])
        self.assertTrue(dict(NOTES)["Oyun sınırı doldu"], "sınır bildirimi kalıcı olmalı")
        self.assertIn("Hâlâ oyundasın", titles, "sınırdan sonra hatırlatma gelmeli")

        self.assertEqual(len(Received.bodies), 1, "oyun bitince MYLife'a bir kez gönderilmeli")
        path, auth, body = Received.bodies[0]
        self.assertEqual(path, "/api/hope/game-sessions")
        self.assertEqual(auth, "Bearer test-token")
        self.assertEqual(body["sessions"][0]["game"], "overwatch.exe")
        self.assertGreaterEqual(body["sessions"][0]["seconds"], 4)
        self.assertFalse(os.path.exists(hoped.QUEUE_PATH), "gönderilen kuyruk silinmeli")

        n = len(NOTES)
        time.sleep(1.5)
        self.assertEqual(len(NOTES), n, "oyun kapalıyken hatırlatma gelmemeli")
        srv.shutdown()


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)

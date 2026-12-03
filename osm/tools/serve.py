#!/usr/bin/env python3
"""Serveur local, 100 % hors ligne, pour visualiser les styles du dossier osm/.

    python3 osm/tools/serve.py            # puis http://localhost:8080/
    python3 osm/tools/serve.py --port 9000 --mbtiles osm/paris.mbtiles

Uniquement la bibliothèque standard Python. Le serveur :
  * sert les tuiles de paris.mbtiles sur /tiles/{z}/{x}/{y}.pbf ;
  * sert les styles sur /styles/<nom>.json en remplaçant « mbtiles://… » et les
    chemins relatifs des polices et du sprite par des URL absolues de ce serveur ;
  * sert le reste du dossier osm/ tel quel (viewer.html, assets/…).
"""
import argparse
import http.server
import json
import os
import re
import sqlite3
import threading

OSM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--mbtiles", default=os.path.join(OSM, "paris.mbtiles"))
    args = ap.parse_args()

    db = sqlite3.connect(f"file:{args.mbtiles}?mode=ro", uri=True, check_same_thread=False)
    lock = threading.Lock()
    meta = dict(db.execute("select name, value from metadata"))
    bounds = [float(v) for v in meta.get("bounds", "-180,-85.0511,180,85.0511").split(",")]

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=OSM, **k)

        def log_message(self, *a):
            pass

        def send(self, body, ctype, extra=()):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Access-Control-Allow-Origin", "*")
            for k, v in extra:
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            m = re.fullmatch(r"/tiles/(\d+)/(\d+)/(\d+)\.pbf", path)
            if m:
                z, x, y = map(int, m.groups())
                with lock:  # les mbtiles utilisent le schéma TMS (y inversé)
                    row = db.execute("select tile_data from tiles where zoom_level=? and tile_column=? "
                                     "and tile_row=?", (z, x, (1 << z) - 1 - y)).fetchone()
                if not row:
                    self.send_response(204)
                    self.end_headers()
                    return
                data = row[0]
                gz = [("Content-Encoding", "gzip")] if data[:2] == b"\x1f\x8b" else []
                return self.send(data, "application/x-protobuf", gz)
            m = re.fullmatch(r"/styles/([\w.-]+\.json)", path)
            if m and os.path.isfile(os.path.join(OSM, m.group(1))):
                base = f"http://{self.headers.get('Host', f'{args.host}:{args.port}')}"
                with open(os.path.join(OSM, m.group(1)), encoding="utf-8") as f:
                    style = json.load(f)
                for src in style.get("sources", {}).values():
                    if str(src.get("url", "")).startswith("mbtiles://"):
                        del src["url"]
                        src.update({"tiles": [f"{base}/tiles/{{z}}/{{x}}/{{y}}.pbf"], "bounds": bounds,
                                    "minzoom": int(meta.get("minzoom", 0)), "maxzoom": int(meta.get("maxzoom", 14))})
                for key in ("glyphs", "sprite"):
                    if isinstance(style.get(key), str) and not re.match(r"https?://", style[key]):
                        style[key] = f"{base}/{style[key]}"
                return self.send(json.dumps(style).encode(), "application/json")
            if path == "/":
                self.path = "/viewer.html"
            return super().do_GET()

    http.server.ThreadingHTTPServer.allow_reuse_address = True
    srv = http.server.ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Carte hors ligne : http://{args.host}:{args.port}/  (Ctrl+C pour arrêter)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

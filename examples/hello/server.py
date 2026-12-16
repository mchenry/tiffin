"""A minimal Tiffin-ready app: a Flask server that follows the Tiffin runtime contract
(TIFFIN_HOST / TIFFIN_PORT / TIFFIN_DATA), used to prove the packaging pipeline end to end.

It serves a page and a /hello endpoint that writes to the writable data dir, so a packaged
build demonstrates both bundled read-only assets and a writable Application Support dir."""

import os
import sys

from flask import Flask, jsonify, send_from_directory

import tiffin_keys

HERE = os.path.dirname(os.path.abspath(__file__))
# Bundled read-only assets live under PyInstaller's _MEIPASS when frozen, else beside this file.
BASE = getattr(sys, "_MEIPASS", HERE)
WEB = os.path.join(BASE, "web")
# All writable state goes here. Tiffin sets TIFFIN_DATA to ~/Library/Application Support/<App>.
DATA = os.environ.get("TIFFIN_DATA") or os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)

app = Flask(__name__)

# First-run key wizard: until this key is set, Tiffin serves a setup page in place of the app.
REQUIRED_KEYS = {"DEMO_API_KEY": "Demo API key"}
tiffin_keys.install(app, REQUIRED_KEYS, app_name="Hello")


@app.route("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.route("/hello")
def hello():
    log = os.path.join(DATA, "hits.txt")
    with open(log, "a", encoding="utf-8") as fh:
        fh.write("hi\n")
    with open(log, encoding="utf-8") as fh:
        hits = sum(1 for _ in fh)
    key = tiffin_keys.get("DEMO_API_KEY") or ""
    masked = (key[:3] + "…" + key[-2:]) if len(key) > 6 else ("set" if key else "unset")
    return jsonify({"message": "Hello from a Tiffin-packaged app!", "hits": hits,
                    "data": DATA, "demo_api_key": masked})


def main():
    host = os.environ.get("TIFFIN_HOST", "127.0.0.1")
    port = int(os.environ.get("TIFFIN_PORT", "8130"))
    print(f"hello: http://{host}:{port}", flush=True)
    app.run(host=host, port=port, threaded=True)


if __name__ == "__main__":
    main()

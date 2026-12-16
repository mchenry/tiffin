"""Tiffin first-run key wizard — vendored into a Tiffin-ready app with `tiffin vendor`.

A packaged app declares the API keys it needs; until they're set, Tiffin serves a setup page so
the user can paste their own. Keys are stored in TIFFIN_DATA/keys.json (mode 0600, never inside
the read-only app bundle) and read back via get(). Zero dependencies beyond Flask, which the host
app already uses.

Usage in the app's server:

    import tiffin_keys
    tiffin_keys.install(app, {"LUMEN_API_KEY": "NCSA Lumen key",
                              "ELEVENLABS_API_KEY": "ElevenLabs key"}, app_name="Miles")
    ...
    key = tiffin_keys.get("LUMEN_API_KEY")   # env wins (dev), else the saved value
"""

import json
import os
import stat

from flask import Blueprint, Response, redirect, request


def data_dir() -> str:
    d = os.environ.get("TIFFIN_DATA") or os.path.join(os.path.expanduser("~"), ".tiffin-dev")
    os.makedirs(d, exist_ok=True)
    return d


def _store_path() -> str:
    return os.path.join(data_dir(), "keys.json")


def _load_store() -> dict:
    try:
        with open(_store_path(), encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, dict) else {}
    except Exception:                                    # noqa: BLE001
        return {}


def get(name: str):
    """Effective value for a key: the process environment wins (handy in dev), else the saved store."""
    return os.environ.get(name) or _load_store().get(name) or None


def save(mapping: dict):
    """Merge non-empty values into the store (0600) and into the live environment (so the running
    app sees them without a restart). Empty values are ignored, so blank fields keep existing keys."""
    store = _load_store()
    for k, v in mapping.items():
        v = (v or "").strip()
        if v:
            store[k] = v
            os.environ[k] = v
    path = _store_path()
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(store, fh)
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass


def missing(required) -> list:
    return [k for k in required if not get(k)]


def _esc(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def render(required: dict, app_name: str) -> str:
    rows = []
    for name, label in required.items():
        ph = "•••••••• saved — leave blank to keep" if get(name) else "Paste your key"
        rows.append(
            f'<label>{_esc(label)}'
            f'<input type="password" name="{_esc(name)}" placeholder="{_esc(ph)}" autocomplete="off" spellcheck="false"></label>')
    fields = "\n".join(rows)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Set up {_esc(app_name)}</title>
<style>
  :root {{ --bg:#0d1117; --panel:#161b22; --line:#273040; --ink:#e8edf4; --muted:#8b97a7; --accent:#3b82f6; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center;
         background:var(--bg); color:var(--ink); font-family:-apple-system,system-ui,sans-serif; padding:24px; }}
  form {{ width:100%; max-width:440px; background:var(--panel); border:1px solid var(--line);
          border-radius:16px; padding:28px; }}
  h1 {{ margin:0 0 6px; font-size:1.5rem; }}
  .sub {{ margin:0 0 22px; color:var(--muted); font-size:.92rem; line-height:1.4; }}
  label {{ display:block; margin-bottom:16px; font-size:.9rem; color:var(--muted); }}
  input {{ width:100%; margin-top:6px; padding:12px 14px; font-size:1rem; color:var(--ink);
           background:var(--bg); border:1px solid var(--line); border-radius:10px; }}
  input:focus {{ outline:none; border-color:var(--accent); }}
  button {{ width:100%; margin-top:8px; padding:13px; font:inherit; font-size:1.02rem; font-weight:600;
            color:#fff; background:var(--accent); border:none; border-radius:10px; cursor:pointer; }}
  .foot {{ margin-top:16px; font-size:.78rem; color:var(--muted); text-align:center; line-height:1.4; }}
</style></head><body>
<form method="post" action="/tiffin/setup">
  <h1>Set up {_esc(app_name)}</h1>
  <p class="sub">Paste the API keys {_esc(app_name)} needs to run. They're stored only on this
     computer and never leave it.</p>
  {fields}
  <button type="submit">Save &amp; continue</button>
  <div class="foot">🔒 Saved locally in this app's data folder.</div>
</form></body></html>"""


def install(app, required: dict, app_name: str = "This app"):
    """Mount the setup flow on a Flask app and gate every request until all `required` keys are set.
    `required` maps ENV_NAME -> human label."""
    bp = Blueprint("tiffin_setup", __name__)

    @bp.route("/tiffin/setup", methods=["GET"])
    def _setup_get():
        return Response(render(required, app_name), mimetype="text/html")

    @bp.route("/tiffin/setup", methods=["POST"])
    def _setup_post():
        save({k: request.form.get(k, "") for k in required})
        return redirect("/")

    app.register_blueprint(bp)

    @app.before_request
    def _gate():
        if not missing(required):
            return None
        if request.path.startswith("/tiffin/") or request.path.startswith("/static"):
            return None
        return Response(render(required, app_name), mimetype="text/html")

    return app

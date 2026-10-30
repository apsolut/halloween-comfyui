"""Halloween scare web app: upload a selfie, pick a look, get a scary still back (Qwen-Image-Edit on Comfy Cloud).

Free runs per visitor and promo codes come out of the operator's Comfy Cloud key (COMFY_API_KEY, server side only).
State (counters, results) lives in HALLOWEEN_DATA; results and uploads are deleted after HALLOWEEN_TTL_MINUTES.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import secrets
import shutil
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw, ImageFont, ImageOps

try:  # HEIC/HEIF photos from iPhones and some Android phones
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:  # pragma: no cover
    pass

from . import comfy, workflow
from .looks import DEFAULT, LOOKS, public

WEB = Path(__file__).parent / "web"
DATA = Path(os.environ.get("HALLOWEEN_DATA", "./data"))
FREE_RUNS = int(os.environ.get("HALLOWEEN_FREE_RUNS", "3"))            # per visitor
FREE_TOTAL = int(os.environ.get("HALLOWEEN_FREE_TOTAL", "31"))         # all visitors together, then codes or own key
OWN_KEY = os.environ.get("HALLOWEEN_OWN_KEY", "1") != "0"          # 0 hides "bring your own Comfy key"
FREE_EPOCH = os.environ.get("HALLOWEEN_FREE_EPOCH", "1")               # change it to reset the free counters
FLOOR_USD = float(os.environ.get("HALLOWEEN_FLOOR_USD", "15"))         # refuse new runs below this Comfy balance
TTL_S = 60 * int(os.environ.get("HALLOWEEN_TTL_MINUTES", "1440"))
IP_PER_HOUR = int(os.environ.get("HALLOWEEN_IP_PER_HOUR", "12"))
PROXY_HOPS = int(os.environ.get("HALLOWEEN_PROXY_HOPS", "0"))
SITE_URL = os.environ.get("HALLOWEEN_SITE_URL", "").rstrip("/")
STAMP = os.environ.get("HALLOWEEN_STAMP", "")                          # site name in the corner of each result
CAPTION = os.environ.get("HALLOWEEN_CAPTION", "Have you been NICE?")   # default line across the bottom; visitors can edit or clear it
CAPTION_MAX = 40
MAX_UPLOAD = 15 * 1024 * 1024
COOKIE = "hw_v"

# cache-busting version for css/js links: changes whenever a web file changes; pages themselves are never cached
ASSET_V = hashlib.sha256(b"".join(f.read_bytes() for f in sorted(WEB.glob("*.*")))).hexdigest()[:10]
NO_CACHE = {"Cache-Control": "no-cache"}

_lock = threading.Lock()
_jobs: dict[str, dict] = {}
_ip_hits: dict[str, list[float]] = {}
_bal = {"t": 0.0, "usd": None}


# ---------------------------------------------------------------- state

def _state_file() -> Path:
    return DATA / "state.json"


def _load() -> dict:
    try:
        st = json.loads(_state_file().read_text())
    except (OSError, ValueError):
        st = {"free_used": 0, "visitors": {}, "codes": {}, "runs": 0}
    if st.get("epoch") != FREE_EPOCH:  # free pool reset; promo code counters are kept
        st.update(epoch=FREE_EPOCH, free_used=0, visitors={})
    return st


def _save(st: dict):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = _state_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(st))
    tmp.replace(_state_file())


def _codes() -> dict[str, tuple[int, int]]:
    """HALLOWEEN_PROMO_CODES="CODE:LIMIT[:PER_PERSON],..." (secret) plus HALLOWEEN_PUBLIC_CODES (plain env, for
    codes handed out publicly). NiCE:600:6 = 600 scares in total, at most 6 per person (0 or absent = no cap).
    Codes are case-sensitive: "NiCE" works, "nice" does not. Removing a code revokes it."""
    out = {}
    raw = os.environ.get("HALLOWEEN_PROMO_CODES", "") + "," + os.environ.get("HALLOWEEN_PUBLIC_CODES", "")
    for part in raw.split(","):
        bits = [b.strip() for b in part.split(":")]
        if len(bits) in (2, 3) and bits[0] and all(b.isdigit() for b in bits[1:]):
            out[bits[0]] = (int(bits[1]), int(bits[2]) if len(bits) == 3 else 0)
    return out


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def _code_user(code: str, vis: str, ip: str) -> str:
    """Per-person counter key for a code: the visitor cookie (an office shares one IP), the IP only without one."""
    return _h(code + "|" + (("v" + vis) if vis else ("ip" + ip)))


def _code_left(code: str, st: dict, vis: str = "", ip: str = "") -> int | None:
    spec = _codes().get(code.strip()) if code else None
    if spec is None:
        return None
    lim, per = spec
    left = lim - st["codes"].get(_h(code.strip()), 0)
    if per:
        left = min(left, per - st.setdefault("code_users", {}).get(_code_user(code.strip(), vis, ip), 0))
    return max(0, left)


def _client_ip(req: Request) -> str:
    if PROXY_HOPS:
        fwd = [p.strip() for p in req.headers.get("x-forwarded-for", "").split(",") if p.strip()]
        if len(fwd) >= PROXY_HOPS:
            return fwd[-PROXY_HOPS]
    return req.client.host if req.client else "?"


def _visitor(req: Request) -> str:
    v = req.cookies.get(COOKIE, "")
    return v if len(v) == 32 and v.isalnum() else ""


def _free_left(st: dict, vis: str, ip: str) -> int:
    used = max(st["visitors"].get(_h("v" + vis), 0) if vis else 0, st["visitors"].get(_h("ip" + ip), 0))
    return max(0, min(FREE_RUNS - used, FREE_TOTAL - st["free_used"]))


def _balance_ok() -> bool:
    if time.time() - _bal["t"] > 60:
        _bal["usd"], _bal["t"] = comfy.balance_usd(), time.time()
    return _bal["usd"] is None or _bal["usd"] >= FLOOR_USD


def _sweep():
    cutoff = time.time() - TTL_S
    for d in (DATA / "results", DATA / "uploads"):
        if d.exists():
            for f in d.iterdir():
                if f.stat().st_mtime < cutoff:
                    f.unlink(missing_ok=True)
    with _lock:
        for k in [k for k, j in _jobs.items() if j["created"] < cutoff]:
            _jobs.pop(k, None)


# ---------------------------------------------------------------- images

def _prepare(raw: bytes, dest: Path):
    try:
        im = Image.open(io.BytesIO(raw))
        im = ImageOps.exif_transpose(im).convert("RGB")
    except Exception:  # noqa: BLE001
        raise HTTPException(400, "That file isn't a photo we can read. Try a JPG, PNG or HEIC.")
    if min(im.size) < 256:
        raise HTTPException(400, "That photo is too small. Use one at least 256 px wide.")
    im.thumbnail((1024, 1024))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=92)  # re-encoded: no EXIF or GPS goes to Comfy


def _font(size: int):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _caption(text: str) -> str:
    """Visitor caption: one line, printable, short. Empty means no caption."""
    return " ".join("".join(c for c in text if c.isprintable()).split())[:CAPTION_MAX]


def _finish(src: Path, dest: Path, caption: str = CAPTION):
    """Bottom band: the caption on the left (the word NICE in orange), the site on the right."""
    im = Image.open(src).convert("RGB")
    if caption or STAMP:
        W, H = im.size
        band = max(48, H // 11)
        shade = Image.new("L", (1, band))
        for y in range(band):
            shade.putpixel((0, y), int(200 * (y / band) ** 1.4))
        im.paste(Image.new("RGB", (W, band), (5, 4, 8)), (0, H - band), shade.resize((W, band)))
        d = ImageDraw.Draw(im)
        pad = W // 28
        if caption:
            size = max(16, W // 19)
            while size > 12 and d.textlength(caption, font=_font(size)) > W - 2 * pad:
                size -= 2
            f = _font(size)
            x, y = pad, H - pad - d.textbbox((0, 0), caption, font=f)[3]
            for i, word in enumerate(caption.split(" ")):
                text = word if i == 0 else " " + word
                hot = word.strip("?!.,").lower() == "nice"
                d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0))
                d.text((x, y), text, font=f, fill=(255, 106, 19) if hot else (244, 239, 230))
                x += d.textlength(text, font=f)
        if STAMP:
            f = _font(max(11, W // 46))
            w = d.textlength(STAMP, font=f)
            d.text((W - pad - w, H - pad - d.textbbox((0, 0), STAMP, font=f)[3]), STAMP, font=f, fill=(170, 160, 180))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)


# ---------------------------------------------------------------- jobs

def _run(jid: str):
    j = _jobs[jid]
    out_dir = DATA / "work" / jid

    def on(rec):
        j["status"] = rec.get("status", j["status"])
    try:
        rec = comfy.run_workflow(workflow.build("{img}", [j["look"]]), {"img": [["img", "image"]]},
                                 {"img": str(DATA / "uploads" / f"{jid}.jpg")}, out_dir, key=j.pop("key", None),
                                 on_status=on)
        if rec.get("status") != "success" or not rec["outputs"]:
            raise RuntimeError(rec.get("error") or rec.get("status"))
        _finish(Path(rec["outputs"][0]), DATA / "results" / f"{jid}.jpg", j["caption"])
        j["status"], j["done"] = "done", time.time()
    except Exception as e:  # noqa: BLE001
        j["status"] = "error"
        j["error"] = ("Comfy Cloud refused your key or ran out of credits." if j["charged"] == "own" and
                      isinstance(e, comfy.ComfyError) else "The spirits refused. Your run was not counted, try again.")
        print(f"job {jid} failed: {e}", flush=True)
        _refund(j)
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)
        (DATA / "uploads" / f"{jid}.jpg").unlink(missing_ok=True)


def _refund(j: dict):
    with _lock:
        st = _load()
        k = j.get("charged")
        if k == "free":
            st["free_used"] = max(0, st["free_used"] - 1)
            for vk in j.get("vkeys", []):
                st["visitors"][vk] = max(0, st["visitors"].get(vk, 1) - 1)
        elif k and k != "own":
            st["codes"][k] = max(0, st["codes"].get(k, 1) - 1)
            users = st.setdefault("code_users", {})
            for vk in j.get("vkeys", []):
                users[vk] = max(0, users.get(vk, 1) - 1)
        _save(st)


# ---------------------------------------------------------------- app

app = FastAPI(title="Halloween scare", docs_url=None, redoc_url=None)


@app.middleware("http")
async def visitor_cookie(request: Request, call_next):
    resp = await call_next(request)
    if not _visitor(request):
        resp.set_cookie(COOKIE, uuid.uuid4().hex, max_age=86400 * 30, httponly=True, samesite="lax", secure=bool(SITE_URL))
    return resp


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config")
def config(request: Request, code: str = ""):
    st = _load()
    return {"looks": public(), "default": DEFAULT, "free_left": _free_left(st, _visitor(request), _client_ip(request)),
            "free_total": FREE_TOTAL, "free_total_left": max(0, FREE_TOTAL - st["free_used"]),
            "free_per_visitor": FREE_RUNS, "own_key": OWN_KEY, "code_left": _code_left(code, st, _visitor(request), _client_ip(request)) if code else None,
            "ttl_hours": TTL_S // 3600, "caption": CAPTION, "caption_max": CAPTION_MAX}


@app.post("/api/key/check")
def key_check(x_comfy_key: str | None = Header(None)):
    """The visitor's own Comfy Cloud key: checked here, sent again with each scare, never stored or logged."""
    key = (x_comfy_key or "").strip()
    if not OWN_KEY:
        raise HTTPException(404, "Own keys are turned off on this site.")
    if not key:
        raise HTTPException(400, "Paste your Comfy Cloud API key first.")
    try:
        comfy.check_key(key)
    except comfy.ComfyError as e:
        raise HTTPException(403, str(e))
    return {"ok": True, "balance_usd": comfy.balance_usd(key)}


@app.post("/api/scare")
async def scare(request: Request, photo: UploadFile = File(...), look: str = Form(DEFAULT), code: str = Form(""),
                consent: str = Form(""), caption: str = Form(""),
                x_comfy_key: str | None = Header(None)):
    if consent != "yes":
        raise HTTPException(400, "Please confirm it's your own photo (or you have the right to use it) and that you're 18 or older.")
    if look not in LOOKS:
        raise HTTPException(400, "Unknown look.")
    raw = await photo.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "That photo is over 15 MB.")
    ip, vis = _client_ip(request), _visitor(request)
    now = time.time()
    with _lock:
        hits = [t for t in _ip_hits.get(ip, []) if now - t < 3600]
        if len(hits) >= IP_PER_HOUR:
            raise HTTPException(429, "Too many scares from your network this hour. Come back later.")
        _ip_hits[ip] = hits + [now]
    own = (x_comfy_key or "").strip() if OWN_KEY else ""
    if not own and not _balance_ok():
        raise HTTPException(503, "The crypt is out of candles for today (free budget used up). Sorry!")
    jid = secrets.token_urlsafe(9)
    _prepare(raw, DATA / "uploads" / f"{jid}.jpg")
    with _lock:
        st = _load()
        code = "" if own else code.strip()
        left = _code_left(code, st, vis, ip) if code else None
        if code and left is None:
            (DATA / "uploads" / f"{jid}.jpg").unlink(missing_ok=True)
            raise HTTPException(403, "That code isn't valid.")
        if own:
            charged, vkeys = "own", []
        elif code and left > 0:
            charged = _h(code)
            st["codes"][charged] = st["codes"].get(charged, 0) + 1
            vkeys = [_code_user(code, vis, ip)]  # per-person count for this code (refunded with the code)
            users = st.setdefault("code_users", {})
            users[vkeys[0]] = users.get(vkeys[0], 0) + 1
        elif _free_left(st, vis, ip) > 0:
            charged, vkeys = "free", [_h("ip" + ip)] + ([_h("v" + vis)] if vis else [])
            st["free_used"] += 1
            for vk in vkeys:
                st["visitors"][vk] = st["visitors"].get(vk, 0) + 1
        else:
            (DATA / "uploads" / f"{jid}.jpg").unlink(missing_ok=True)
            raise HTTPException(402, "You've used all your scares on this code." if code else
                                "You've used your free scares. Got a code?")
        st["runs"] = st.get("runs", 0) + 1
        _save(st)
        _jobs[jid] = {"id": jid, "look": look, "status": "queued", "created": now, "charged": charged, "vkeys": vkeys,
                      "key": own or None, "caption": _caption(caption)}
    threading.Thread(target=_run, args=(jid,), daemon=True).start()
    threading.Thread(target=_sweep, daemon=True).start()
    return {"id": jid}


@app.get("/api/job/{jid}")
def job(jid: str):
    j = _jobs.get(jid)
    if not j:
        if (DATA / "results" / f"{jid}.jpg").exists():
            return {"id": jid, "status": "done", "image": f"/r/{jid}.jpg"}
        raise HTTPException(404, "Not found (results vanish after a day).")
    out = {"id": jid, "status": j["status"], "look": j["look"], "elapsed": round(time.time() - j["created"])}
    if j["status"] == "done":
        out["image"] = f"/r/{jid}.jpg"
    if j.get("error"):
        out["error"] = j["error"]
    return out


@app.get("/r/{name}")
def result(name: str):
    jid = name.removesuffix(".jpg")
    f = DATA / "results" / f"{jid}.jpg"
    if not jid.replace("-", "").replace("_", "").isalnum() or not f.exists():
        raise HTTPException(404)
    return FileResponse(f, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/s/{jid}", response_class=HTMLResponse)
def share(jid: str, request: Request):
    if not (DATA / "results" / f"{jid}.jpg").exists() or not jid.replace("-", "").replace("_", "").isalnum():
        return RedirectResponse("/")
    base = SITE_URL or str(request.base_url).rstrip("/")
    html = (WEB / "share.html").read_text().replace("{{IMG}}", f"{base}/r/{jid}.jpg").replace("{{URL}}", f"{base}/s/{jid}")
    return HTMLResponse(html.replace("{{BASE}}", base).replace("{{V}}", ASSET_V), headers=NO_CACHE)


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots(request: Request):
    base = SITE_URL or str(request.base_url).rstrip("/")
    return f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {base}/sitemap.xml\n"


@app.get("/sitemap.xml")
def sitemap(request: Request):
    base = SITE_URL or str(request.base_url).rstrip("/")
    xml = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           f"<url><loc>{base}/</loc><changefreq>daily</changefreq></url></urlset>")
    return Response(xml, media_type="application/xml")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    base = SITE_URL or str(request.base_url).rstrip("/")
    page = (WEB / "index.html").read_text()
    if not OWN_KEY:  # own-key UI is left out of the page entirely
        page = re.sub(r"<!--KEY-->.*?<!--/KEY-->", "", page, flags=re.S)
    return HTMLResponse(page.replace("{{BASE}}", base).replace("{{V}}", ASSET_V),
                        headers=NO_CACHE)


app.mount("/", StaticFiles(directory=WEB), name="web")


def main():
    import argparse
    import uvicorn
    ap = argparse.ArgumentParser(prog="halloween")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8791")))
    a = ap.parse_args()
    comfy.set_workflow_archive(None)
    uvicorn.run(app, host=a.host, port=a.port, proxy_headers=False)


if __name__ == "__main__":
    main()

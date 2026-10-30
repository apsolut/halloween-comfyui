# Scare Me 🎃

Scan a QR code, upload a selfie, pick a monster, get your photo back haunted.
A tiny Halloween toy built on ComfyUI with open weights only.

![looks](halloween/web/og.jpg)

## How it works

- **Model:** Qwen-Image-Edit 2511 (bf16) + Lightning 4-step LoRA, running on [Comfy Cloud](https://comfy.org) through its HTTP API.
- **Looks:** zombie, vampire, ghost, skull, werewolf, and "behind you" (your photo unchanged, with something standing behind you). Prompts are in [`halloween/looks.py`](halloween/looks.py); the graph is built in [`halloween/workflow.py`](halloween/workflow.py).
- **Speed and cost:** about 20 to 60 s per scare (up to 2 min on a cold start), about $0.01 to $0.03 per scare.
- **Privacy:** the selfie is re-encoded (EXIF and GPS dropped), sent to Comfy Cloud, and deleted as soon as the result is ready. Results are deleted after 24 h.
- **Limits:** a few free scares per visitor (cookie and IP), a global free budget, a hard stop below a Comfy Cloud balance floor, and promo codes for more.

## Run locally

```bash
python -m venv .venv && .venv/bin/pip install -e .
COMFY_API_KEY=... .venv/bin/halloween --port 8791
# open http://localhost:8791
```

Settings (env vars): `HALLOWEEN_FREE_RUNS`, `HALLOWEEN_FREE_TOTAL`, `HALLOWEEN_FLOOR_USD`, `HALLOWEEN_PROMO_CODES="CODE:LIMIT,CODE:LIMIT"`,
`HALLOWEEN_TTL_MINUTES`, `HALLOWEEN_STAMP` (text in the corner of each result), `HALLOWEEN_SITE_URL`. See [`fly.toml`](fly.toml).

## Deploy (Fly.io)

`fly.toml` describes the app (`scare-me`, region fra, 1 GB volume at `/data`). Secrets: `COMFY_API_KEY` and optionally `HALLOWEEN_PROMO_CODES`.

The printable QR poster (for https://halloween.apsolut.dev) is in [`docs/poster.png`](docs/poster.png).

Related: [Bullet Time](https://github.com/apsolut/bullet-time-comfyui), the same stack for one-shot bullet-time videos.

MIT, Aleksandar Perisic.

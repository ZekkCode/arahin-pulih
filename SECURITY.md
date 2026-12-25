# SECURITY.md

## Secrets

| Secret | Where it lives | Never |
|---|---|---|
| `KAGGLE_API_TOKEN` (or legacy `KAGGLE_KEY`), `KAGGLE_USERNAME` | `.env` in the project root (gitignored). Template: `.env.example`. | printed, logged, put in reports, pasted in chat, committed, sent anywhere except the official Kaggle API |

- Code checks only whether a secret is present (`konfigurasi.ada_rahasia`), never its value.
- `muat_env()` does not override variables already set in the environment.
- The pre-commit hook in `.githooks/` blocks commits that contain `.env`, media/model files, or
  strings that look like keys. Enable once: `git config core.hooksPath .githooks`.
- If a key leaks: revoke it at kaggle.com/settings/api (expire/delete the token), create a new one,
  update `.env`.

## Data

- Source videos are read-only for the tool. Outputs are new files.
- Kaggle uploads are **private** datasets, uploaded only after the owner agrees, and deleted from
  Kaggle after the result is downloaded (the local copy is kept).
- Nothing is uploaded anywhere else.

## Downloads

- Only models listed in `src/restore_studio/model.py`, from their official source, verified by
  size + CRC32. The tool shows source, size and licence and asks before the first download.
- Current list: DDColor ONNX (Apache-2.0), from the facefusion-assets GitHub release.

## Network surface

- CLI: outbound HTTPS only (model download, Kaggle API).
- GUI (phase 2): binds to `127.0.0.1` only; no remote access, no auth bypass toggles.

## Laptop safety

- Heavy local work only on AC power (configurable), Below Normal priority, thread cap, pause on heat
  or throttling. The tool never changes system settings (power plans, registry, GPU TDR) and never
  closes other applications.

## Ethics guardrails

- No face swap of a different person. Same-person face modes require an identity check and the
  output is labelled `[AI-face]` (planned feature).
- Watermark removal only for the owner's own marks or content they have rights to (planned).
- AI colourisation is a guess; publish it as "diwarnai AI", not as historical fact.

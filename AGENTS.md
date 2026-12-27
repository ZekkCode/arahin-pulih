# AGENTS.md — rules for AI agents working on Arahin Pulih

Product name: **Arahin Pulih** (renamed from "Restore Studio" on 2026-12-25 by the owner). Python
package `arahin_pulih`, env vars `ARAHIN_PULIH_*`, GitHub repo `ZekkCode/arahin-pulih`. Do not
reintroduce the old name. Job folders made before the rename cannot be resumed (none were kept).

This file is the source of truth for any AI agent (Claude, Codex, Gemini, …) touching this repo.
`CLAUDE.md` only points here. Read `CONTEXT.md` (what the project is) and `SECURITY.md` (what must
never happen) before changing anything. Design history and measured facts: `docs/design-decisions.md`.

## 1. Anti-hallucination rules

1. **Measured, not assumed.** Any claim about speed, hardware, temperatures, model behaviour or
   Kaggle limits must come from a measurement in this repo (`pengaturan/benchmark-lokal.json`,
   `docs/design-decisions.md` facts table, a job report in `media/laporan/`) or from a command you
   ran in this session. If you have not measured it, say "not measured" — never invent a number.
2. **Verify before saying "done".** A change to the pipeline is done only after a short real run
   (`python -m arahin_pulih jalankan <video> --mulai 30 --durasi 4`) and after looking at
   extracted frames. Report what you verified and what you did not.
3. **Do not claim features that do not exist.** Implemented steps are listed in
   `src/arahin_pulih/langkah/__init__.py` (`TERSEDIA`). Interpolation, stabilisation, face
   restoration, watermark removal, scratch repair and photo mode are **planned, not implemented**.
4. **Check APIs/flags against the installed tool** (`ffmpeg -h filter=<name>`, `kaggle <cmd> -h`,
   `pip show`) instead of recalling them. Example of a real trap: `scale_vulkan` has no lanczos.
5. **Unknown → ask or mark open.** Decisions belong to the owner. Put unresolved items in the
   "Open" section of `docs/design-decisions.md`, don't silently pick.
6. **Be honest about AI colourisation.** DDColor guesses colours; it can be wrong (e.g. orange
   trees). Never describe its output as historically accurate.

## 2. Owner-consent rules (from design decision Q5)

Automatic (no question): throttling, pausing, choosing a local engine, writing into `media/`.

**Ask the owner first** for:
- uploading anything to Kaggle or any other service, or using Kaggle GPU quota;
- deleting anything (work folders, outputs, Kaggle datasets) — prefer the Recycle Bin;
- downloading a model or binary that is not already listed in `src/arahin_pulih/model.py`;
- moving a failed Kaggle job onto the laptop (Q20);
- changing system settings (registry, drivers, power plans, TDR) — the default answer is "don't".

## 3. Hard limits (non-negotiable)

- Never modify, move or overwrite the owner's source videos. Output always goes to a new file.
- Never print, log, commit or paste secret values (`KAGGLE_API_TOKEN`, `KAGGLE_KEY`, any token). Check presence only
  (`konfigurasi.ada_rahasia`).
- Never commit `.env`, media files, models, `media/kerja`, or reports with private paths.
- No face swap of a different person's face. Same-person modes only, with identity check (Q18).
- Watermark removal only for the owner's own marks or content they have rights to (Q11).
- No Kaggle keep-alive hacks or ToS workarounds.
- GUI binds to `127.0.0.1` only.

## 4. Code conventions

- Python 3.11+ (dev machine runs 3.13). Package in `src/arahin_pulih/`, run with
  `PYTHONPATH=src python -m arahin_pulih …` or the launchers in `peluncur/`.
- **Naming:** user-facing names (folders, files, CLI subcommands/options, logs, reports, YAML
  keys) in **Indonesian**. CLI commands and options also carry an English alias (`cli.py`); add one
  when you add an option. Python identifiers follow the existing module (mostly Indonesian
  nouns/verbs, e.g. `Pekerjaan.jalankan`); keep a module consistent with itself. Comments Indonesian.
- Settings live in YAML (`pengaturan/`, `preset/`, `branding/`), never hard-coded. Titles are
  never hard-coded; they come from a branding profile or per-job options (Q13).
- Every heavy loop calls `Penjaga.periksa()`; every child process is registered with
  `Penjaga.daftarkan()` so it can be suspended on pause.
- Jobs are segment-based and resumable: write segment outputs atomically (`.part` → `os.replace`)
  and update `status.json` atomically. Never restart a job from scratch when it can resume.
- GPU code must handle device loss (see `Pewarna._ab_model`: rebuild once, then CPU) and must
  record in the report which engine actually ran.

## 5. Repo map

```
src/arahin_pulih/   package (cli, pipeline, penjaga/, mesin/, langkah/, kaggle/, laporan, benchmark)
pengaturan/           batas-aman.yaml (safety limits), benchmark-lokal.json (generated, measured)
preset/  branding/    job presets / title profiles (YAML)
peluncur/             .bat launchers (use .venv)
media/                masuk, hasil, siap-publish, kerja (resumable job dirs), laporan  — gitignored
tools/                legacy single-file tool (still works; do not break it)
docs/                 design decisions, architecture
public/               GUI static assets (index.html, gaya.css, app.js); server in src/arahin_pulih/gui/
                      GUI design rules: docs/desain-gui.md
```

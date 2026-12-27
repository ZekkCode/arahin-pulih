# CONTEXT.md — what Arahin Pulih is

## Purpose

A personal, **on-demand** tool to restore old archival video (Indonesian history footage published
on the owner's Facebook page): denoise, deflicker, AI colourise, upscale to HD, add a title/credit.
It replaces paid browser services. It runs only when the owner starts a job — never as a 24/7 service.

## Owner and machine

- Single owner, Windows 11, not admin on the machine.
- Laptop: Ryzen 5 PRO 3500U (4C/8T), Radeon Vega 8 iGPU, ~30 GB RAM.
- Cloud helper: Kaggle notebooks (NVIDIA T4) via the Kaggle API, background runs (phase 1, in progress).

## Where work runs (measured — see docs/design-decisions.md)

| Work | Laptop CPU | Laptop GPU (Vega 8) | Kaggle T4 |
|---|---|---|---|
| Colourise (DDColor ONNX) | default; 0.75 fps colour stage | DirectML 2.66 fps but **unstable** → opt-in | CUDA (planned) |
| Denoise / deflicker (ffmpeg) | default; ~3.9 fps | OpenCL works but slower (3.1 fps) | CPU of the Kaggle VM |
| Upscale + encode | default; lanczos + x264 ~8 fps | libplacebo + AMF works but slower | NVENC (planned) |

Real speed depends on other apps: during tests, Drive sync + IDE took 3–4 cores and the job
(Below Normal priority by design) dropped to ~0.25 fps.

## Pipeline (one job)

```
source video ──► ffmpeg: decode → gray → deflicker → denoise ─┐ (raw gray frames, pipe)
                                                              ▼
            Python: DDColor on keyframes (every N frames, and on scene cuts)
                    + optical-flow propagation between keyframes + temporal blend
                    + chroma soft-limit + white-text protection, only inside the film area
                                                              │ (raw BGR frames, pipe)
                                                              ▼
            ffmpeg: upscale (short side 1080) → CAS sharpen → optional grain → title → encode
                    → seg_00000.mp4, seg_00001.mp4 … (10 s each, resumable)
                                                              ▼
            concat segments + copy original audio → media/hasil/<name> - restored.mp4
            report → media/laporan/<name>-<id>.md / .json
```

Guard (`penjaga`): limits threads, lowers priority, pauses (suspends ffmpeg + stops feeding frames)
when on battery, too hot, or throttling; resumes without redoing work.

## Status

- Done: legacy tool (`tools/`), phase-1 package core (CLI, pipeline with resume, guard, CPU/DirectML
  engines, benchmark, reports, presets/branding).
- In progress: Kaggle backend. Public repo (MIT) since 2026-12-27; README in English + `README.id.md`.
- Later phases: local GUI (bilingual, browser + desktop window), interpolation (RIFE), stabilisation,
  face restoration (same-person only), scratch repair, photo mode, watermark removal.

## Outputs made so far (owner's files, never move them)

- `batavia-b&w - restored (warna).mp4` — approved by the owner.
- `singaraja-b&w - restored (warna).mp4` — 1080x1920, title "Indonesia Masa Lampau", credit "fb @IndonesiaPASt".

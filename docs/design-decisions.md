# Restore Studio — design decisions (grilling session log)

Status: **design approved (R4-1)**; phase 1 implementation in progress in `src/arahin_pulih/` (originally `src/restore_studio/`).

Last updated: 2026-12-25 (rounds 1–4 answered, benchmarks measured).

## Context (facts verified on the owner's machine)

| Fact | Value | How verified |
|---|---|---|
| CPU | AMD Ryzen 5 PRO 3500U, 4C/8T | `Win32_Processor` |
| GPU | AMD Radeon Vega 8 (integrated, 2 GB shared) | `Win32_VideoController` |
| RAM | ~30 GB | `Win32_ComputerSystem` |
| OS | Windows 11 Pro | environment |
| CPU temperature readable without admin | readable (`\Thermal Zone Information(_tz.cpuz)\Temperature`, Kelvin) **but nearly static**: 343 → 344 K after 40 s full load. Not a reliable heat signal. | `typeperf` under load, 2026-12-25 |
| CPU throttling readable | yes, `\Processor Information(_Total)\% Processor Performance`: idle 105–125 %, full load 92–99 %, ~78–80 % while other apps also loaded the CPU. Used as the **primary** heat/throttle signal. | `typeperf`, 2026-12-25 |
| GPU temperature sensor | **not valid** (`_tz.gfxz` reads ≈ -0.1 °C); iGPU shares the CPU die, use CPU temp as proxy | `Get-Counter` |
| AC / battery state readable | yes, `Win32_Battery.BatteryStatus` (2 = on AC) | `Get-CimInstance` |
| GPU load readable | yes, `\GPU Engine(*engtype_3D)\Utilization Percentage` | `Get-Counter` |
| DirectML available | yes, `onnxruntime-directml` 1.24.4 in venv `%USERPROFILE%\.video-restore\venv-dml`, provider `DmlExecutionProvider` | import test |
| Vulkan available | yes, Vulkan 1.3.260 on Vega 8 | `vulkaninfo --summary` |
| git / GitHub CLI | git 2.56, `gh` logged in as `ZekkCode` | `gh auth status` |
| DDColor speed on CPU (256 px, while another job ran) | ~7 s / keyframe | measured |
| Full CPU pipeline speed | ~1.1–1.4 fps (774×576 → 1452×1080) | measured (Batavia, 9344 frames, 1 h 52 min colour stage) |
| DDColor @256 per keyframe (idle-ish machine) | CPU 3.39 s, DirectML 1.84 s | `arahin_pulih benchmark`, 2026-12-25 |
| Colour stage on 90 real frames (keyframe every 8) | CPU 0.75 fps, DirectML 2.66 fps | profile script, 2026-12-25 |
| **DirectML stability** | **unstable**: `887A0006` "GPU will not respond" in 3 of 6 runs while other apps used the GPU. No display-driver reset event (4101) in the System log. → default colour engine stays **cpu**; DirectML is opt-in/experimental with automatic session rebuild and CPU fallback. | 2026-12-25 |
| ffmpeg denoise (nlmeans s=3.5 + deflicker), 774×576 | CPU 3.89 fps vs GPU (`nlmeans_opencl`) 3.09 fps | benchmark |
| ffmpeg upscale 1452×1080 + CAS + encode | CPU lanczos+x264 8.1 fps; GPU libplacebo+AMF 3.9 fps; CPU scale + AMF 7.0 fps | benchmark |
| `scale_vulkan` | only bilinear/nearest → not used (quality); `libplacebo` `ewa_lanczos` used for GPU mode | `ffmpeg -h filter=scale_vulkan` |
| Background apps | Google Drive sync, TeleDrive, Antigravity IDE and webviews used ~3–4 cores during tests; Restore Studio (Below Normal) got ~0.6 core → 0.25 fps. Speed depends heavily on what else runs. | per-process sampling, 2026-12-25 |

## Existing code (exists)

- `tools/restore_video.py` — CPU pipeline: ffmpeg denoise/deflicker → DDColor ONNX colourisation
  (keyframes every N frames + Farneback optical-flow propagation, temporal smoothing, scene-cut reset,
  white-text protection, chroma soft-limit, auto film-region detection) → Lanczos upscale (short side)
  + CAS sharpen → optional drawtext title/credit → x264.
- `tools/Restore-Video.bat`, `tools/Restore-Video + Judul IMP.bat`, `tools/Setup.bat`, `tools/README.md`.
- Model: `%USERPROFILE%\.video-restore\models\ddcolor.onnx` (facefusion-assets models-3.0.0, CRC32 `cab3b659`).

## Decisions (owner answered)

| # | Topic | Decision |
|---|---|---|
| Q1 | Features beyond denoise/colour/upscale/title | frame interpolation (60 fps), stabilisation, face restoration, photo restoration, watermark removal. Pluggable step architecture. |
| Q2 | How the owner triggers work | CLI + `.bat` drag-and-drop + local GUI. On-demand only, never a 24/7 service. |
| Q3 | Work split across devices | **Per video** (one job → one device). Design must allow per-scene-chunk splitting later. |
| Q4 | Laptop safety limits (defaults, configurable) | pause at CPU ≥ 85 °C, resume ≤ 75 °C; max ~75 % CPU (6/8 threads); heavy local work only on AC power (on battery: local paused, Kaggle may continue); process priority Below Normal; a "quiet" mode (2 threads, Idle priority). |
| Q5 | Autonomy | Automatic for safe actions (throttle, pause, pick local device). **Ask first** for: using Kaggle GPU quota, uploading a video, deleting anything. Ask once at job start. |
| Q6/Q14 | Kaggle data retention | Upload as **private** dataset; **auto-delete from Kaggle** after the result is downloaded; always keep the local copy (owner publishes later). Models stored once as a private Kaggle dataset. |
| Q7/Q17 | Secrets | Kaggle API credentials in project `.env` (gitignored). Commit only `.env.example` documenting each variable and how to obtain it. Never print secret values in logs/GUI. Keep `.gitignore` focused on what matters (secrets, media, models, work dirs). |
| Q8/Q16 | Version control | git + GitHub repo `ZekkCode/arahin-pulih` (created private as `restore-studio`, renamed 2026-12-25; made **public under MIT** by the owner on 2026-12-27). |
| Q9 | Agent docs | `AGENTS.md` (source of truth, English rules), `CLAUDE.md` pointing to it, `docs/` (decisions/ADR), plus context and security docs. User-facing docs in Indonesian. |
| Q10 | GUI form | Local web UI first (localhost only). Same UI opened two ways: in a browser and in a desktop app window. |
| Q11 | Generative features | Opt-in per job, outputs labelled. Watermark area: manual box in GUI; automatic detection only if feasible (optional). Face restoration: owner asked for "replace with that person's real face if possible" → **open, see Q18**. |
| Q12 | Scratch/tear/stain repair | For photos **and** video. |
| Q13 | Presets | Claude picks sensible defaults. **Titles are not hard-coded**: title/credit is per-job input or a saved branding profile (e.g. "Indonesia Masa Lampau / fb @IndonesiaPASt"), never forced by a preset. |
| Q15 | Frame interpolation | RIFE (Vulkan locally, CUDA on Kaggle), 60 fps target. |

## Decisions — round 3 (owner answered)

| # | Topic | Decision |
|---|---|---|
| Q18 | Face modes | User chooses per job: (1) generic restoration (CodeFormer/GFPGAN), (2) reference-guided restoration, (3) **same-person face replacement** (swap-based, detailed implementation). Guardrails (non-negotiable): identity-similarity check between video face and reference — reject if not the same person; opt-in; output labelled `[AI-face]`; unmodified version always kept. **No swapping in a different person's face** (deepfake). |
| Q19 | Layout | Repo root = this folder. Richer structure incl. a `public/` area (GUI static assets) and a publish-ready output folder. `.env` / `.env.example` included. User-facing names (media folders, reports, logs, presets) in **Indonesian** for easier debugging. |
| Q20 | Kaggle failure / quota | Retry once on Kaggle. If it fails again: **ask** the owner before moving to the laptop; laptop work requires AC power. Prefer **pause and resume** (continue from last finished segment), not restart → processing is segment-based with checkpoints. |
| Q21 | Reporting | Live progress in GUI + a per-job **report** (steps, device, durations, temperatures, settings, errors). Notifications optional (Windows first). |
| Q22 | Build order | Phase 1 = foundation: repo + docs + modular package + resource guard + CPU/DirectML backends + **Kaggle backend** together. Then GUI, then new features, then generative features. |
| Q23 | GUI | Bilingual UI (Indonesian + English toggle). Must not look like generic "AI slop"; use design skills. |
| Q24 | Downloads | Approved: download what is needed for the agreed features from official sources, with checksum verification. Tool shows source + size on first download of each model. |

## Decisions — round 4

| # | Topic | Decision |
|---|---|---|
| R4-1 | Start | Owner approved the design and phase 1. **Existing videos are NOT moved**; `media/` is used for new jobs only. |
| R4-2 | GPU for ffmpeg | Owner asked to move ffmpeg work to GPU where possible. Verified working on Vega 8 (2026-12-25): `d3d11va` decode, `nlmeans_opencl` and `nlmeans_vulkan` denoise, `scale_vulkan` / `libplacebo` scaling, `h264_amf` encode. Deflicker and drawtext stay on CPU. Engine must offer CPU and GPU ffmpeg modes; choose by measured benchmark, not assumption. |

| R4-3 | Engine defaults from measurements | ffmpeg mode default **cpu** on this laptop (GPU path measured slower). Colour default **cpu** (DirectML faster but unstable). Benchmark recommends a GPU engine only if it was both faster and stable. Heat guard uses throttling (`% Processor Performance`) as primary signal because the temperature sensor is nearly static. |

## Decisions — round 5 (phase 2 start)

| # | Topic | Decision |
|---|---|---|
| R5-1 | Product name | Owner renamed the product to **Arahin Pulih** (2026-12-25). Same day the owner also asked to rename the internals: package `arahin_pulih`, env `ARAHIN_PULIH_*`, repo `arahin-pulih`. Old test jobs were moved to the Recycle Bin first. |
| R5-2 | GUI architecture | stdlib `ThreadingHTTPServer` on 127.0.0.1 + static `public/`; per-session token for every POST/PUT, Host check, strict CSP. Jobs run as separate processes; GUI reads `status.json`. Manual pause = `jeda.flag` file read by the guard. Desktop window via pywebview 6.2.1 (fallback: Edge `--app`, then browser). |
| R5-3 | GUI design | "Light table" direction, film-strip progress as the single bold element. See `docs/desain-gui.md`. |

## Open

- Kaggle backend: real run needs the owner's `.env` credentials; dry-run packaging only until then.
- Owner chooses whether to close background apps (Drive sync, IDE) during long renders — tool reports it, never closes other apps itself.

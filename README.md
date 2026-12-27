<div align="center">

<img src="public/ikon.svg" width="88" alt="Arahin Pulih logo">

# Arahin Pulih

**Bring old black-and-white footage back to life — on an ordinary laptop.**

Denoise, deflicker, AI colourisation, HD upscale and titles in one resumable pipeline that
looks after your laptop while it works. No paid web service, no upload, no NVIDIA GPU required.

[![Tests](https://github.com/ZekkCode/arahin-pulih/actions/workflows/tests.yml/badge.svg)](https://github.com/ZekkCode/arahin-pulih/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2f7d4f.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3572A5.svg)](requirements.txt)
[![Platform: Windows](https://img.shields.io/badge/tested%20on-Windows%2011-0a5a9c.svg)](#quick-start-windows)
[![Colour model: DDColor](https://img.shields.io/badge/colour%20model-DDColor%20ONNX-b0532c.svg)](#acknowledgements)

**English** | [Bahasa Indonesia](README.id.md)

</div>

![Batavia harbour, Tanjung Priok: original vs Arahin Pulih](docs/gambar/batavia-pelabuhan.jpg)

| Singaraja, 1919 | Batavia, Post en Telegraaf building |
|---|---|
| ![Singaraja 1919 before and after](docs/gambar/singaraja-1919.jpg) | ![Batavia post office before and after](docs/gambar/batavia-gedung-pos.jpg) |

<sub>Frames from Indonesian archival footage restored with Arahin Pulih for the
"Indonesia Masa Lampau" page. Left: source. Right: output. Colours are an AI guess, not
historical record.</sub>

---

## Why this exists

Archive channels restore old footage every day, usually with paid browser tools that need an
upload, a subscription and a fast GPU somewhere else. Arahin Pulih ("guide it back to health")
was built to do the same job on a 2019 budget laptop (Ryzen 5 3500U, integrated Vega 8,
no NVIDIA card), from start to finish, for free.

That constraint shaped every design choice: the work must survive the laptop being closed,
unplugged or running hot, and it must still produce colour that does not flicker.

## What makes it different

| | |
|---|---|
| **Laptop guardian** | Heavy work runs only on AC power, at Below Normal priority, on at most 6 of 8 threads. When the CPU starts throttling or the charger is pulled, ffmpeg and the model are **frozen, not killed**, and resume where they stopped. |
| **Never starts over** | Every job is cut into 10-second segments with an atomic `status.json`. Power cut, crash or Ctrl+C: run the same command again and it continues from the last segment. The colour state is saved too, so colours line up across the seam. |
| **Stable colour, fewer AI calls** | DDColor runs on a keyframe every 8 frames; the frames between follow the motion with optical flow, with smoothing and scene-cut detection. On a 3,391-frame clip that was 433 model runs instead of 3,391. |
| **Understands the frame** | Finds the real film area inside letterbox bars. It colours only the picture, keeps white captions white, and can crop the bars away before the HD upscale. |
| **Self-healing GPU path** | Optional DirectML on AMD/Intel iGPUs. If the GPU hangs, the session is rebuilt once, then the job falls back to CPU, and the report records which engine really ran. |
| **Film-strip GUI** | Local bilingual (ID/EN) interface. Progress is a strip of film frames that turn from sepia to colour as segments finish. Pause, resume, stop, reports and safety settings. Closing the window does not stop the render. |
| **Reports you can check** | Every job writes a Markdown + JSON report: engine used, speed, CPU temperature range, throttling, pauses. |
| **Branding without hard-coding** | Titles and watermarks come from YAML profiles or per-job options, with position, opacity and fade. |

## How it works

```mermaid
flowchart TD
    A[Old video] --> B["ffmpeg<br/>gray, deflicker, denoise"]
    B -->|raw frames| C["DDColor ONNX<br/>keyframe every 8 frames<br/>+ optical flow"]
    C -->|raw frames| D["ffmpeg<br/>Lanczos HD upscale, sharpen,<br/>title, x264"]
    D --> E["10 s segments<br/>resumable"]
    E --> F[Restored MP4 + report]
    G(["Guardian<br/>AC power, throttling,<br/>temperature, threads"]) -.pause / resume.-> B
    G -.-> C
    G -.-> D
```

Frames stream between processes through pipes, so no huge folder of PNGs is written to disk.

## Quick start (Windows)

You need **Python 3.11+** and **ffmpeg** on `PATH` (`winget install Gyan.FFmpeg`).

```powershell
git clone https://github.com/ZekkCode/arahin-pulih.git
cd arahin-pulih
.\peluncur\Setup.bat
```

`Setup.bat` creates `.venv`, installs the pinned dependencies and runs a system check.
On the first job the tool shows the DDColor model's source, size and licence, and asks before
downloading it (980 MB, verified by size and CRC32).

Then either:

- double-click **`peluncur\Arahin Pulih.bat`** to open the GUI, or
- drag a video onto **`peluncur\Pulihkan.bat`** (denoise + colour + HD).

The result is written to `media\hasil\<name> - restored.mp4`. Your source video is never modified.

> Windows 11 is the only tested platform. The code avoids Windows-only paths where it can,
> but Linux and macOS have not been tested yet.

## Command line

```powershell
.\peluncur\_python.bat run "old.mp4"                              # restore one video
.\peluncur\_python.bat run "old.mp4" --start 30 --duration 5       # try 5 seconds first
.\peluncur\_python.bat run "old.mp4" --crop                        # crop letterbox bars
.\peluncur\_python.bat run "old.mp4" --preset vivid                # richer colour
.\peluncur\_python.bat run "old.mp4" --title "Surabaya 1930" --credit "fb @YourPage"
.\peluncur\_python.bat gui                                         # open the GUI
.\peluncur\_python.bat check                                       # check ffmpeg, GPU, model, sensors
.\peluncur\_python.bat benchmark "old.mp4"                         # measure CPU vs GPU here
```

The original command names are Indonesian (`jalankan`, `cek`, `pekerjaan`). Both languages work and
can be mixed.

| Option | Indonesian name | Meaning |
|---|---|---|
| `--preset standard\|vivid\|restore-only\|fast` | `standar\|warna-pekat\|restorasi-saja\|cepat` | recipe from `preset/`: standard, richer colour, restore without colour, fast preview |
| `--branding <profile>` | same | title profile from `branding/` |
| `--title`, `--credit` | `--judul`, `--credit` | one-off title and credit text |
| `--engine auto\|cpu\|directml\|cuda\|kaggle` | `--mesin` | colour engine |
| `--ffmpeg auto\|cpu\|gpu` | same | engine for denoise, upscale and encode |
| `--crop` | `--potong` | crop to the detected film area before upscaling |
| `--quiet` | `--diam` | quiet mode: 2 threads, idle priority |
| `--output path.mp4` | `--keluaran` | output path |

Safety limits live in `pengaturan/batas-aman.yaml`.

## Measured performance

Ryzen 5 PRO 3500U + Radeon Vega 8, measured with the built-in `benchmark` command
(see [docs/design-decisions.md](docs/design-decisions.md) for the full table).

| Stage | CPU | Integrated GPU |
|---|---|---|
| Colour stage, 90 real frames | 0.75 fps | 2.66 fps (DirectML), but hung in 3 of 6 runs, so it is opt-in |
| Denoise + deflicker, 774×576 | 3.9 fps | 3.1 fps (OpenCL) |
| Upscale to 1452×1080 + encode | 8.1 fps | 3.9 fps (libplacebo + AMF) |

A real job: a 113-second clip (3,391 frames, cropped to 1472×1080) took 81 minutes on the
CPU with no pauses and a peak CPU temperature of 74 °C, while another app was also using the
CPU. Speed depends heavily on what else is running.

## Roadmap

Implemented today: denoise, deflicker, colourisation, upscale, titles, resumable jobs, guardian,
GUI, reports.

Planned (not implemented yet):

- [ ] Kaggle T4 offload, end to end (backend written, not yet tested with a real account)
- [ ] Frame interpolation to 60 fps (RIFE)
- [ ] Stabilisation
- [ ] Scratch, dust and tear repair
- [ ] Face restoration (same person only, labelled)
- [ ] Photo mode
- [ ] Crop support in Kaggle mode

## Responsible use

- AI colourisation is a guess. Publish results as "AI-colourised", not as historical colour.
- Respect the rights of the footage you restore. Watermark removal is planned only for your
  own marks or content you have rights to.
- No face swapping of a different person. Face features will be same-person only and labelled.

## Contributing

Issues and pull requests are welcome, especially Linux/macOS testing, new presets and the
roadmap items above. Start with [CONTRIBUTING.md](CONTRIBUTING.md) or pick a
[good first issue](https://github.com/ZekkCode/arahin-pulih/labels/good%20first%20issue). [AGENTS.md](AGENTS.md) holds the project rules for humans and
AI coding agents alike (measured claims only, resumable jobs, never touch source videos).
[SECURITY.md](SECURITY.md) covers secrets and data handling.

Folders, YAML keys and logs are in Indonesian by design. The command line accepts both languages.

## Acknowledgements

- [DDColor](https://github.com/piddnad/DDColor) by Kang et al. (ICCV 2023, Apache-2.0), the colourisation model.
  The ONNX export is downloaded from the [facefusion-assets](https://github.com/facefusion/facefusion-assets) release.
- [FFmpeg](https://ffmpeg.org/), [ONNX Runtime](https://onnxruntime.ai/), [OpenCV](https://opencv.org/),
  [pywebview](https://pywebview.flowrl.com/).

Third-party licences: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE) © ZekkCode

If Arahin Pulih helps you, a star helps other people find it.

[![Star History Chart](https://api.star-history.com/svg?repos=ZekkCode/arahin-pulih&type=Date)](https://star-history.com/#ZekkCode/arahin-pulih&Date)

# Third-party notices

Arahin Pulih's own code is under the [MIT License](LICENSE). It depends on the projects below.
None of them is bundled in this repository: Python packages are installed by `pip` from
`requirements.txt`, the model is downloaded on first use (after the user agrees), and FFmpeg is
installed separately by the user.

## Python packages (installed by pip)

Versions are the pinned ones in `requirements.txt`; licences as reported by `pip show`.

| Package | Version | Licence |
|---|---|---|
| onnxruntime-directml (Windows) / onnxruntime | 1.24.4 | MIT |
| numpy | 2.5.5 | BSD-3-Clause (with 0BSD, MIT, Zlib, CC0-1.0 parts) |
| opencv-python | 5.1.0.95 | Apache-2.0 |
| PyYAML | 6.0.5 | MIT |
| psutil | 7.2.2 | BSD-3-Clause |
| kaggle | 2.2.6 | Apache-2.0 |
| pywebview | 6.2.1 | BSD-3-Clause |

## AI model (downloaded on first use)

| Model | Source | Licence |
|---|---|---|
| DDColor (ONNX export, `ddcolor.onnx`, 980,103,562 bytes, CRC32 `cab3b659`) | [facefusion/facefusion-assets](https://github.com/facefusion/facefusion-assets) release `models-3.0.0`; original model [piddnad/DDColor](https://github.com/piddnad/DDColor) | Apache-2.0 |

## External tools (installed by the user)

| Tool | Licence |
|---|---|
| [FFmpeg](https://ffmpeg.org/) (called as a separate process) | LGPL-2.1+ or GPL-2.0+, depending on the build you install |

## Fonts

Title rendering uses fonts already installed on Windows (for example Georgia and Segoe UI).
No font files are included in this repository or uploaded anywhere.

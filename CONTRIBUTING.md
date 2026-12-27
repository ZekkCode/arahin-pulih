# Contributing

Bug reports, test results from other machines, presets and code are all welcome. English and
Indonesian are both fine. / Boleh memakai bahasa Inggris atau Indonesia.

## The most useful help right now

- **Try it on Linux or macOS** and tell us what broke. Only Windows 11 has been tested for real jobs.
- **Share a benchmark** from your machine: `python -m arahin_pulih benchmark "old.mp4"`.
- **Share a preset** that worked for your footage, with a before/after frame you have the right to post.

## Set up

```powershell
git clone https://github.com/ZekkCode/arahin-pulih.git
cd arahin-pulih
.\peluncur\Setup.bat
git config core.hooksPath .githooks
```

The last line turns on the hook that stops secrets, videos and models from being committed.

## Run the tests

They take seconds and need no model, video or GPU.

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Before you open a pull request

1. Keep it to one change.
2. If you touched the pipeline, do a short real run and look at the frames:
   `python -m arahin_pulih run "old.mp4" --start 30 --duration 4`. Say what you checked.
3. Only write numbers you measured, and name the machine.
4. Do not commit videos, models or `.env`.

Project rules, naming and the repo map are in [AGENTS.md](AGENTS.md). Design history is in
[docs/design-decisions.md](docs/design-decisions.md).

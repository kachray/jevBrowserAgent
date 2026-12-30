# Synthetic hotel demo recording

`hotel.sqlite` is a **synthetic** trace recording. It was made with
`FakeDecider` and `FakeFieldText`, not with a live model: every decider reply
and the typed city come from scripted fakes, so the file is not model output.
No API key is needed, no network call is made, and every page request is
served from `tests/fixtures/hotel_page.html` at the synthetic URL
`https://hotel.invalid/hotel_page.html`; all other requests are aborted.

The recording holds one `record` run: six agent steps, seven calls (one
`field_text` reply `"Lisbon"` and six `decider` replies), ending in `done`
with the independent hotel verifier passed.

## Replay it offline

One-time browser install, then copy and replay (PowerShell):

```powershell
uv run playwright install chromium
New-Item -ItemType Directory -Force traces | Out-Null
Copy-Item demo\hotel.sqlite traces\demo.sqlite
uv run python scripts/replay_hotel.py --db traces/demo.sqlite
```

Replay appends a `replay` run row to the database it reads. Copy the file
first; replaying `demo/hotel.sqlite` directly would modify the committed file.
`traces/` is gitignored, so the copy never shows up in `git status`.

Replay needs no API key. It exits 0 when its own verifier passes, every
recorded call was used, and the run did not end in `error`.

## Regenerate

```powershell
uv run python scripts/record_demo.py
```

This overwrites `demo/hotel.sqlite` using fakes only. The content is
deterministic apart from `runs.created_at` and `calls.seconds`, which are
timestamps of when the recording was generated.

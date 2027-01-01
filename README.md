# MenuBrowse

A browser agent. Each page is read into an indexed table of its visible
controls. A typed decision model picks one operation and one target from that
table, plain code runs the choice on the matching DOM element, and a separate
verifier, not the model, decides whether the goal was met. The decision model is
Perplexity Decider v1.3 on NVIDIA NIM.

## Status

Early. What is built and what is not is recorded in `docs/progress.md`.

## Development

    uv sync
    uv run playwright install chromium
    uv run pytest -q

Requires Python 3.12 or newer. Developed on 3.14.

Replay the committed synthetic demo offline with no API key:

    New-Item -ItemType Directory -Force traces | Out-Null
    Copy-Item demo\hotel.sqlite traces\demo.sqlite
    uv run python scripts/replay_hotel.py --db traces/demo.sqlite

The demo recording is made with a fake decider and a fake text helper, not
model output. See `demo/README.md`. Without `--db`,
`scripts/replay_hotel.py` replays the latest recorded live run.

Inspect the committed demo:

    uv run python scripts/inspect_run.py --db demo/hotel.sqlite

Then open `traces/inspector.html`. The page is offline and the run does not
change the database.

## Attribution

Inspired by Browser Use's MIT-licensed `jev-ultrafast`. MenuBrowse
reimplements the pattern independently and uses none of its source, prompts,
CSS or measurement data. It is not affiliated with Browser Use.
See `NOTICE`.

License: not yet chosen.

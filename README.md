# TypedBrowse

A browser agent. Each page is read into an indexed table of its visible
controls. A typed decision model picks one operation and one target from that
table, plain code runs the choice on the matching DOM element, and a separate
verifier, not the model, decides whether the goal was met. The planned decision
model is Jev, from TypeSafe.

## Status

Early. Built so far: the page snapshot (controls, fingerprint, text
normalization, `observe()`) and the `click` and `set_checked` actions. 100
tests pass. Not built: `act`, `fill`, stale-page detection, policy checks, the
verifier, replay, and any Jev or Groq code.

## Development

    uv sync
    uv run pytest -q

Requires Python 3.12 or newer. Developed on 3.14.

## Attribution

Inspired by Browser Use's MIT-licensed `jev-ultrafast`. TypedBrowse
reimplements the pattern independently and uses none of its source, prompts,
CSS or measurement data. It is not affiliated with Browser Use or TypeSafe.
See `NOTICE`.

License: not yet chosen.

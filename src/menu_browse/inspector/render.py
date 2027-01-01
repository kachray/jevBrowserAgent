"""Render one recorded run as a static offline HTML page."""

from __future__ import annotations

import html
import json
import re
from typing import Any

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<![0-9A-Za-z])\+?\(?\d[\d ().-]*\d(?![0-9A-Za-z])")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
_DECIMAL = re.compile(r"^\d+\.\d+$")

_STYLE = """
body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 70rem;
  padding: 0 1rem; line-height: 1.45; color: #1b1b1b; background: #fafafa; }
.banner { border: 1px solid #b8860b; background: #fff8e1; padding: 0.6rem 0.9rem; }
h1, h2, h3 { line-height: 1.25; }
table { border-collapse: collapse; margin: 0.5rem 0 1rem; }
th, td { border: 1px solid #ccc; padding: 0.25rem 0.55rem; text-align: left;
  vertical-align: top; }
th { background: #f0f0f0; }
pre { background: #f4f4f4; border: 1px solid #ddd; padding: 0.6rem;
  overflow-x: auto; white-space: pre-wrap; word-break: break-word; }
.event, .call { border-top: 1px solid #ddd; padding: 0.4rem 0 0.8rem; }
details { margin: 0.4rem 0; }
summary { cursor: pointer; font-weight: 600; }
"""


def _redact_phone(match: re.Match[str]) -> str:
    candidate = match.group(0)
    if _ISO_DATE.match(candidate) or _DECIMAL.match(candidate):
        return candidate
    digits = sum(1 for char in candidate if char.isdigit())
    if digits >= 10 or (candidate.startswith("+") and digits >= 8):
        return "[redacted phone]"
    return candidate


def redact(text: str) -> str:
    """Replace emails and phone numbers in stored trace content."""
    text = _EMAIL.sub("[redacted email]", text)
    return _PHONE.sub(_redact_phone, text)


def _escape(value: Any) -> str:
    return html.escape("" if value is None else str(value))


def _cell(value: Any) -> str:
    if value is None:
        return "&mdash;"
    if isinstance(value, bool):
        return "true" if value else "false"
    return html.escape(str(value))


def _content_cell(value: Any) -> str:
    if value is None:
        return "&mdash;"
    return html.escape(redact(str(value)))


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: _redact_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    return value


def _json_block(value: Any) -> str:
    try:
        text = json.dumps(
            _redact_value(value), ensure_ascii=False, indent=2, sort_keys=True
        )
    except (TypeError, ValueError):
        text = redact(str(value))
    return html.escape(text)


def _render_run_fields(run: dict[str, Any]) -> list[str]:
    lines = ["<section>", "<h2>Run fields</h2>", "<table>"]
    for label, key in (
        ("Run id", "run_id"),
        ("Created at", "created_at"),
        ("Mode", "mode"),
        ("Replay of", "replay_of"),
    ):
        lines.append(
            f"<tr><th>{label}</th><td>{_cell(run.get(key))}</td></tr>"
        )
    lines.extend(["</table>", "</section>"])
    return lines


def _render_loop_state(run: dict[str, Any]) -> list[str]:
    return [
        "<section>",
        "<h2>Loop state</h2>",
        "<table>",
        f"<tr><th>Result state</th><td>{_cell(run.get('result_state'))}</td></tr>",
        f"<tr><th>Result steps</th><td>{_cell(run.get('result_steps'))}</td></tr>",
        (
            "<tr><th>Result reason</th>"
            f"<td>{_content_cell(run.get('result_reason'))}</td></tr>"
        ),
        "</table>",
        "</section>",
    ]


def _render_verifier(run: dict[str, Any]) -> list[str]:
    passed = run.get("verifier_passed")
    if passed is True:
        verdict = "<strong>passed</strong>"
    elif passed is False:
        verdict = "<strong>failed</strong>"
    else:
        verdict = "<strong>unknown</strong>"
    lines = [
        "<section>",
        "<h2>Verifier</h2>",
        f"<p>Verdict: {verdict}</p>",
    ]
    failures = run.get("verifier_failures")
    if failures:
        lines.append("<ul>")
        for failure in failures:
            lines.append(f"<li>{_content_cell(failure)}</li>")
        lines.append("</ul>")
    else:
        lines.append("<p>No verifier failures recorded.</p>")
    lines.extend(["</section>"])
    return lines


def _render_events(events: list[dict[str, Any]]) -> list[str]:
    lines = ["<section>", "<h2>Step events</h2>"]
    if not events:
        lines.append("<p>No step events recorded for this run.</p>")
    else:
        by_step: dict[int, list[dict[str, Any]]] = {}
        for event in events:
            by_step.setdefault(int(event["step"]), []).append(event)
        for step in sorted(by_step):
            lines.append(f"<h3>Step {step}</h3>")
            for event in by_step[step]:
                lines.append('<div class="event">')
                lines.append(
                    f"<p><strong>{_escape(event.get('kind'))}</strong>"
                    f" (seq {_escape(event.get('seq'))})</p>"
                )
                lines.append(f"<pre>{_json_block(event.get('data'))}</pre>")
                lines.append("</div>")
    lines.append("</section>")
    return lines


def _render_calls(calls: list[dict[str, Any]]) -> list[str]:
    lines = ["<section>", "<h2>Calls</h2>"]
    if not calls:
        lines.append("<p>No calls recorded for this run.</p>")
    else:
        for call in calls:
            lines.append('<article class="call">')
            lines.append(
                f"<h3>Call {_escape(call.get('seq'))}:"
                f" {_escape(call.get('kind'))}</h3>"
            )
            lines.append("<table>")
            for label, key in (
                ("Seq", "seq"),
                ("Kind", "kind"),
                ("Model", "model"),
                ("Prompt version", "prompt_version"),
                ("Status", "status"),
                ("Seconds", "seconds"),
                ("Input tokens", "input_tokens"),
                ("Output tokens", "output_tokens"),
                ("Retryable", "retryable"),
                ("Error", "error"),
            ):
                if key == "error":
                    cell = _content_cell(call.get(key))
                else:
                    cell = _cell(call.get(key))
                lines.append(f"<tr><th>{label}</th><td>{cell}</td></tr>")
            lines.append("</table>")
            lines.append("<details><summary>Request JSON</summary>")
            lines.append(f"<pre>{_json_block(call.get('request'))}</pre>")
            lines.append("</details>")
            lines.append("<details><summary>Reply JSON</summary>")
            reply = call.get("reply")
            if reply is None:
                lines.append("<p>No reply was stored for this call.</p>")
            else:
                lines.append(f"<pre>{_json_block(reply)}</pre>")
            lines.append("</details>")
            lines.append("</article>")
    lines.append("</section>")
    return lines


def render_run(
    run: dict[str, Any],
    calls: list[dict[str, Any]],
    events: list[dict[str, Any]],
) -> str:
    run_id = _escape(run.get("run_id"))
    lines = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        (
            '<meta http-equiv="Content-Security-Policy"'
            " content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        ),
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>Run {run_id} - MenuBrowse inspector</title>",
        f"<style>{_STYLE}</style>",
        "</head>",
        "<body>",
        (
            '<p class="banner">Offline inspector. This static page was rendered'
            " from a stored trace; it uses no scripts, no network and no"
            " external assets.</p>"
        ),
        f"<h1>Run {run_id}</h1>",
    ]
    lines.extend(_render_run_fields(run))
    lines.extend(_render_loop_state(run))
    lines.extend(_render_verifier(run))
    lines.extend(_render_events(events))
    lines.extend(_render_calls(calls))
    lines.extend(["</body>", "</html>", ""])
    return "\n".join(lines)

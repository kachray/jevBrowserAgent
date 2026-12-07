"""Observation of a page into the Milestone 1 Snapshot model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from typed_browse.browser.fingerprint import compute_fingerprint
from typed_browse.browser.text import normalize_whitespace
from typed_browse.snapshot import Control, Page, Snapshot

if TYPE_CHECKING:
    from playwright.sync_api import ElementHandle
    from playwright.sync_api import Page as PlaywrightPage

SELECT_SCRIPT = """
(() => {
  const selector =
    'a[href], button, input:not([type]), ' +
    'input[type="text" i], input[type="search" i], input[type="checkbox" i], ' +
    'input[type="submit" i]';
  const nodes = Array.from(document.querySelectorAll(selector));
  return {
    title: document.title,
    body_text: document.body.innerText,
    elements: nodes,
    meta: nodes.map((element) => ({
      tag: element.tagName.toLowerCase(),
      type: element.getAttribute('type'),
      role: element.getAttribute('role'),
      placeholder: element.getAttribute('placeholder'),
      text: element.tagName === 'A' || element.tagName === 'BUTTON'
        ? element.innerText
        : null,
      value: element.tagName === 'INPUT' ? element.value : null,
      checked: element.tagName === 'INPUT' ? element.checked : null,
      disabled: element.disabled === true,
      read_only: element.readOnly === true,
      display: getComputedStyle(element).display,
      visibility: getComputedStyle(element).visibility,
      labels: element.labels
        ? Array.from(element.labels, (label) => label.innerText)
        : [],
    })),
  };
})()
"""


def read_controls(
    page: PlaywrightPage,
) -> tuple[Snapshot, list[ElementHandle]]:
    """Return the Snapshot and the live node of every kept control."""
    root = page.evaluate_handle(SELECT_SCRIPT)
    handles: list[ElementHandle] = []
    elements_handle = None
    try:
        raw: dict[str, Any] = root.evaluate(
            "o => ({title: o.title, body_text: o.body_text, meta: o.meta})"
        )
        elements_handle = root.get_property("elements")
        controls: list[Control] = []
        for position, element in enumerate(raw["meta"]):
            control_type = _control_type(element)
            if control_type is None:
                continue
            # Section 5 rules 2 and 3: hidden elements are never indexed.
            if element["display"] == "none" or element["visibility"] == "hidden":
                continue
            label = _label(control_type, element)
            disabled = element["disabled"]
            read_only = element["read_only"]
            node = elements_handle.get_property(str(position)).as_element()
            if node is None:
                raise RuntimeError("a kept element gave no element handle")
            controls.append(
                Control(
                    index=len(controls),
                    control_type=control_type,
                    accessible_label=label,
                    visible_text=(
                        label if control_type in ("link", "button") else None
                    ),
                    role=element["role"],
                    input_type=_input_type(control_type, element),
                    current_value=_current_value(control_type, element),
                    disabled=disabled,
                    visible=True,
                    actionable=not disabled,
                    text_input_allowed=(
                        control_type == "text_input" and not disabled and not read_only
                    ),
                )
            )
            handles.append(node)
        page_url = page.url
        snapshot = Snapshot(
            page=Page(
                url=page_url,
                title=raw["title"],
                text_summary=normalize_whitespace(raw["body_text"]),
            ),
            controls=controls,
            control_count=len(controls),
            fingerprint=compute_fingerprint(
                page_url,
                [
                    (control.control_type, control.accessible_label,
                     control.disabled)
                    for control in controls
                ],
            ),
        )
    except BaseException:
        for created in reversed(handles):
            created.dispose()
        raise
    finally:
        if elements_handle is not None:
            elements_handle.dispose()
        root.dispose()
    return snapshot, handles


def observe(page: PlaywrightPage) -> Snapshot:
    """Return the Snapshot for the page as it now stands."""
    snapshot, handles = read_controls(page)
    for handle in reversed(handles):
        handle.dispose()
    return snapshot


def _control_type(element: dict[str, Any]) -> str | None:
    """Map an element's tag and type attribute to a control type."""
    tag = element["tag"]
    if tag == "a":
        return "link"
    if tag == "button":
        return "button"
    kind = (element["type"] or "").lower()
    if kind == "submit":
        return "button"
    if kind in ("", "text", "search"):
        return "text_input"
    if kind == "checkbox":
        return "checkbox"
    return None


def _label(control_type: str, element: dict[str, Any]) -> str | None:
    """Choose the accessible label from the raw label and placeholder text."""
    if control_type in ("link", "button"):
        if element["tag"] == "input":
            return normalize_whitespace(element["value"] or "") or None
        return normalize_whitespace(element["text"] or "") or None
    for text in element["labels"]:
        label = normalize_whitespace(text)
        if label:
            return label
    if control_type == "text_input":
        return normalize_whitespace(element["placeholder"] or "") or None
    return None


def _input_type(control_type: str, element: dict[str, Any]) -> str | None:
    """Return the input_type value for a control, or None."""
    if control_type == "text_input":
        return (element["type"] or "text").lower()
    if control_type == "checkbox":
        return "checkbox"
    if control_type == "button" and element["tag"] == "input":
        return "submit"
    return None


def _current_value(control_type: str, element: dict[str, Any]) -> str | None:
    """Return the current_value for a control, or None."""
    if control_type == "text_input":
        return element["value"]
    if control_type == "checkbox":
        return "checked" if element["checked"] else "unchecked"
    return None
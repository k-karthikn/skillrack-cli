"""PrimeFaces datatable page/filter posts (shared by boards, reports, medals).

Every area owns its own live-verified payload values (ids, render targets,
form markers); this module owns only the repeated shape: build the Ajax
payload, POST it, parse the partial response, return (fragment, ViewState).

PrimeFaces paginator.js semantics (verified live, docs/02, docs/05):
``<id>_pagination``, ``<id>_skipChildren``, ``<id>_first``, ``<id>_rows``;
a filter post sends ``<id>_filtering`` plus the filter field instead.
"""

from __future__ import annotations

import httpx

from .httputil import check_response
from .partial import PartialResponseError, partial_updates, viewstate_of_partial

VIEWSTATE_FIELD = "jakarta.faces.ViewState"


def page_payload(
    table_id: str,
    *,
    view_state: str,
    form_marker: str,
    first: int | None = None,
    rows: int | None = None,
    render: str | None = None,
    events: bool = False,
    table_value: bool = False,
    encode_feature: bool = False,
    extra: dict[str, str] | None = None,
) -> dict[str, str]:
    """Ajax payload for one datatable page, or a filter post when ``first`` is None.

    ``events`` adds the ``page`` behaviour/partial event pair (required by
    the report datatables); ``table_value`` adds the ``<id>=<id>`` field
    the board and reputation datatables expect; ``extra`` carries
    area-specific fields such as a filter value.
    """
    data = {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": table_id,
        "jakarta.faces.partial.execute": table_id,
        "jakarta.faces.partial.render": render or table_id,
    }
    if events:
        data["jakarta.faces.behavior.event"] = "page"
        data["jakarta.faces.partial.event"] = "page"
    if table_value:
        data[table_id] = table_id
    if first is not None:
        data[f"{table_id}_pagination"] = "true"
        data[f"{table_id}_skipChildren"] = "true"
        data[f"{table_id}_first"] = str(first)
        data[f"{table_id}_rows"] = str(rows)
    if encode_feature:
        data[f"{table_id}_encodeFeature"] = "true"
    if extra:
        data.update(extra)
    data[form_marker] = "1"
    data[VIEWSTATE_FIELD] = view_state
    return data


def post_page(
    client: httpx.Client,
    url: str,
    data: dict[str, str],
    *,
    table_id: str,
    error: type[Exception],
    what: str,
) -> tuple[str, str]:
    """POST one datatable payload; return (table fragment, latest ViewState)."""
    xml_text = check_response(client.post(url, data=data), what, error)
    try:
        updates = partial_updates(xml_text)
    except PartialResponseError as exc:
        raise error(str(exc)) from exc
    return updates.get(table_id, ""), viewstate_of_partial(
        xml_text, data[VIEWSTATE_FIELD]
    )


__all__ = ["VIEWSTATE_FIELD", "page_payload", "post_page"]

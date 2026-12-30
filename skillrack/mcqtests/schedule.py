"""Schedule a catalogue MCQ test by title (state-changing)."""

from __future__ import annotations

import httpx

from .. import nav
from ..datatable import page_payload, post_page
from .catalogue import (
    _grid,
    _show_tests,
    category_code,
    parse_catalogue_page,
    parse_row_count,
)
from .models import SELF_SCHEDULE_PATH, McqTestError


def schedule_test(
    client: httpx.Client, category: str, *, title: str, page: int | None = None
) -> str:
    """Schedule a catalogue test (may deduct wallet points).

    Caller must obtain explicit user approval before calling this.
    """
    code = category_code(category)
    html = _show_tests(client, code)
    rows, total = parse_row_count(html)
    grid_form, grid_id, marker = _grid(html)
    view_state = grid_form.view_state()
    wanted = title.strip().lower()
    for page_no in range((total + rows - 1) // rows):
        if page is not None and page_no != page:
            continue
        if page_no == 0:
            fragment = html
        else:
            fragment, view_state = post_page(
                client,
                SELF_SCHEDULE_PATH,
                page_payload(
                    grid_id,
                    view_state=view_state,
                    form_marker=marker,
                    first=page_no * rows,
                    rows=rows,
                ),
                table_id=grid_id,
                error=McqTestError,
                what="catalogue paging",
            )
        for card in parse_catalogue_page(fragment, code, page=page_no):
            if card.title.strip().lower() != wanted:
                continue
            data = grid_form.as_data()
            data["jakarta.faces.ViewState"] = view_state
            data[card.schedule_button] = card.schedule_button
            data[marker] = "1"
            return nav.check_response(
                client.post(grid_form.action or SELF_SCHEDULE_PATH, data=data),
                f"schedule {card.title}",
                McqTestError,
            )
    raise McqTestError(
        f"no MCQ test titled {title!r} in category {code} "
        f"(run `mcqtest catalogue --category {code}` first)"
    )

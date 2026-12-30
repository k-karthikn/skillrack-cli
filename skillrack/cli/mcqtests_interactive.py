"""Interactive MCQ flows: browse/schedule catalogue and take scheduled MCQ tests."""

from __future__ import annotations

import httpx

from .. import mcqtests, nav, scheduled
from ..mcqtests import exam
from .context import fail, save_session
from .prompter import InquirerPrompter

CATEGORIES = list(mcqtests.CATEGORIES.values())


def _pick_category(prompter: InquirerPrompter) -> str:
    return prompter.fuzzy("MCQ category:", choices=CATEGORIES + ["Back"])


def schedule_flow(client: httpx.Client, prompter: InquirerPrompter) -> int:
    category = _pick_category(prompter)
    if category == "Back":
        return 0
    tests = mcqtests.fetch_catalogue(client, category)
    if not tests:
        print("No tests found in this category.")
        return 0
    choices = [
        f"[{t.row}] {t.title} ({t.level or '?'} | {t.duration_mins or '?'} mins)"
        for t in tests
    ] + ["Back"]
    picked = prompter.fuzzy("Select MCQ test to schedule:", choices=choices)
    if picked == "Back":
        return 0
    idx = choices.index(picked)
    test = tests[idx]
    print(f"\nSelected: {test.title}")
    print(f"Category: {test.category}")
    print(f"Level: {test.level or 'unknown'}")
    print(f"Duration: {test.duration_mins or 'unknown'} mins")
    print(f"Description: {test.description}")
    print("\nWarning: scheduling is state-changing and may deduct wallet points.")
    if not prompter.confirm("Schedule this MCQ test now?"):
        print("Cancelled.")
        return 0
    html = exam.schedule_test(client, test.category, title=test.title)
    snippet = " ".join(html.split())
    if "scheduled successfully" in snippet.lower():
        print("MCQ test scheduled successfully. Check testhome.")
    else:
        print("Schedule request submitted. Check `mcqtest`/testhome for status.")
    save_session(client)
    return 0


def _list_scheduled(client: httpx.Client):
    return scheduled.list_scheduled(client, mcqtests.McqTestError)


def take_flow(client: httpx.Client, prompter: InquirerPrompter) -> int:
    tests = _list_scheduled(client)
    if not tests:
        print("No scheduled test found (code or MCQ).")
        return 0
    choices = []
    for test in tests:
        ref = f" ref={test.ref_id}" if test.ref_id is not None else ""
        window = f" | {test.window}" if test.window else ""
        choices.append(f"[{test.index}] {test.title}{ref}{window}")
    choices.append("Back")
    picked = prompter.fuzzy("Select scheduled test to take:", choices=choices)
    if picked == "Back":
        return 0
    selected = tests[choices.index(picked)]
    print(f"\nSelected: {selected.title}")
    print("Warning: taking a test starts the timer and submitting records results.")
    if not prompter.confirm("Open this test now (Take Test)?"):
        print("Cancelled.")
        return 0
    home = _get_home(client)
    chosen = next(
        (x for x in scheduled.parse_scheduled_tests(home) if x.index == selected.index),
        None,
    )
    if chosen is None:
        return fail("selected test no longer found on testhome")
    page = scheduled.take_scheduled(client, home, chosen, error=mcqtests.McqTestError)
    save_session(client)
    return _handle_after_take(client, prompter, page)


def _get_home(client: httpx.Client) -> str:
    return nav.get_html(
        client, scheduled.TEST_HOME_PATH, "tests home", mcqtests.McqTestError
    )


def _handle_after_take(
    client: httpx.Client, prompter: InquirerPrompter, html: str
) -> int:
    # Try MCQ instructions first.
    try:
        info = exam.parse_mcq_instructions(html)
    except mcqtests.McqTestError:
        info = None
    if info is not None:
        return _mcq_instructions_flow(client, prompter, html, info)
    # Fall back: show page summary and let user know.
    print("\nOpened test page (not recognized as MCQ instructions).")
    print("If this is a code test, use: codetest solve --yes")
    return 0


def _mcq_instructions_flow(
    client: httpx.Client,
    prompter: InquirerPrompter,
    html: str,
    info: exam.McqInstructions,
) -> int:
    print(f"\nMCQ test: {info.title}")
    print(f"Duration: {info.duration_mins or 'unknown'} mins")
    print(f"Negative marking: {info.negative_marking or 'unknown'}")
    print(f"Section cut-off: {info.section_cutoff or 'unknown'}")
    if info.start_button is None and info.terms_button is None:
        return fail(
            "Start Test button not found on instructions page (terms gate may need manual accept)"
        )
    print("\nWarning: starting begins the timer.")
    if not prompter.confirm("Start this MCQ test now?"):
        print("Cancelled (test may remain scheduled/taken depending on site state).")
        return 0
    page = exam.open_mcq_exam(client, info, html)
    save_session(client)
    print("\nMCQ test started.")
    return _exam_loop(client, prompter, page)


def _exam_loop(client: httpx.Client, prompter: InquirerPrompter, html: str) -> int:
    current = html
    template = html  # full exam page: form/table discovery for every post
    view_state: str | None = None  # threaded from each navigation response
    answers: dict[int, tuple[str, str]] = {}  # index -> (name, value)
    while True:
        state = exam.parse_exam_state(current)
        question = state["question"]
        total = int(state["total"] or 0)
        time_left = state.get("time_left")
        if question is None:
            print("Could not read the current question page.")
            print("Open the test in browser to continue safely.")
            return 0
        q_no = question.index + 1
        header = f"Q{q_no}/{total or '?'}"
        if question.marks:
            header += f" | {question.marks}"
        if time_left:
            header += f" | Time left: {time_left}"
        print(f"\n{header}")
        print(question.label)
        print(question.text)
        for i, opt in enumerate(question.options, 1):
            mark = ""
            if question.index in answers and answers[question.index][1] == opt.value:
                mark = " [selected]"
            print(f"  {i}. {opt.label}{mark}")
        choices = []
        if question.options:
            choices.append("Answer this question")
            choices.append("Clear answer")
        if q_no > 1:
            choices.append("Previous question")
        if total and q_no < total:
            choices.append("Next question")
        choices += ["Jump to question...", "End test", "Leave (keep test running)"]
        action = prompter.fuzzy("Action:", choices=choices)
        if action == "Leave (keep test running)":
            print("Left interactive mode. Test is still running on server.")
            return 0
        if action == "Answer this question":
            opt_choices = [f"{i}. {o.label}" for i, o in enumerate(question.options, 1)]
            picked = prompter.fuzzy("Pick answer:", choices=opt_choices + ["Cancel"])
            if picked != "Cancel":
                opt = question.options[opt_choices.index(picked)]
                if question.radio_name:
                    answers[question.index] = (question.radio_name, opt.value)
                    print("Answer selected (will be sent on navigation/submit).")
                else:
                    print("Could not detect option field; answer not stored.")
            continue
        if action == "Clear answer":
            answers.pop(question.index, None)
            print("Answer cleared locally.")
            continue
        if action in {"Previous question", "Next question", "Jump to question..."}:
            if action == "Previous question":
                target = question.index - 1
            elif action == "Next question":
                target = question.index + 1
            else:
                nums = [str(i) for i in range(1, (total or q_no) + 1)]
                picked = prompter.fuzzy("Go to question:", choices=nums + ["Cancel"])
                if picked == "Cancel":
                    continue
                target = int(picked) - 1
            selected = answers.get(question.index)
            name, value = selected if selected else (None, None)
            try:
                if name and value:
                    view_state = exam.answer_exam_question(
                        client,
                        template,
                        radio_name=name,
                        value=value,
                        view_state=view_state,
                    )
                current, view_state = exam.page_exam(
                    client,
                    template,
                    first=target,
                    rows=1,
                    view_state=view_state,
                )
            except mcqtests.McqTestError as exc:
                print(f"Navigation failed: {exc}")
                print("You can try again or leave (test remains running).")
            save_session(client)
            continue
        if action == "End test":
            print("End test is state-changing and submits your attempt.")
            print("The site may block ending before 30-40% time is consumed.")
            if not prompter.confirm("Type/confirm end test now?"):
                continue
            if not prompter.confirm("Really submit this MCQ test?"):
                continue
            try:
                result = exam.submit_exam_end(client, template, view_state=view_state)
            except mcqtests.McqTestError as exc:
                return fail(str(exc))
            save_session(client)
            if "report" in result.lower() or "score" in result.lower():
                print("Test submitted. Check `skillrack-cli stats mcq` for result.")
            else:
                print("End-test request submitted. Check stats/report page.")
            return 0


def cmd_mcqtest_interactive(args) -> int:
    from .. import session
    from .context import require_client

    try:
        client = require_client()
    except (httpx.HTTPError, session.AuthError) as exc:
        return fail(str(exc))
    if client is None:
        return fail("not logged in -- run 'login' first")
    prompter = InquirerPrompter()
    try:
        while True:
            choice = prompter.fuzzy(
                "MCQ tests:",
                choices=["Browse/schedule MCQ test", "Take scheduled test", "Back"],
            )
            if choice == "Back":
                return 0
            if choice == "Browse/schedule MCQ test":
                schedule_flow(client, prompter)
            elif choice == "Take scheduled test":
                take_flow(client, prompter)
            save_session(client)
    except (KeyboardInterrupt, EOFError):
        print("\ninterrupted")
        return 130
    except (mcqtests.McqTestError, httpx.HTTPError) as exc:
        return fail(str(exc))

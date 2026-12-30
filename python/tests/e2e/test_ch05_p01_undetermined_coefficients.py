"""E2E: Chapter 5, formulas by the method of undetermined coefficients, in a real browser."""

import pytest
from playwright.sync_api import Page, expect

from gerald_na.registry import get_registry

from .conftest import LiveServer
from .program_page import ProgramPage, question

pytestmark = pytest.mark.e2e

ENTRY = get_registry().get("ch05_p01")


def test_undetermined_coefficients_smoke(page: Page, live_server: LiveServer) -> None:
    """Problem 8(c) pre-filled; the run shows Eq. (1.9) with its error term, then practice."""
    program = ProgramPage(page, ENTRY).open()
    program.expect_book_defaults()
    program.run_book_card("python")
    first = program.tid("results-table").get_by_test_id("step-row").first
    expect(first.locator("td[data-key='num']")).to_have_text("-1")
    expect(first.locator("td[data-key='den']")).to_have_text("2")
    expect(program.tid("book-text")).to_contain_text("ERROR = (-1/6) H**2 F(3)(XI)")
    for figure in ("convergence_c", "convergence_f"):
        expect(program.tid(f"chart-{figure}").locator("svg.main-svg").first).to_be_visible()
    program.expect_scan(live_server)
    program.expect_study()
    program.answer_practice(question(ENTRY, "problem-20"))
    program.answer_practice(question(ENTRY, "problem-11"))


def test_undetermined_coefficients_add_a_point(page: Page) -> None:
    """Adding a point updates N; four points S = -1, 0, 1, 2 give the formula of Problem 3."""
    program = ProgramPage(page, ENTRY).open()
    program.tid("add-row-points").click()
    expect(program.tid("input-n")).to_have_value("4")
    program.tid("input-points-3-x").fill("2")
    program.tid("input-points-3-y").fill("0.9320")
    program.run()
    expect(program.tid("book-text")).to_contain_text("ERROR = (1/12) H**3 F(4)(XI)")

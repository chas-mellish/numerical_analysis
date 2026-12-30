"""Chapter 5: the 34 problems of the book (pp. 106-110) solved with ``ch05_p01``.

Each test is one problem. Where the solution is a number, the same digits must appear in the
worked solutions, ``docs/chapter_05_problems.md`` (:func:`stated`).
"""

import math
from collections.abc import Callable, Sequence
from fractions import Fraction as Q
from pathlib import Path

import pytest

from gerald_na.algorithms import UndeterminedCoefficientsResult, undetermined_coefficients

# Problem 8: SIN(X) to four decimals.
SINES = {
    7: 0.6442,
    8: 0.7174,
    9: 0.7833,
    10: 0.8415,
    11: 0.8912,
    12: 0.9320,
    13: 0.9636,
    14: 0.9854,
}
# Problem 25: F at X = 10, 11, ..., 16.
DATA = (10.1, 4.5, 5.4, 10.7, 14.7, 16.6, 17.5)
E1 = math.e - 1.0


@pytest.fixture(scope="module")
def solutions(repo_root: Path) -> dict[str, str]:
    """The worked solutions, keyed by the ``##`` section number."""
    text = (repo_root / "docs" / "chapter_05_problems.md").read_text(encoding="utf-8")
    parts = text.split("\n## Section ")
    return {part[0]: part for part in parts[1:]}


def stated(section: str, row: str, *cells: str) -> None:
    """The line starting with ``row`` holds the cells, in order (minus signs as in the text)."""
    lines = [line for line in section.splitlines() if line.startswith(row)]
    assert any(
        [c for c in (cell.strip() for cell in line.split("|")) if c in cells] == list(cells)
        for line in lines
    ), (row, cells, lines)


def text(value: float, places: int) -> str:
    return f"{value:.{places}f}".replace("-", "\N{MINUS SIGN}")


def coefficients(result: UndeterminedCoefficientsResult) -> list[Q]:
    return [Q(c.num, c.den) for c in result.coefficients]


def error(result: UndeterminedCoefficientsResult) -> tuple[Q, int, int]:
    """Constant, power of H and order of the derivative of the error term."""
    return Q(result.error_num, result.error_den), result.h_power, result.error_derivative


def derive(
    offsets: Sequence[float], m: int, a: float = 0.0, b: float = 1.0
) -> UndeterminedCoefficientsResult:
    return undetermined_coefficients(math.exp, offsets, m, a=a, b=b)


def from_sines(offsets: Sequence[int], m: int, tenth: int) -> float:
    values = [SINES[tenth + s] for s in offsets]
    return undetermined_coefficients(None, offsets, m, x0=tenth / 10, h=0.1, values=values).value


# ---------------------------------------------------------------- Section 1


def test_problem_1() -> None:
    two, three = derive([0, -1], 1), derive([0, -1, -2], 1)
    assert coefficients(two) == [1, -1]
    assert error(two) == (Q(1, 2), 1, 2)
    assert coefficients(three) == [Q(3, 2), -2, Q(1, 2)]
    assert error(three) == (Q(1, 3), 2, 3)


def test_problem_2() -> None:
    result = derive([0, 1, 2, 3], 1)
    assert coefficients(result) == [Q(-11, 6), 3, Q(-3, 2), Q(1, 3)]
    assert error(result) == (Q(-1, 4), 3, 4)


def test_problem_3() -> None:
    result = derive([-1, 0, 1, 2], 1)
    assert coefficients(result) == [Q(-2, 6), Q(-3, 6), 1, Q(-1, 6)]
    assert error(result) == (Q(1, 12), 3, 4)


@pytest.mark.parametrize(
    ("offsets", "expected", "term"),
    [
        ([0, 1, 2], [1, -2, 1], (Q(-1), 1, 3)),
        ([-1, 0, 1, 2], [1, -2, 1, 0], (Q(-1, 12), 2, 4)),
        ([-2, -1, 1, 2], [Q(1, 3), Q(-1, 3), Q(-1, 3), Q(1, 3)], (Q(-5, 12), 2, 4)),
        ([-3, -1, 0, 2], [Q(1, 15), Q(5, 15), Q(-10, 15), Q(4, 15)], (Q(-5, 12), 2, 4)),
    ],
    ids="abcd",
)
def test_problem_4(offsets: list[int], expected: list[Q], term: tuple[Q, int, int]) -> None:
    result = derive(offsets, 2)
    assert coefficients(result) == expected
    assert error(result) == term


@pytest.mark.parametrize("alpha", [Q(1, 4), Q(2, 5), Q(1), Q(3, 2), Q(3)])
def test_problems_5_6_and_15(alpha: Q) -> None:
    result = derive([-1, 0, float(alpha)], 2)
    scale = 2 / (alpha * (1 + alpha))
    assert coefficients(result) == [scale * alpha, -scale * (1 + alpha), scale]
    if alpha == 1:  # Problem 6: Eq. (1.10); Problem 15: O(H**2)
        assert coefficients(result) == [1, -2, 1]
        assert error(result) == (Q(-1, 12), 2, 4)
    else:  # Problem 15: O(H)
        assert error(result) == (-(alpha - 1) / 3, 1, 3)


def test_problems_7_and_14() -> None:
    points = [-2, -1, 0, 1, 2]
    third, fourth = derive(points, 3), derive(points, 4)
    assert coefficients(third) == [Q(-1, 2), 1, 0, -1, Q(1, 2)]
    assert coefficients(fourth) == [1, -4, 6, -4, 1]
    assert error(third) == (Q(-1, 4), 2, 5)
    assert error(fourth) == (Q(-1, 6), 2, 6)


def test_problem_8(solutions: dict[str, str]) -> None:
    for row, offsets in (
        ("| (a)", [0, 1]),
        ("| (b)", [0, 1, 2]),
        ("| (c)", [-1, 0, 1]),
        ("| (d) | Problem 1, two", [0, -1]),
        ("| (d) | Problem 1, three", [0, -1, -2]),
        ("| (e)", [0, 1, 2, 3]),
        ("| (f)", [-1, 0, 1, 2]),
    ):
        value = from_sines(offsets, 1, 10)
        stated(solutions["1"], row, text(value, 4), text(math.cos(1.0) - value, 4))


def test_problem_9(solutions: dict[str, str]) -> None:
    for row, offsets in (
        ("| (a) Eq. (1.10)", [-1, 0, 1]),
        ("| (b) Problem 4(a)", [0, 1, 2]),
        ("| (b) Problem 4(b)", [-1, 0, 1, 2]),
        ("| (b) Problem 4(c)", [-2, -1, 1, 2]),
        ("| (b) Problem 4(d)", [-3, -1, 0, 2]),
    ):
        value = from_sines(offsets, 2, 11)
        stated(solutions["1"], row, text(value, 4), text(-math.sin(1.1) - value, 4))


def test_problem_10(solutions: dict[str, str]) -> None:
    three, five = [-1, 0, 1], [-2, -1, 0, 1, 2]
    for row, offsets, m, exact, places in (
        ("| first", three, 1, 2, (4, 4, 4)),
        ("| second", three, 2, -4, (2, 2, 4)),
        ("| third", five, 3, 16, (2, 2, 3)),
        ("| fourth", five, 4, -96, (0, 0, 2)),
    ):
        assert exact == (-1) ** (m - 1) * math.factorial(m - 1) * 2**m
        cells = [text(exact, 0)]
        for decimals, shown in zip((4, 5, 15), places, strict=True):
            values = [round(math.log(0.5 + 0.02 * s), decimals) for s in offsets]
            result = undetermined_coefficients(None, offsets, m, x0=0.5, h=0.02, values=values)
            cells.append(text(result.value, shown))
        stated(solutions["1"], row, *cells)


def test_problem_11(solutions: dict[str, str]) -> None:
    values = [18.402, 19.307, 19.006]
    first, second = (
        undetermined_coefficients(None, [-1, 0, 0.4], m, x0=0.92, h=0.05, values=values)
        for m in (1, 2)
    )
    assert [step.x for step in second.steps] == pytest.approx([0.87, 0.92, 0.94])
    assert coefficients(first) == [Q(-2, 7), Q(-3, 2), Q(25, 14)]
    assert f"f″ ≈ {text(second.value, 1)}" in solutions["1"]
    assert f"≈ {text(first.value, 2)}" in solutions["1"]


# ---------------------------------------------------------------- Section 2


def test_problem_12() -> None:
    assert error(derive([-1, 0], 1)) == (Q(1, 2), 1, 2)
    assert error(derive([0, 1, 2], 2)) == (Q(-1), 1, 3)


def test_problem_13() -> None:
    assert error(derive([-1, 0, 1], 1)) == (Q(-1, 6), 2, 3)


def series(combination: dict[int, int], order: int) -> Q:
    """Coefficient of H**order F0^(order) in the Taylor series of the sum of c*F(s)."""
    return sum((Q(c * s**order, math.factorial(order)) for s, c in combination.items()), Q(0))


def test_problems_16_and_17() -> None:
    assert [series({1: 1, 0: -2, -1: 1}, k) for k in range(5)] == [0, 0, 1, 0, Q(1, 12)]
    odd1, odd2 = {1: 1, -1: -1}, {2: 1, -2: -1}
    assert [series(odd1, k) for k in (1, 3, 5)] == [2, Q(1, 3), Q(1, 60)]
    assert [series(odd2, k) for k in (1, 3, 5)] == [4, Q(8, 3), Q(8, 15)]
    assert [series({2: 1, 1: -2, -1: 2, -2: -1}, k) for k in range(6)] == [0, 0, 0, 2, 0, Q(1, 2)]
    even1, even2 = {1: 1, -1: 1}, {2: 1, -2: 1}
    assert [series(even1, k) for k in (0, 2, 4, 6)] == [2, 1, Q(1, 12), Q(1, 360)]
    assert [series(even2, k) for k in (0, 2, 4, 6)] == [2, 4, Q(4, 3), Q(8, 45)]
    fourth = {2: 1, 1: -4, 0: 6, -1: -4, -2: 1}
    assert [series(fourth, k) for k in range(7)] == [0, 0, 0, 0, 1, 0, Q(1, 6)]


def test_problem_18(solutions: dict[str, str]) -> None:
    forward = math.cos(1.0) - from_sines([0, 1], 1, 10)
    low, high = 0.05 * math.sin(1.0), 0.05 * math.sin(1.1)
    assert low < forward < high
    assert f"between {low:.4f} and {high:.4f}" in solutions["2"]
    central = math.cos(1.0) - from_sines([-1, 0, 1], 1, 10)
    low, high = 0.01 / 6 * math.cos(1.1), 0.01 / 6 * math.cos(0.9)
    assert low < central < high
    assert f"between {low:.5f} and {high:.5f}" in " ".join(solutions["2"].split())


def test_problem_19() -> None:
    second = [from_sines([-1, 0, 1], 2, tenth) for tenth in (10, 11)]
    assert second == pytest.approx([-0.85, -0.89], abs=1e-9)
    forward = math.cos(1.0) - from_sines([0, 1], 1, 10)
    assert 0.05 * 0.85 < forward < 0.05 * 0.89
    third = [from_sines([-2, -1, 0, 1, 2], 3, tenth) for tenth in (9, 10, 11)]
    assert third == pytest.approx([-0.60, -0.60, -0.35], abs=1e-9)
    central = math.cos(1.0) - from_sines([-1, 0, 1], 1, 10)
    assert 0.01 / 6 * 0.35 < central < 0.01 / 6 * 0.60


# ---------------------------------------------------------------- Sections 3, 4 and 5


def integral(
    offsets: Sequence[int], a: float, b: float, h: float, strips: int = 1
) -> UndeterminedCoefficientsResult:
    return undetermined_coefficients(math.exp, offsets, 0, a=a, b=b, h=h, repeats=strips)


def test_problem_20() -> None:
    result = derive([0, 1, 2, 3], 0, b=3)
    assert coefficients(result) == [Q(3, 8), Q(9, 8), Q(9, 8), Q(3, 8)]
    assert error(result) == (Q(-3, 80), 5, 4)


def test_problems_21_22_and_23(solutions: dict[str, str]) -> None:
    runs = {
        "21": integral([0, 1], 0, 1, 0.25, 4),
        "22": integral([0, 1], 0, 1, 0.1, 10),
        "23": integral([0, 1, 2], 0, 2, 0.25, 2),
    }
    errors = {name: E1 - run.value for name, run in runs.items()}
    for name, run in runs.items():
        stated(solutions["3"], f"| {name} ", text(run.value, 6), text(errors[name], 6))
    assert errors["21"] / errors["22"] == pytest.approx(6.24, abs=0.01)
    assert errors["21"] / errors["23"] == pytest.approx(242, abs=1)


def panels(size: int, first: int, last: int) -> float:
    """The (SIZE+1)-point closed rule applied to DATA from index ``first`` to ``last``."""
    offsets = list(range(size + 1))
    return sum(
        undetermined_coefficients(
            None, offsets, 0, b=size, x0=10 + i, values=DATA[i : i + size + 1]
        ).value
        for i in range(first, last, size)
    )


def test_problem_24() -> None:
    y = DATA
    extended = 3 / 8 * (y[0] + 3 * y[1] + 3 * y[2] + 2 * y[3] + 3 * y[4] + 3 * y[5] + y[6])
    assert panels(3, 0, 6) == pytest.approx(extended, rel=1e-14)


def test_problems_25_and_26(solutions: dict[str, str]) -> None:
    assert panels(1, 0, 6) == pytest.approx(65.7, rel=1e-12)
    assert panels(2, 0, 6) == pytest.approx(65.0, rel=1e-12)
    assert panels(3, 0, 6) == pytest.approx(64.725, rel=1e-12)
    assert f"give {panels(2, 0, 2) + panels(3, 2, 5):.3f}" in solutions["3"]
    assert panels(3, 0, 3) + panels(2, 3, 5) == pytest.approx(47.6375, rel=1e-12)


def test_problems_27_and_28(solutions: dict[str, str]) -> None:
    outside, inside = integral([0, -1, -2, -3], 0, 1, 1.0), integral([1, 0, -1, -2], 0, 1, 1.0)
    assert coefficients(outside) == [Q(55, 24), Q(-59, 24), Q(37, 24), Q(-9, 24)]
    assert coefficients(inside) == [Q(9, 24), Q(19, 24), Q(-5, 24), Q(1, 24)]
    assert error(outside) == (Q(251, 720), 5, 4)
    assert error(inside) == (Q(-19, 720), 5, 4)
    for run in (outside, inside):
        assert f"gives {run.value:.4f}, an error of {text(E1 - run.value, 4)}" in solutions["4"]
    assert (E1 - outside.value) / (inside.value - E1) == pytest.approx(6.5, abs=0.05)


def test_problems_29_and_30(solutions: dict[str, str]) -> None:
    milne = derive([-2, -1, 0], 0, a=-3, b=1)
    assert coefficients(milne) == [Q(8, 3), Q(-4, 3), Q(8, 3)]
    assert error(milne) == (Q(28, 90), 5, 4)
    result = integral([1, 2, 3], 0, 4, 0.25)
    assert coefficients(result) == coefficients(milne)
    miss = E1 - result.value
    assert f"gives {result.value:.6f}, an error of {miss:.6f}" in solutions["4"]
    simpson = integral([0, 1, 2], 0, 2, 0.25, 2)
    assert miss / (simpson.value - E1) == pytest.approx(14, abs=0.5)


def test_problems_31_32_and_33() -> None:
    third, eighths = derive([0, 1, 2], 0, b=2), derive([0, 1, 2, 3], 0, b=3)
    assert error(third) == (Q(-1, 90), 5, 4)
    assert Q(third.global_num, third.global_den) == Q(-1, 180)
    assert Q(eighths.global_num, eighths.global_den) == Q(-1, 80)


@pytest.mark.parametrize(
    ("name", "run"),
    [
        ("21", lambda: integral([0, 1], 0, 1, 0.25, 4)),
        ("22", lambda: integral([0, 1], 0, 1, 0.1, 10)),
        ("23", lambda: integral([0, 1, 2], 0, 2, 0.25, 2)),
        ("30", lambda: integral([1, 2, 3], 0, 4, 0.25)),
    ],
)
def test_problem_34(
    name: str, run: Callable[[], UndeterminedCoefficientsResult], solutions: dict[str, str]
) -> None:
    result = run()
    # Local errors summed over the strips; every derivative of EXP(X) is within 1..e on [0, 1].
    unit = result.repeats * result.error_constant * result.h**result.h_power
    low, high = sorted((unit, unit * math.e))
    assert low < E1 - result.value < high
    places = {"21": 5, "22": 5, "23": 7, "30": 6}[name]
    stated(
        solutions["5"],
        f"| {name} ",
        f"{text(low, places)} to {text(high, places)}",
        text(E1 - result.value, places),
    )

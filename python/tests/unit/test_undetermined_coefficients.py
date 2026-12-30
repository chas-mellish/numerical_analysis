"""``ch05_p01``: the book's formulas, exactness properties, every error path and the adapter.

The 34 problems of the chapter are in ``test_chapter_05_problems.py``.
"""

import math
from fractions import Fraction as Q
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from gerald_na.algorithms import UndeterminedCoefficientsResult, undetermined_coefficients
from gerald_na.algorithms.undetermined_coefficients import MSG_TOO_FINE, msg_degree, msg_points
from gerald_na.engines import PythonEngine, RunRequest
from gerald_na.engines.adapters import get_adapter
from gerald_na.engines.trace import parse_trace
from gerald_na.errors import DegreeError, FortranRunError, GeraldNAError, InputError
from gerald_na.registry import CatalogEntry, Registry


@pytest.fixture(scope="module")
def entry(repo_root: Path) -> CatalogEntry:
    return Registry.load(repo_root).get("ch05_p01")


def fractions(result: UndeterminedCoefficientsResult) -> list[Q]:
    return [Q(c.num, c.den) for c in result.coefficients]


# (equation, M, A, B, points, coefficients, error constant, power of H, derivative)
BOOK_FORMULAS = [
    ("1.4", 1, 0, 1, [0, 1], "-1 1", "-1/2", 1, 2),
    ("1.6", 1, 0, 1, [0, 1, 2], "-3/2 2 -1/2", "1/3", 2, 3),
    ("1.9", 1, 0, 1, [-1, 0, 1], "-1/2 0 1/2", "-1/6", 2, 3),
    ("1.10", 2, 0, 1, [-1, 0, 1], "1 -2 1", "-1/12", 2, 4),
    ("1.11", 3, 0, 1, [-2, -1, 0, 1, 2], "-1/2 1 0 -1 1/2", "-1/4", 2, 5),
    ("1.12", 4, 0, 1, [-2, -1, 0, 1, 2], "1 -4 6 -4 1", "-1/6", 2, 6),
    ("3.3", 0, 0, 1, [0, 1], "1/2 1/2", "-1/12", 3, 2),
    ("3.5", 0, 0, 2, [0, 1, 2], "1/3 4/3 1/3", "-1/90", 5, 4),
    ("4.2", 0, 0, 1, [-3, -2, -1, 0], "-9/24 37/24 -59/24 55/24", "251/720", 5, 4),
    ("4.3", 0, 0, 1, [-2, -1, 0, 1], "1/24 -5/24 19/24 9/24", "-19/720", 5, 4),
    ("4.4", 0, -3, 1, [-2, -1, 0], "8/3 -4/3 8/3", "28/90", 5, 4),
]


@pytest.mark.parametrize("case", BOOK_FORMULAS, ids=lambda case: f"eq-{case[0]}")
def test_book_formulas_and_error_terms(
    case: tuple[str, int, float, float, list[float], str, str, int, int],
) -> None:
    _, m, a, b, points, expected, constant, power, derivative = case
    result = undetermined_coefficients(math.sin, points, m, a=a, b=b)
    assert fractions(result) == [Q(c) for c in expected.split()]
    assert Q(result.error_num, result.error_den) == Q(constant)
    assert (result.h_power, result.error_derivative) == (power, derivative)
    assert result.error_constant == float(Q(constant))


@settings(deadline=None, max_examples=60)
@given(
    offsets=st.lists(st.integers(-6, 6), min_size=1, max_size=6, unique=True),
    m=st.integers(0, 4),
    data=st.data(),
)
def test_exact_for_every_polynomial_the_method_requires(
    offsets: list[int], m: int, data: st.DataObject
) -> None:
    """Checked with independent Fraction arithmetic, up to and including the first miss."""
    if len(offsets) <= m:
        with pytest.raises(DegreeError):
            undetermined_coefficients(math.exp, offsets, m)
        return
    a = data.draw(st.integers(-3, 2))
    b = data.draw(st.integers(a + 1, 4))
    result = undetermined_coefficients(math.exp, offsets, m, a=a, b=b)

    def exact(k: int) -> Q:
        if m == 0:
            return Q(b ** (k + 1) - a ** (k + 1), k + 1)
        return Q(math.factorial(m) if k == m else 0)

    p = result.error_derivative
    assert p >= len(offsets)
    misses = [
        exact(k) - sum(c * s**k for c, s in zip(fractions(result), offsets, strict=True))
        for k in range(p + 1)
    ]
    assert misses[:-1] == [0] * p
    assert misses[-1] / math.factorial(p) == Q(result.error_num, result.error_den) != 0


def test_estimate_error_follows_the_error_term() -> None:
    """For small H the actual error approaches the constant times the derivative at X0."""
    for m, points in ((1, [0, 1, 2]), (1, [-1, 0, 1]), (2, [-1, 0, 0.5]), (2, [-1, 0, 1])):
        h = 1e-2
        result = undetermined_coefficients(math.exp, points, m, x0=1.0, h=h)
        predicted = result.error_constant * h**result.h_power * math.e
        assert math.e - result.value == pytest.approx(predicted, rel=0.03)


def test_repeated_strips_equal_separate_applications() -> None:
    whole = undetermined_coefficients(math.exp, [0, 1, 2], 0, b=2, x0=0.5, h=0.1, repeats=5)
    parts = [
        undetermined_coefficients(math.exp, [0, 1, 2], 0, b=2, x0=0.5 + 0.2 * i, h=0.1).value
        for i in range(5)
    ]
    assert whole.value == pytest.approx(math.fsum(parts), rel=1e-14)
    assert "REPEATED OVER 5 STRIPS" in whole.book_text()
    assert "GLOBAL ERROR = (-1/180) (LENGTH) H**4 F(4)(XI)" in whole.book_text()


def test_data_card_output_is_the_catalogued_text(entry: CatalogEntry) -> None:
    outcome = PythonEngine().run(entry, RunRequest.for_entry(entry))
    assert outcome.book_text is not None
    assert outcome.book_text.strip("\n") == entry.book_output.strip("\n")


# ---------------------------------------------------------------- error paths


@pytest.mark.parametrize(
    ("offsets", "m", "options", "kind", "message"),
    [
        ([], 0, {}, DegreeError, msg_points(0)),
        (list(range(8)), 0, {}, DegreeError, msg_points(8)),
        ([-1, 0, 1], 3, {}, DegreeError, msg_degree(3, 3)),
        ([0, 1], 5, {}, InputError, "M must be 0"),
        ([0, 1], 0, {"repeats": 0}, InputError, "strips"),
        ([0, 1], 1, {"repeats": 2}, InputError, "only an integration formula"),
        ([0, 1], 0, {"repeats": 2, "values": [1.0, 2.0]}, InputError, "one strip only"),
        ([0, 1], 1, {"h": 0.0}, InputError, "H must be"),
        ([0, 1], 1, {"x0": math.nan}, InputError, "X0 must be"),
        ([0, 1], 1, {"values": [1.0]}, InputError, "2 finite function values"),
        ([0, 1], 1, {"values": [1.0, math.inf]}, InputError, "2 finite function values"),
        ([0, 101], 1, {}, InputError, "outside -100 to 100"),
        ([0, 0.3333], 1, {}, InputError, "more than three decimals"),
        ([1, 0, 1], 1, {}, InputError, "S(1) AND S(3) ARE EQUAL"),
        ([0, 1], 0, {"a": 1.0, "b": 1.0}, InputError, "needs A < B"),
        ([-9.871, -3.137, 0.001, 4.567, 8.999], 1, {}, InputError, MSG_TOO_FINE),
        ([-1e2, 0, 1e2], 1, {"h": 1e200, "x0": 1.0}, InputError, "not a finite number"),
    ],
)
def test_rejected_requests(
    offsets: list[float],
    m: int,
    options: dict[str, Any],
    kind: type[GeraldNAError],
    message: str,
) -> None:
    def f(x: float) -> float:
        return x**2 if abs(x) < 1e150 else math.inf

    with pytest.raises(kind) as caught:
        undetermined_coefficients(f, offsets, m, **options)
    assert message in caught.value.message


def test_function_required_without_values() -> None:
    with pytest.raises(InputError, match="a function or tabulated values"):
        undetermined_coefficients(None, [0, 1], 1)


def test_non_finite_value_keeps_the_completed_rows() -> None:
    def f(x: float) -> float:
        return math.nan if x > 1.5 else 1.0

    with pytest.raises(InputError) as caught:
        undetermined_coefficients(f, [0, 1, 2], 1)
    assert len(caught.value.steps) == 2


def test_overflow_of_a_term_and_of_the_estimate() -> None:
    with pytest.raises(InputError, match="AFTER TERM 2"):
        undetermined_coefficients(None, [0, 1], 0, values=[1.7e308] * 2, b=2)
    with pytest.raises(InputError, match="ESTIMATE"):
        undetermined_coefficients(None, [0, 1], 1, values=[0.0, 1e300], h=1e-10)


# ---------------------------------------------------------------- adapter


def test_point_count_must_match(entry: CatalogEntry) -> None:
    with pytest.raises(InputError, match="N must equal the number of points"):
        PythonEngine().run(entry, RunRequest.for_entry(entry, {"n": 2}))


def test_table_uses_the_tabulated_values(entry: CatalogEntry) -> None:
    outcome = PythonEngine().run(entry, RunRequest.for_entry(entry, {"table": 1}, preset=2))
    assert outcome.result is not None
    assert outcome.result.value == pytest.approx((0.8912 - 0.7833) / 0.2, rel=1e-12)


@pytest.mark.parametrize(
    ("trace", "message"),
    [
        ("ERROR,code=INPUT,message=x\n", "no RESULT"),
        (
            "RESULT,value=1.0,converged=T,iterations=3,error_num=-1,error_den=6,"
            "error_constant=-0.1,error_derivative=3,h_power=2,global_num=-1,global_den=6,"
            "global_constant=-0.1\n",
            "inconsistent",
        ),
    ],
)
def test_adapter_rejects_inconsistent_traces(entry: CatalogEntry, trace: str, message: str) -> None:
    with pytest.raises(FortranRunError, match=message):
        get_adapter("ch05_p01").result_from_trace(entry, entry.defaults(), parse_trace(trace))

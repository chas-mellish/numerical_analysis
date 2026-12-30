"""Chapter 5: derivative and integration formulas by the method of undetermined coefficients.

Chapter 5 of the book (pp. 95-110, scan in
``legacy_code/fortran/chapter_5/integration_methods_chapter_05.pdf``) describes the method and
leaves the algebra to hand calculation: it prints **no FORTRAN listing**, so this program is new
code written from the text rather than a port.

The method (book p. 95). A formula of the desired form is written with unknown coefficients::

    F(M)(X0)               = (C1*F(X1) + ... + CN*F(XN)) / H**M        (Sections 1 and 2)
    integral of F, A to B  = (C1*F(X1) + ... + CN*F(XN)) * H           (Sections 3, 4 and 5)

with the points at ``X(I) = X0 + S(I)*H``. It must be exact for every polynomial of degree N-1 or
less, that is for F = 1, X, X**2, ..., X**(N-1). Taking X0 = 0 and H = 1 (the book's translation
of the axes, p. 96) each power K gives one linear equation::

    sum over I of  C(I) * S(I)**K  =  the exact derivative or integral of X**K

:func:`undetermined_coefficients` forms these N equations and solves them by elimination and back
substitution in **exact rational arithmetic**, so the coefficients come out as the book prints
them (-3/2, 2, -1/2) and not as rounded decimals.

The error term. The first power P that the formula does *not* integrate or differentiate exactly
leaves the defect E = exact value - formula value, and the Taylor-series argument of Sections 2
and 5 gives::

    true value = formula + E/P! * H**(P-M) * F(P)(XI)      (derivatives)
    true value = formula + E/P! * H**(P+1) * F(P)(XI)      (integrals: the local error)

For an integral repeated over many strips the local errors add up to the global error
``E/P!/(B-A) * (total length) * H**P * F(P)(XI)`` (book p. 105).

Exact arithmetic is limited to 64-bit integers so that the Fortran program can do the same steps:
offsets S (and A, B) are taken to three decimals, and a set of offsets whose fractions outgrow
64 bits is an :class:`~gerald_na.errors.InputError` on both engines, never a wrong answer.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from gerald_na.algorithms._evaluation import evaluate_finite
from gerald_na.algorithms._fortran_format import Rounding, format_es, format_i, render_records
from gerald_na.errors import DegreeError, GeraldNAError, InputError

__all__ = [
    "MAX_OFFSET",
    "MAX_ORDER",
    "MAX_POINTS",
    "MAX_REPEATS",
    "ONE",
    "Rational",
    "UndeterminedCoefficientsResult",
    "UndeterminedCoefficientsStep",
    "conditions",
    "defect",
    "exact_moment",
    "formula_value",
    "msg_degree",
    "msg_points",
    "rational_text",
    "solve_conditions",
    "undetermined_coefficients",
    "verbose_records",
]

MAX_POINTS = 7
"""The book's largest suggestion is a central formula with "five or seven or more points"."""

MAX_ORDER = 4
"""Derivatives beyond the fourth "do not generally appear in applied problems" (p. 97)."""

MAX_REPEATS = 1000
"""Most strips an integration formula may be repeated over (the extended rules, p. 102)."""

MAX_OFFSET = 100
"""Largest offset ``|S|`` (and integration limit) in units of H."""

OFFSET_SCALE = 1000
"""Offsets are exact to three decimals: S = integer/1000."""

INT_LIMIT = 2**63 - 1
"""Largest 64-bit integer: the Fortran program's exact arithmetic."""

_OFFSET_SLACK = 0.01
"""How far 1000*S may be from an integer (rounding of the decimal input in real32)."""


# ---------------------------------------------------------------- exact rational arithmetic


@dataclass(frozen=True, slots=True)
class Rational:
    """A fraction ``num/den`` in lowest terms with ``den > 0``, both within 64 bits."""

    num: int
    den: int = 1

    def __float__(self) -> float:
        return self.num / self.den


ZERO = Rational(0)
ONE = Rational(1)


def _times(a: int, b: int) -> int:
    product = a * b
    if abs(product) > INT_LIMIT:
        raise InputError(MSG_TOO_FINE)
    return product


def _plus(a: int, b: int) -> int:
    total = a + b
    if abs(total) > INT_LIMIT:
        raise InputError(MSG_TOO_FINE)
    return total


def _add(a: Rational, b: Rational) -> Rational:
    g = math.gcd(a.den, b.den)
    num = _plus(_times(a.num, b.den // g), _times(b.num, a.den // g))
    den = _times(a.den // g, b.den)
    g = math.gcd(num, den)
    return Rational(num // g, den // g)


def _neg(a: Rational) -> Rational:
    return Rational(-a.num, a.den)


def _mul(a: Rational, b: Rational) -> Rational:
    g1 = math.gcd(a.num, b.den)
    g2 = math.gcd(b.num, a.den)
    return Rational(_times(a.num // g1, b.num // g2), _times(a.den // g2, b.den // g1))


def _div(a: Rational, b: Rational) -> Rational:
    """``a/b`` for ``b != 0``."""
    inverse = Rational(b.den, b.num) if b.num > 0 else Rational(-b.den, -b.num)
    return _mul(a, inverse)


def rational_text(value: Rational) -> str:
    """``3/2`` as the book writes a fraction, or the integer alone."""
    return str(value.num) if value.den == 1 else f"{value.num}/{value.den}"


# ---------------------------------------------------------------- messages

MSG_TOO_FINE = "THE EXACT FRACTIONS OUTGROW 64-BIT INTEGERS: USE FEWER POINTS OR ROUNDER OFFSETS"


def msg_points(n: int) -> str:
    """``DEGREE`` error text: N outside 1..7."""
    return f"N = {n} IS NOT BETWEEN 1 AND {MAX_POINTS}"


def msg_degree(m: int, n: int) -> str:
    """``DEGREE`` error text: too few points for the derivative (book p. 97)."""
    return (
        f"A DERIVATIVE OF ORDER {m} NEEDS AT LEAST {m + 1} POINTS (GOT {n}): "
        f"ONLY POLYNOMIALS OF DEGREE {m} AND UP HAVE A NONZERO ONE"
    )


# ---------------------------------------------------------------- the method


def exact_moment(m: int, a: Rational, b: Rational, k: int) -> Rational:
    """What the formula must give for F = X**K with X0 = 0, H = 1 (the left side, p. 96/103).

    ``m >= 1``: the M-th derivative of X**K at 0 (M! if K = M, else 0). ``m = 0``: the integral
    of X**K from A to B, ``(B**(K+1) - A**(K+1))/(K+1)``.
    """
    if m >= 1:
        return Rational(math.factorial(m)) if k == m else ZERO
    difference = _add(_power(b, k + 1), _neg(_power(a, k + 1)))
    return _div(difference, Rational(k + 1))


def _power(s: Rational, k: int) -> Rational:
    result = ONE
    for _ in range(k):
        result = _mul(result, s)
    return result


def conditions(
    m: int, a: Rational, b: Rational, offsets: Sequence[Rational]
) -> tuple[tuple[tuple[Rational, ...], Rational], ...]:
    """The N equations of the method: ``(S(I)**K for every I, exact value)`` for K = 0..N-1."""
    return tuple(
        (tuple(_power(s, k) for s in offsets), exact_moment(m, a, b, k))
        for k in range(len(offsets))
    )


def solve_conditions(
    equations: Sequence[tuple[Sequence[Rational], Rational]],
) -> tuple[Rational, ...]:
    """Solve the N equations for the coefficients: elimination, then back substitution.

    No row interchange is needed: with the equations in the order F = 1, X, X**2, ... the J-th
    pivot is the product of S(J) - S(I) over I < J, nonzero for distinct offsets.
    """
    n = len(equations)
    matrix = [list(row) for row, _ in equations]
    right = [value for _, value in equations]
    for j in range(n):
        for i in range(j + 1, n):
            factor = _neg(_div(matrix[i][j], matrix[j][j]))
            for col in range(j, n):
                matrix[i][col] = _add(matrix[i][col], _mul(factor, matrix[j][col]))
            right[i] = _add(right[i], _mul(factor, right[j]))
    solution = [ZERO] * n
    for i in range(n - 1, -1, -1):
        total = right[i]
        for col in range(i + 1, n):
            total = _add(total, _neg(_mul(matrix[i][col], solution[col])))
        solution[i] = _div(total, matrix[i][i])
    return tuple(solution)


def formula_value(
    offsets: Sequence[Rational], coefficients: Sequence[Rational], k: int
) -> Rational:
    """The formula applied to F = X**K with X0 = 0 and H = 1."""
    total = ZERO
    for s, c in zip(offsets, coefficients, strict=True):
        total = _add(total, _mul(c, _power(s, k)))
    return total


def defect(
    m: int,
    a: Rational,
    b: Rational,
    offsets: Sequence[Rational],
    coefficients: Sequence[Rational],
) -> tuple[int, Rational]:
    """The first power P the formula misses and ``E/P!``, the constant of the error term."""
    n = len(offsets)
    for p in range(n, 2 * n + 1):
        miss = _add(exact_moment(m, a, b, p), _neg(formula_value(offsets, coefficients, p)))
        if miss.num != 0:
            return p, _div(miss, Rational(math.factorial(p)))
    # An N-point formula cannot be exact beyond degree 2N-1 (Gauss), so this is unreachable.
    raise AssertionError("no error term found")  # pragma: no cover


# ---------------------------------------------------------------- the result


@dataclass(frozen=True, slots=True)
class UndeterminedCoefficientsStep:
    """One term of the formula.

    ``s`` is the point's offset in units of H and ``num/den`` its exact coefficient (``c`` as a
    decimal); ``x`` is the point X0 + S*H of the first strip, ``f`` the function value there
    (summed over the strips when the formula is repeated) and ``term`` = C*F.
    """

    i: int
    s: float
    num: int
    den: int
    c: float
    x: float
    f: float
    term: float


@dataclass(frozen=True, slots=True)
class UndeterminedCoefficientsResult:
    """Outcome of :func:`undetermined_coefficients`.

    ``value`` is the estimate of the derivative or integral; ``iterations`` the number of points.
    ``error_num/error_den`` (``error_constant`` as a decimal) multiplies
    ``H**h_power * F(error_derivative)(XI)`` in the error term of one application of the formula.
    ``global_constant`` is that constant per unit length for an integral (the global error of the
    extended rule); for a derivative it repeats ``error_constant``.
    """

    value: float
    converged: bool
    iterations: int
    steps: tuple[UndeterminedCoefficientsStep, ...]
    m: int
    n: int
    repeats: int
    table: int
    a: float
    b: float
    x0: float
    h: float
    error_num: int
    error_den: int
    error_constant: float
    error_derivative: int
    h_power: int
    global_num: int
    global_den: int
    global_constant: float

    @property
    def coefficients(self) -> tuple[Rational, ...]:
        """The exact coefficients C(I)."""
        return tuple(Rational(step.num, step.den) for step in self.steps)

    @property
    def offsets(self) -> tuple[Rational, ...]:
        """The exact offsets S(I)."""
        return tuple(_offset(step.s, "S") for step in self.steps)

    def book_text(self, *, carriage_control: bool = False) -> str:
        """The formula, the equations it came from, its error term and the estimate.

        The book prints no program output for this chapter; the layout is this project's, in the
        style of the other programs (``carriage_control=True`` keeps the leading blanks).
        """
        return render_records(_records(self), carriage_control)


def _es(value: float) -> str:
    return format_es(value, 16, 7, rounding=Rounding.NEAREST)


def _records(result: UndeterminedCoefficientsResult) -> list[str]:
    m, n = result.m, result.n
    a, b = _offset(result.a, "A"), _offset(result.b, "B")
    offsets = result.offsets
    error = rational_text(Rational(result.error_num, result.error_den))
    records = [" FORMULA BY THE METHOD OF UNDETERMINED COEFFICIENTS"]
    if m == 0:
        records.append(
            f" INTEGRAL FROM S = {rational_text(a)} TO S = {rational_text(b)}, {n} POINTS"
        )
    else:
        records.append(f" DERIVATIVE OF ORDER {m} AT S = 0, {n} POINTS")
    records += ["", " EQUATIONS (X0 = 0, H = 1)"]
    for k, (row, value) in enumerate(conditions(m, a, b, offsets)):
        left = " + ".join(f"({rational_text(p)})C{i}" for i, p in enumerate(row, start=1))
        records.append(f" F = X**{k}:  {rational_text(value)} = {left}")
    records += ["", "   I         S             C               X            F(X)"]
    records.extend(
        f" {format_i(step.i, 3)}{rational_text(s):>10}{rational_text(c):>14}"
        f"{_es(step.x)}{_es(step.f)}"
        for step, s, c in zip(result.steps, offsets, result.coefficients, strict=True)
    )
    records.append("")
    if m == 0:
        records.append(" INTEGRAL = H * SUM OF C*F(X)")
        records.append(
            f" LOCAL ERROR = ({error}) H**{result.h_power} F({result.error_derivative})(XI)"
        )
        extended = rational_text(Rational(result.global_num, result.global_den))
        records.append(
            f" GLOBAL ERROR = ({extended}) (LENGTH) H**{result.error_derivative}"
            f" F({result.error_derivative})(XI)"
        )
        if result.repeats > 1:
            records.append(f" REPEATED OVER {result.repeats} STRIPS (F(X) IS THE SUM)")
    else:
        records.append(f" DERIVATIVE = (SUM OF C*F(X)) / H**{m}")
        records.append(f" ERROR = ({error}) H**{result.h_power} F({result.error_derivative})(XI)")
    records.append(f" ESTIMATE = {_es(result.value).strip()}")
    return records


def verbose_records(result: UndeterminedCoefficientsResult) -> list[str]:
    """The check of the formula on F = X**K, K = 0..P: exact up to P-1, not at P."""
    a, b = _offset(result.a, "A"), _offset(result.b, "B")
    records = [" CHECK WITH X0 = 0, H = 1:"]
    for k in range(result.error_derivative + 1):
        exact = exact_moment(result.m, a, b, k)
        formula = formula_value(result.offsets, result.coefficients, k)
        records.append(
            f"   F = X**{k}: EXACT = {rational_text(exact)}  FORMULA = {rational_text(formula)}"
            f"  DIFFERENCE = {rational_text(_add(exact, _neg(formula)))}"
        )
    return records


# ---------------------------------------------------------------- the program


def _offset(value: float, name: str) -> Rational:
    """A decimal offset as an exact fraction of 1000 (:class:`InputError` if it is not one)."""
    scaled = value * OFFSET_SCALE
    if not math.isfinite(scaled) or abs(value) > MAX_OFFSET:
        raise InputError(f"{name} = {value!r} is outside -{MAX_OFFSET} to {MAX_OFFSET}")
    nearest = round(scaled)
    if abs(scaled - nearest) > _OFFSET_SLACK:
        raise InputError(f"{name} = {value!r} has more than three decimals")
    g = math.gcd(nearest, OFFSET_SCALE)
    return Rational(nearest // g, OFFSET_SCALE // g)


def _check_options(m: int, n: int, repeats: int, table: bool) -> None:
    if not 0 <= m <= MAX_ORDER:
        raise InputError(f"M must be 0 (integral) to {MAX_ORDER}, got {m}")
    if not 1 <= n <= MAX_POINTS:
        raise DegreeError(msg_points(n))
    if n <= m:
        raise DegreeError(msg_degree(m, n))
    if not 1 <= repeats <= MAX_REPEATS:
        raise InputError(f"the number of strips must be 1 to {MAX_REPEATS}, got {repeats}")
    if repeats > 1 and m != 0:
        raise InputError("only an integration formula (M = 0) can be repeated over strips")
    if repeats > 1 and table:
        raise InputError("tabulated values cover one strip only: set the strips to 1")


def undetermined_coefficients(
    f: Callable[[float], float] | None,
    offsets: Sequence[float],
    m: int,
    *,
    a: float = 0.0,
    b: float = 1.0,
    x0: float = 0.0,
    h: float = 1.0,
    repeats: int = 1,
    values: Sequence[float] | None = None,
) -> UndeterminedCoefficientsResult:
    """Derive the formula for ``offsets`` and apply it.

    Args:
        f: the function, evaluated at ``x0 + s*h``; unused (may be ``None``) with ``values``.
        offsets: S(I), the points in units of H relative to X0 (distinct, three decimals).
        m: 0 for an integral from ``x0 + a*h`` to ``x0 + b*h``, else the order of the derivative
            at X0. ``a`` and ``b`` are ignored for a derivative.
        repeats: apply an integration formula to this many successive strips of length
            ``(b - a)*h`` (the extended rules).
        values: tabulated F at the points instead of ``f``.

    Raises:
        DegreeError: N outside 1..7, or N <= M.
        InputError: equal, out-of-range or too fine offsets; A >= B for an integral; H not
            positive; or a function value, or the estimate, that is not finite (carrying the
            rows completed before it).
    """
    n = len(offsets)
    _check_options(m, n, repeats, values is not None)
    if not math.isfinite(x0):
        raise InputError(f"X0 must be a finite number, got {x0!r}")
    if not (math.isfinite(h) and h > 0.0):
        raise InputError(f"H must be a positive finite number, got {h!r}")
    if values is not None and (len(values) != n or not all(math.isfinite(v) for v in values)):
        raise InputError(f"{n} finite function values are needed, one per point")
    exact = [_offset(float(s), f"S({i})") for i, s in enumerate(offsets, start=1)]
    for i in range(n):
        for j in range(i + 1, n):
            if exact[i] == exact[j]:
                raise InputError(f"S({i + 1}) AND S({j + 1}) ARE EQUAL: THE POINTS MUST DIFFER")
    lower, upper = _offset(float(a), "A"), _offset(float(b), "B")
    if m == 0 and float(lower) >= float(upper):
        raise InputError(f"the integral needs A < B, got A = {a!r} and B = {b!r}")

    # The formula: exact, independent of X0 and H.
    coefficients = solve_conditions(conditions(m, lower, upper, exact))
    p, error = defect(m, lower, upper, exact, coefficients)
    length = _add(upper, _neg(lower))
    overall = _div(error, length) if m == 0 else error

    # The estimate: floating point, in the same order as the Fortran program.
    steps: list[UndeterminedCoefficientsStep] = []

    def failed(exc: GeraldNAError) -> GeraldNAError:
        exc.steps = tuple(steps)
        exc.book_output = ""
        return exc

    width = float(length)
    total = 0.0
    for i, (s, c) in enumerate(zip(exact, coefficients, strict=True), start=1):
        s_real, c_real = float(s), float(c)
        x = x0 + s_real * h
        if values is not None:
            ordinate = float(values[i - 1])
        elif f is None:
            raise InputError("a function or tabulated values are needed")
        else:
            ordinate = 0.0
            for strip in range(repeats):
                at = x0 + (s_real + strip * width) * h
                try:
                    ordinate = ordinate + evaluate_finite(f, at)
                except GeraldNAError as exc:
                    raise failed(exc) from None
        term = c_real * ordinate
        total = total + term
        if not (math.isfinite(term) and math.isfinite(total)):
            raise failed(InputError(f"THE SUM IS NOT A FINITE NUMBER AFTER TERM {i}"))
        steps.append(
            UndeterminedCoefficientsStep(
                i=i, s=s_real, num=c.num, den=c.den, c=c_real, x=x, f=ordinate, term=term
            )
        )
    if m == 0:
        value = total * h
    else:
        scale = 1.0
        for _ in range(m):
            scale = scale * h
        value = total / scale if scale > 0.0 else math.inf
    if not math.isfinite(value):
        raise failed(InputError("THE ESTIMATE IS NOT A FINITE NUMBER"))

    return UndeterminedCoefficientsResult(
        value=value,
        converged=True,
        iterations=n,
        steps=tuple(steps),
        m=m,
        n=n,
        repeats=repeats,
        table=int(values is not None),
        a=float(lower),
        b=float(upper),
        x0=float(x0),
        h=float(h),
        error_num=error.num,
        error_den=error.den,
        error_constant=float(error),
        error_derivative=p,
        h_power=p + 1 if m == 0 else p - m,
        global_num=overall.num,
        global_den=overall.den,
        global_constant=float(overall),
    )

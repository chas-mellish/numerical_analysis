"""Engine adapter of ``ch05_p01`` (:mod:`gerald_na.algorithms.undetermined_coefficients`).

Data cards (generic serialization): ``M N STRIPS TABLE``, ``A B``, ``X0 H``, then ``N`` cards
``S F``. ``n`` must equal the number of points (:meth:`~UndeterminedCoefficientsAdapter.
input_problems`). With ``table = 1`` the F column of the points is used and the function is
ignored; with ``table = 0`` the function is evaluated and the F column is ignored. Trace
(``fortran/app/ch05_p01_undetermined_coefficients.f90``)::

    STEP,i=<int>,s=<r>,num=<int>,den=<int>,c=<r>,x=<r>,f=<r>,term=<r>      one per point
    RESULT,value=<r>,converged=T,iterations=<n>,error_num=<int>,error_den=<int>,
           error_constant=<r>,error_derivative=<int>,h_power=<int>,global_num=<int>,
           global_den=<int>,global_constant=<r>
"""

import random
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, ClassVar

from gerald_na.algorithms._fortran_format import render_records
from gerald_na.algorithms.undetermined_coefficients import (
    MAX_POINTS,
    UndeterminedCoefficientsResult,
    UndeterminedCoefficientsStep,
    undetermined_coefficients,
    verbose_records,
)
from gerald_na.engines.adapters._common import int_input, real_input, trace_real, verbose_header
from gerald_na.engines.programs import Function, ProgramAdapter
from gerald_na.engines.trace import Trace
from gerald_na.errors import FortranRunError
from gerald_na.registry import CatalogEntry
from gerald_na.registry.models import InputValue

__all__ = ["UndeterminedCoefficientsAdapter"]


def _points(inputs: Mapping[str, InputValue]) -> tuple[tuple[float, float], ...]:
    value = inputs["points"]
    if not isinstance(value, tuple) or not all(
        isinstance(point, tuple) and len(point) == 2 for point in value
    ):
        raise TypeError(f"input 'points' must be a list of (S, F) pairs, got {value!r}")
    return tuple((float(point[0]), float(point[1])) for point in value)  # type: ignore[index]


class UndeterminedCoefficientsAdapter(ProgramAdapter):
    """``undetermined_coefficients(f, offsets, m, ...)`` and its ``STEP``/``RESULT`` records."""

    program_id: ClassVar[str] = "ch05_p01"
    result_type: ClassVar[type] = UndeterminedCoefficientsResult
    step_type: ClassVar[type] = UndeterminedCoefficientsStep
    count_inputs: ClassVar[Mapping[str, str]] = MappingProxyType({"n": "points"})
    parity_outcomes: ClassVar[frozenset[str]] = frozenset({"OK", "INPUT", "DEGREE"})
    parity_cases: ClassVar[Mapping[str, Mapping[str, InputValue]]] = MappingProxyType(
        {
            "problem_11_table": {
                "m": 2,
                "table": 1,
                "x0": 0.92,
                "h": 0.05,
                "points": ((-1.0, 18.402), (0.0, 19.307), (0.4, 19.006)),
            },
            "extended_simpson": {
                "m": 0,
                "strips": 5,
                "b": 2.0,
                "x0": 0.5,
                "points": ((0.0, 0.0), (1.0, 0.0), (2.0, 0.0)),
            },
            "three_decimal_offsets": {
                "m": 0,
                "a": -0.125,
                "b": 1.333,
                "points": ((-0.407, 0.0), (0.5, 0.0), (1.001, 0.0)),
            },
            "fractions_too_fine": {
                "m": 1,
                "n": 5,
                "points": ((-9.871, 0.0), (-3.137, 0.0), (0.001, 0.0), (4.567, 0.0), (8.999, 0.0)),
            },
            "too_few_points": {"m": 3},
            "equal_offsets": {"points": ((1.0, 0.0), (0.0, 0.0), (1.0, 0.0))},
        }
    )

    def input_problems(
        self, entry: CatalogEntry, inputs: Mapping[str, InputValue]
    ) -> dict[str, str]:
        n, points = int_input(inputs, "n"), _points(inputs)
        if n != len(points):
            return {
                "n": f"input 'n' is {n} but 'points' has {len(points)} rows: "
                "N must equal the number of points S, F"
            }
        return {}

    def run_python(
        self, entry: CatalogEntry, inputs: Mapping[str, InputValue], function: Function | None
    ) -> UndeterminedCoefficientsResult:
        points = _points(inputs)
        return undetermined_coefficients(
            function,
            [s for s, _ in points],
            int_input(inputs, "m"),
            a=real_input(inputs, "a"),
            b=real_input(inputs, "b"),
            x0=real_input(inputs, "x0"),
            h=real_input(inputs, "h"),
            repeats=int_input(inputs, "strips"),
            values=[f for _, f in points] if int_input(inputs, "table") == 1 else None,
        )

    def random_inputs(self, entry: CatalogEntry, rng: random.Random) -> dict[str, Any] | None:
        """Formulas on 1 to 7 distinct points, mostly whole or half steps from X0.

        About one set in ten asks for a derivative its points cannot give (``DEGREE``).
        """
        n = rng.randint(1, MAX_POINTS)
        m = rng.randint(0, 4) if rng.random() < 0.1 else rng.randint(0, min(n - 1, 4))
        grid = [k / 2 for k in range(-8, 9)] if rng.random() < 0.5 else list(range(-4, 5))
        table = rng.randint(0, 1)
        a = rng.randint(-4, 2)
        return {
            "m": m,
            "n": n,
            "strips": rng.randint(1, 20) if m == 0 and table == 0 else 1,
            "table": table,
            "a": float(a),
            "b": float(a + rng.randint(1, 4)),
            "x0": rng.uniform(0.5, 5.0),
            "h": 10.0 ** rng.uniform(-3.0, 0.0),
            "points": [[float(s), rng.uniform(-50.0, 50.0)] for s in rng.sample(grid, n)],
        }

    def result_from_trace(
        self, entry: CatalogEntry, inputs: Mapping[str, InputValue], trace: Trace
    ) -> UndeterminedCoefficientsResult:
        record = trace.result
        if record is None:
            raise FortranRunError("undetermined coefficients trace has no RESULT record")
        steps: tuple[UndeterminedCoefficientsStep, ...] = tuple(self.steps_from_trace(entry, trace))
        iterations = record.integer("iterations")
        n = int_input(inputs, "n")
        if iterations != n or [step.i for step in steps] != list(range(1, n + 1)):
            raise FortranRunError(
                f"undetermined coefficients trace is inconsistent: iterations={iterations} with "
                f"{len(steps)} STEP records for {n} points"
            )
        return UndeterminedCoefficientsResult(
            value=record.real("value"),
            converged=record.logical("converged"),
            iterations=iterations,
            steps=steps,
            m=int_input(inputs, "m"),
            n=n,
            repeats=int_input(inputs, "strips"),
            table=int_input(inputs, "table"),
            a=real_input(inputs, "a"),
            b=real_input(inputs, "b"),
            x0=real_input(inputs, "x0"),
            h=real_input(inputs, "h"),
            error_num=record.integer("error_num"),
            error_den=record.integer("error_den"),
            error_constant=record.real("error_constant"),
            error_derivative=record.integer("error_derivative"),
            h_power=record.integer("h_power"),
            global_num=record.integer("global_num"),
            global_den=record.integer("global_den"),
            global_constant=record.real("global_constant"),
        )

    def verbose_text(
        self,
        entry: CatalogEntry,
        inputs: Mapping[str, InputValue],
        result: UndeterminedCoefficientsResult,
        *,
        preset: int | None = None,
        function: Function | None = None,
    ) -> str:
        """The driver's ``--verbose`` extras: the check of every power, then the terms."""
        records = verbose_header(entry, preset, function)
        if result.table:
            records.append(" TABULATED VALUES USED INSTEAD OF F(X)")
        records.append(f" DATA CARD: X0 = {trace_real(result.x0)}  H = {trace_real(result.h)}")
        records.extend(verbose_records(result))
        records.extend(
            f"   TERM {step.i}: C = {trace_real(step.c)}  F = {trace_real(step.f)}"
            f"  C*F = {trace_real(step.term)}"
            for step in result.steps
        )
        records.append(f" VALUE = {trace_real(result.value)}")
        return render_records(records, carriage_control=False)

# Chapter 5 problems: worked solutions

All 34 problems of C. F. Gerald, *Applied Numerical Analysis*, Chapter 5 (pp. 106 to 110), solved
with the `ch05_p01` program. Every number below is checked by
`python/tests/unit/test_chapter_05_problems.py`.

Notation: fᵢ is f(x₀ + i·h). Each error term is written so that *true value = formula + error*,
and errors of estimates are also *true value − estimate*. ξ is an unknown point among the points
used.

## Section 1: derivative formulas

**1. Formulas from values on the left.**

* f₀′ = (f₀ − f₋₁)/h, with error ½ h f″(ξ)
* f₀′ = (3f₀ − 4f₋₁ + f₋₂)/(2h), with error ⅓ h² f‴(ξ)

These are Eqs. (1.4) and (1.6) with h replaced by −h.

**2. Four forward points.** The equations for f = 1, x, x², x³ (x₀ = 0, h = 1) are

    0 = c0 +  c1 +  c2 +   c3
    1 =       c1 + 2c2 +  3c3
    0 =       c1 + 4c2 +  9c3
    0 =       c1 + 8c2 + 27c3

which give f₀′ = (−11f₀ + 18f₁ − 9f₂ + 2f₃)/(6h), with error −¼ h³ f⁗(ξ).

**3. Four points on both sides.** f₀′ = (−2f₋₁ − 3f₀ + 6f₁ − f₂)/(6h), with error (1/12) h³ f⁗(ξ).
The constant is a third of that in Problem 2.

**4. Second-derivative formulas.**

| Points | Formula for h²·f₀″ | Error term |
|---|---|---|
| (a) f₀, f₁, f₂ | f₀ − 2f₁ + f₂ | −h f‴(ξ) |
| (b) f₋₁, f₀, f₁, f₂ | f₋₁ − 2f₀ + f₁ + 0·f₂ | −(1/12) h² f⁗(ξ) |
| (c) f₋₂, f₋₁, f₁, f₂ | (f₋₂ − f₋₁ − f₁ + f₂)/3 | −(5/12) h² f⁗(ξ) |
| (d) f₋₃, f₋₁, f₀, f₂ | (f₋₃ + 5f₋₁ − 10f₀ + 4f₂)/15 | −(5/12) h² f⁗(ξ) |

In (b) the coefficient of f₂ is zero: the extra point adds nothing to Eq. (1.10).

**5. Unevenly spaced points.** With x_L = x₀ − h and x_R = x₀ + αh the equations are

    0 = cL + c0 + cR
    0 = -cL + α cR
    2 = cL + α² cR

The second gives c_L = α c_R, and the third then gives c_R = 2/(α(1 + α)). So

    f0'' = 2 [α fL − (1 + α) f0 + fR] / (α (1 + α) h²)

**6. The case α = 1.** The formula becomes 2[f_L − 2f₀ + f_R]/(2h²) = (f₋₁ − 2f₀ + f₁)/h², which is
Eq. (1.10).

**7. Eqs. (1.11) and (1.12).** With the points −2, −1, 0, 1, 2 the right-hand sides are
(0, 0, 0, 6, 0) for the third derivative and (0, 0, 0, 0, 24) for the fourth. The solutions are
(−1, 2, 0, −2, 1)/2 and (1, −4, 6, −4, 1), as the book states.

**8. The derivative of sin x at 1.0** from the four-decimal table, h = 0.1. The true value is
cos 1 = 0.54030.

| Part | Formula | Estimate | Error |
|---|---|---|---|
| (a) | Eq. (1.4) | 0.4970 | 0.0433 |
| (b) | Eq. (1.6) | 0.5415 | −0.0012 |
| (c) | Eq. (1.9) | 0.5395 | 0.0008 |
| (d) | Problem 1, two points | 0.5820 | −0.0417 |
| (d) | Problem 1, three points | 0.5435 | −0.0032 |
| (e) | Problem 2 | 0.5405 | −0.0002 |
| (f) | Problem 3 | 0.5402 | 0.0001 |

**9. The second derivative of sin x at 1.1.** The true value is −sin 1.1 = −0.89121.

| Formula | Estimate | Error |
|---|---|---|
| (a) Eq. (1.10) | −0.8900 | −0.0012 |
| (b) Problem 4(a) | −0.9200 | 0.0288 |
| (b) Problem 4(b) | −0.8900 | −0.0012 |
| (b) Problem 4(c) | −0.8867 | −0.0045 |
| (b) Problem 4(d) | −0.8847 | −0.0065 |

**10. Derivatives of ln x at 0.50**, h = 0.02. The answer depends strongly on how many decimals the
table of logarithms has.

| Derivative | Exact | 4 decimals | 5 decimals | Full precision |
|---|---|---|---|---|
| first, Eq. (1.9) | 2 | 2.0025 | 2.0010 | 2.0011 |
| second, Eq. (1.10) | −4 | −4.25 | −4.00 | −4.0032 |
| third, Eq. (1.11) | 16 | 6.25 | 16.25 | 16.077 |
| fourth, Eq. (1.12) | −96 | 1875 | −125 | −96.51 |

A rounding error of 5 × 10⁻⁵ in f is divided by h⁴ = 1.6 × 10⁻⁷ in the fourth derivative, so a
four-decimal table is useless there.

**11. Experimental data.** x₀ = 0.92, h = 0.05 and α = 0.02/0.05 = 0.4. The formula of Problem 5
gives f″ ≈ −947.1. The same three points give f₀′ = (−(2/7)f_L − (3/2)f₀ + (25/14)f_R)/h ≈ −5.58.

## Section 2: error terms for derivatives

**12. Two O(h) formulas.** Expand about x₀:

* f₋₁ = f₀ − hf₀′ + ½h²f″(ξ), so (f₀ − f₋₁)/h = f₀′ − ½hf″(ξ) and the error is ½hf″(ξ) = O(h).
* f₁ = f₀ + hf₀′ + ½h²f₀″ + (1/6)h³f‴(ξ₁) and f₂ = f₀ + 2hf₀′ + 2h²f₀″ + (8/6)h³f‴(ξ₂). Then
  f₂ − 2f₁ + f₀ = h²f₀″ + h³[(4/3)f‴(ξ₂) − (1/3)f‴(ξ₁)]. The error approaches −hf₀‴ = O(h).

**13. Eq. (2.7).** f₁ − f₋₁ = 2hf₀′ + (h³/6)[f‴(ξ₁) + f‴(ξ₂)]. If f‴ is continuous the bracket is
2f‴(ξ) for some ξ between ξ₁ and ξ₂, so f₀′ = (f₁ − f₋₁)/(2h) − (1/6)h²f‴(ξ).

**14. Error terms of Eqs. (1.11) and (1.12).** The first powers missed are x⁵ and x⁶:

* (a) for f‴: exact 0, formula 30, so E/5! = −30/120 and the error is −¼ h² f⁽⁵⁾(ξ).
* (b) for f⁗: exact 0, formula 120, so E/6! = −120/720 and the error is −(1/6) h² f⁽⁶⁾(ξ).

**15. Uneven spacing.** Applied to x³ (h = 1), the formula of Problem 5 gives
2[−α + α³]/(α(1 + α)) = 2(α − 1), while the exact value is 0. The error is therefore
−(1/3)(α − 1) h f‴, which is O(h) unless α = 1. Then the x³ term vanishes and the x⁴ term leaves
−(1/12) h² f⁗, which is O(h²).

**16. Eq. (1.10) by Taylor series.** Adding y₁ = y₀ + hy₀′ + ½h²y₀″ + (1/6)h³y₀‴ + (1/24)h⁴y⁗(ξ₁)
and the same expansion of y₋₁ eliminates y₀′ and y₀‴:
y₁ + y₋₁ = 2y₀ + h²y₀″ + (1/12)h⁴y⁗(ξ), so y₀″ = (y₁ − 2y₀ + y₋₁)/h² − (1/12)h²y⁗(ξ).

**17. Eqs. (1.11) and (1.12) by Taylor series.** Subtracting expansions leaves only odd
derivatives, and adding them leaves only even ones:

* (a) f₁ − f₋₁ = 2hf₀′ + (1/3)h³f₀‴ + (1/60)h⁵f₀⁽⁵⁾ + … and
  f₂ − f₋₂ = 4hf₀′ + (8/3)h³f₀‴ + (8/15)h⁵f₀⁽⁵⁾ + … . Subtracting twice the first from the second
  removes f₀′: f₂ − 2f₁ + 2f₋₁ − f₋₂ = 2h³f₀‴ + ½h⁵f₀⁽⁵⁾ + … . Dividing by 2h³ gives Eq. (1.11)
  with error −¼h²f⁽⁵⁾.
* (b) f₁ + f₋₁ = 2f₀ + h²f₀″ + (1/12)h⁴f₀⁗ + (1/360)h⁶f₀⁽⁶⁾ + … and
  f₂ + f₋₂ = 2f₀ + 4h²f₀″ + (4/3)h⁴f₀⁗ + (8/45)h⁶f₀⁽⁶⁾ + … . Subtracting four times the first
  removes f₀″: f₂ − 4f₁ + 6f₀ − 4f₋₁ + f₋₂ = h⁴f₀⁗ + (1/6)h⁶f₀⁽⁶⁾ + … . Dividing by h⁴ gives
  Eq. (1.12) with error −(1/6)h²f⁽⁶⁾.

**18. Bounds on the errors of Problem 8.**

* (a) The error is −½hf″(ξ) = 0.05 sin ξ with 1.0 < ξ < 1.1, so it lies between 0.0421 and 0.0446.
  The actual error is 0.0433.
* (c) The error is −(1/6)h²f‴(ξ) = (0.01/6) cos ξ with 0.9 < ξ < 1.1, so it lies between 0.00076
  and 0.00104. The actual error is 0.00080.

**19. Bounds without knowing the function.** Eq. (1.10) applied to the table gives f″ ≈ −0.85 at
x = 1.0 and −0.89 at 1.1. The error of 8(a) should then lie between 0.0425 and 0.0445, and the
actual 0.0433 does. For 8(c) the third derivative is needed. Eq. (1.11) gives −0.60, −0.60 and
−0.35 at 0.9, 1.0 and 1.1, so the bounds are 0.0006 and 0.0010, and the actual 0.0008 lies between
them. The third derivatives are rough because the table is rounded to four decimals.

## Section 3: integration formulas

**20. Simpson's 3/8 rule.** Four points 0, 1, 2, 3 and the interval 0 to 3 give the coefficients
3/8, 9/8, 9/8, 3/8:

    integral from x0 to x0+3h of f dx = (3h/8)(f0 + 3f1 + 3f2 + f3)

**21, 22 and 23. The integral of eˣ from 0 to 1.** The exact value is 1.7182818. Problem 21 names
Eq. (1.7), a derivative formula; Eq. (3.6), the extended trapezoidal rule, must be meant.

| Problem | Rule | h | Estimate | Error |
|---|---|---|---|---|
| 21 | trapezoidal | 0.25 | 1.727222 | −0.008940 |
| 22 | trapezoidal | 0.1 | 1.719713 | −0.001432 |
| 23 | Simpson 1/3 | 0.25 | 1.718319 | −0.000037 |

In Problem 22 the error is 6.24 times smaller; the h² law predicts (0.25/0.1)² = 6.25. In Problem 23
it is about 242 times smaller than in Problem 21.

**24. Extended 3/8 rule.** With n subintervals, n divisible by 3 and h = (b − a)/n:

    (3h/8)[f0 + 3f1 + 3f2 + 2f3 + 3f4 + 3f5 + 2f6 + ... + 3f(n-1) + fn]

**25. Experimental data from x = 10 to 16.** (a) Trapezoidal rule: 65.7. (b) Simpson's 1/3 rule:
65.0. (c) Simpson's 3/8 rule: 64.725.

**26. The two Simpson rules together, x = 10 to 15.** There are five panels, so one rule takes two
and the other three. The 1/3 rule on 10 to 12 and the 3/8 rule on 12 to 15 give 47.992. The 3/8
rule on 10 to 13 and the 1/3 rule on 13 to 15 give 47.637. The book does not say which order to
use; the difference shows how uncertain the result is for such coarse data.

## Section 4: points outside the interval

**27.** Eq. (4.2) with x = 0, −1, −2, −3 gives 1.5773, an error of 0.1410.

**28.** Eq. (4.3) with x = 1, 0, −1, −2 gives 1.7400, an error of −0.0217. Extrapolating (Problem
27) is about 6.5 times less accurate.

**29. Eq. (4.4).** With the origin at xₙ and h = 1 the points are −2, −1, 0 and the integral runs
from −3 to 1. The equations for f = 1, x, x² are

    4    = c0 + c1 + c2
    -4   = -2c0 - c1
    28/3 = 4c0 + c1

Adding the last two gives 2c₀ = 16/3, so c₀ = 8/3, c₁ = −4/3 and c₂ = 8/3. That is
(4h/3)(2fₙ₋₂ − fₙ₋₁ + 2fₙ).

**30.** Eq. (4.4) with x = 0.25, 0.50, 0.75 gives 1.717777, an error of 0.000505. This is about 14
times the error of Problem 23.

## Section 5: errors of integration formulas

**31. Local error of Simpson's 1/3 rule.** The rule is exact for x³ (both sides are 4 on the
interval 0 to 2). For x⁴ the integral is 32/5 and the formula gives 20/3, so E = −4/15 and
E/4! = −1/90. The local error is −(1/90)h⁵f⁗(ξ).

**32. Global error.** The interval holds (b − a)/(2h) applications, and the sum of their f⁗(ξᵢ) is
that number times f⁗(ξ). So the global error is −(1/90)h⁵ · (b − a)/(2h) · f⁗(ξ) =
−((b − a)/180)h⁴f⁗(ξ).

**33. Simpson's 3/8 rule.** There are (b − a)/(3h) applications, so the global error is
−(3/80)h⁵ · (b − a)/(3h) · f⁗(ξ) = −((b − a)/80)h⁴f⁗(ξ). That is 180/80 = 2.25 times the 1/3 rule's,
roughly the "twice" of the book.

**34. Bounds on the errors.** Every derivative of eˣ lies between 1 and e on [0, 1].

| Problem | Error term | Bounds | Actual error |
|---|---|---|---|
| 21 | −(1/12)h²f″ | −0.01416 to −0.00521 | −0.00894 |
| 22 | −(1/12)h²f″ | −0.00227 to −0.00083 | −0.00143 |
| 23 | −(1/180)h⁴f⁗ | −0.0000590 to −0.0000217 | −0.0000370 |
| 30 | (28/90)h⁵f⁗ | 0.000304 to 0.000826 | 0.000505 |

Every actual error lies within its bounds.

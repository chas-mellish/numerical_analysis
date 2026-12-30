!> Formulas by the method of undetermined coefficients, C. F. Gerald, Applied Numerical
!> Analysis, Chapter 5 (pp. 95-110). The book prints no listing for this chapter: this module is
!> new code written from the text (scan: legacy_code/fortran/chapter_5/).
!>
!> `undetermined_coefficients(f, offsets, m, ...)` finds C(1..N) such that
!>
!>     F(M)(X0)              = (C1*F(X1) + ... + CN*F(XN))/H**M      M >= 1
!>     integral, A to B      = (C1*F(X1) + ... + CN*F(XN))*H         M = 0
!>
!> with X(I) = X0 + S(I)*H, is exact for F = 1, X, ..., X**(N-1). With X0 = 0 and H = 1 (p. 96)
!> each power K gives one equation, sum C(I)*S(I)**K = exact derivative or integral of X**K.
!> `solve_conditions` solves them by elimination and back substitution in exact rational
!> arithmetic (type `rational`, 64-bit integers), so the coefficients are the book's fractions.
!> `defect` finds the first power P the formula misses and the constant E/P! of its error term,
!> E/P! * H**(P-M) * F(P)(XI) for a derivative and E/P! * H**(P+1) * F(P)(XI) for an integral.
!>
!> Every operation is in the same order as gerald_na.algorithms.undetermined_coefficients, so
!> the two engines agree bit for bit. A fraction that outgrows 64 bits becomes `invalid`
!> (denominator 0), which every later operation propagates; the run then ends with
!> status_too_fine instead of a wrong answer.
module undetermined_mod
   use, intrinsic :: iso_fortran_env, only: int64
   use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
   use precision, only: wp
   use functions_mod, only: real_function
   implicit none
   private

   public :: rational, undetermined_step, undetermined_result
   public :: undetermined_coefficients, to_offset, exact_moment, formula_value, power
   public :: rational_text, to_real, operator(+), operator(*), operator(/), operator(-)

   !> Most points, highest derivative, most strips, largest offset in units of H.
   integer, parameter, public :: max_points = 7
   integer, parameter, public :: max_order = 4
   integer, parameter, public :: max_repeats = 1000
   integer, parameter, public :: max_offset = 100
   !> Offsets are exact to three decimals.
   integer, parameter :: offset_scale = 1000

   !> Status codes of `undetermined_result%status`.
   enum, bind(c)
      enumerator :: status_ok = 0
      enumerator :: status_bad_order = 1
      enumerator :: status_bad_points = 2
      enumerator :: status_too_few_points = 3
      enumerator :: status_bad_repeats = 4
      enumerator :: status_bad_step = 5
      enumerator :: status_bad_values = 6
      enumerator :: status_bad_offset = 7
      enumerator :: status_equal_offsets = 8
      enumerator :: status_bad_interval = 9
      enumerator :: status_too_fine = 10
      enumerator :: status_invalid_value = 11
      enumerator :: status_overflow = 12
   end enum
   public :: status_ok, status_bad_order, status_bad_points, status_too_few_points
   public :: status_bad_repeats, status_bad_step, status_bad_values, status_bad_offset
   public :: status_equal_offsets, status_bad_interval, status_too_fine, status_invalid_value
   public :: status_overflow

   !> num/den in lowest terms with den > 0; den = 0 marks a value that outgrew 64 bits.
   type :: rational
      integer(int64) :: num = 0_int64
      integer(int64) :: den = 1_int64
   end type rational

   type(rational), parameter :: invalid = rational(0_int64, 0_int64)
   type(rational), parameter :: zero = rational(0_int64, 1_int64)
   type(rational), parameter :: one = rational(1_int64, 1_int64)

   !> One term of the formula: point I at offset S, exact coefficient C, X = X0 + S*H of the
   !> first strip, F there (summed over the strips) and TERM = C*F.
   type :: undetermined_step
      integer :: i = 0
      type(rational) :: s
      type(rational) :: c
      real(wp) :: x = 0.0_wp
      real(wp) :: f = 0.0_wp
      real(wp) :: term = 0.0_wp
   end type undetermined_step

   type :: undetermined_result
      !> The estimate of the derivative or integral.
      real(wp) :: value = 0.0_wp
      logical :: converged = .false.
      integer :: iterations = 0
      integer :: status = status_ok
      integer :: m = 0
      integer :: n = 0
      integer :: repeats = 1
      type(rational) :: a
      type(rational) :: b
      !> E/P!, the constant of the error term; per unit length for an integral in `overall`.
      type(rational) :: error
      type(rational) :: overall
      !> P, the order of the derivative in the error term, and the power of H before it.
      integer :: error_derivative = 0
      integer :: h_power = 0
      !> status_equal_offsets: the first equal pair; status_overflow: the term.
      integer :: bad_i = 0
      integer :: bad_j = 0
      !> status_invalid_value: the argument of the function value that is not finite.
      real(wp) :: failed_at = 0.0_wp
      type(undetermined_step), allocatable :: steps(:)
   end type undetermined_result

   interface operator(+)
      module procedure add
   end interface operator(+)
   interface operator(-)
      module procedure negate
   end interface operator(-)
   interface operator(*)
      module procedure multiply
   end interface operator(*)
   interface operator(/)
      module procedure divide
   end interface operator(/)

contains

   ! ---------------------------------------------------------------------------------------
   ! Exact rational arithmetic
   ! ---------------------------------------------------------------------------------------

   !> Greatest common divisor (non-negative; gcd(0, b) = |b|).
   pure integer(int64) function gcd(a, b)
      integer(int64), intent(in) :: a, b
      integer(int64) :: u, v, r

      u = abs(a)
      v = abs(b)
      do while (v /= 0_int64)
         r = mod(u, v)
         u = v
         v = r
      end do
      gcd = u
   end function gcd

   !> a*b, or ok = .false. when it does not fit in 64 bits (`ok` is never set to .true.).
   pure subroutine times(a, b, product_ab, ok)
      integer(int64), intent(in) :: a, b
      integer(int64), intent(out) :: product_ab
      logical, intent(inout) :: ok

      product_ab = 0_int64
      if (b /= 0_int64) then
         if (abs(a) > huge(a)/abs(b)) then
            ok = .false.
         else
            product_ab = a*b
         end if
      end if
   end subroutine times

   pure type(rational) function add(a, b) result(c)
      type(rational), intent(in) :: a, b
      integer(int64) :: g, left, right, den
      logical :: ok

      c = invalid
      if (a%den == 0_int64 .or. b%den == 0_int64) return
      ok = .true.
      g = gcd(a%den, b%den)
      call times(a%num, b%den/g, left, ok)
      call times(b%num, a%den/g, right, ok)
      call times(a%den/g, b%den, den, ok)
      if (.not. ok) return
      if (right > 0_int64) then
         if (left > huge(left) - right) return
      else
         if (left < -huge(left) - right) return
      end if
      g = gcd(left + right, den)
      c = rational((left + right)/g, den/g)
   end function add

   pure type(rational) function negate(a) result(c)
      type(rational), intent(in) :: a

      c = rational(-a%num, a%den)
   end function negate

   pure type(rational) function multiply(a, b) result(c)
      type(rational), intent(in) :: a, b
      integer(int64) :: g1, g2, num, den
      logical :: ok

      c = invalid
      if (a%den == 0_int64 .or. b%den == 0_int64) return
      ok = .true.
      g1 = gcd(a%num, b%den)
      g2 = gcd(b%num, a%den)
      call times(a%num/g1, b%num/g2, num, ok)
      call times(a%den/g2, b%den/g1, den, ok)
      if (ok) c = rational(num, den)
   end function multiply

   !> a/b; dividing by zero gives an invalid value.
   pure type(rational) function divide(a, b) result(c)
      type(rational), intent(in) :: a, b

      if (b%den == 0_int64 .or. b%num == 0_int64) then
         c = invalid
      else if (b%num > 0_int64) then
         c = multiply(a, rational(b%den, b%num))
      else
         c = multiply(a, rational(-b%den, -b%num))
      end if
   end function divide

   !> The nearest real of a valid fraction.
   pure real(wp) function to_real(a)
      type(rational), intent(in) :: a

      to_real = real(a%num, wp)/real(a%den, wp)
   end function to_real

   !> `3/2`, or the integer alone.
   function rational_text(a) result(text)
      type(rational), intent(in) :: a
      character(len=:), allocatable :: text
      character(len=48) :: buffer

      if (a%den == 1_int64) then
         write (buffer, '(I0)') a%num
      else
         write (buffer, '(I0, "/", I0)') a%num, a%den
      end if
      text = trim(buffer)
   end function rational_text

   !> A decimal offset as an exact fraction of 1000; `ok` is false if it is out of range or has
   !> more than three decimals (0.01 of slack for the rounding of the decimal input in real32).
   pure subroutine to_offset(value, s, ok)
      real(wp), intent(in) :: value
      type(rational), intent(out) :: s
      logical, intent(out) :: ok
      real(wp) :: scaled
      integer(int64) :: nearest, g

      s = zero
      ok = .false.
      if (.not. ieee_is_finite(value)) return
      if (abs(value) > real(max_offset, wp)) return
      scaled = value*real(offset_scale, wp)
      nearest = nint(scaled, int64)
      if (abs(scaled - real(nearest, wp)) > 0.01_wp) return
      g = gcd(nearest, int(offset_scale, int64))
      s = rational(nearest/g, int(offset_scale, int64)/g)
      ok = .true.
   end subroutine to_offset

   ! ---------------------------------------------------------------------------------------
   ! The method
   ! ---------------------------------------------------------------------------------------

   !> S**K by repeated multiplication (S**0 = 1).
   pure type(rational) function power(s, k) result(p)
      type(rational), intent(in) :: s
      integer, intent(in) :: k
      integer :: i

      p = one
      do i = 1, k
         p = p*s
      end do
   end function power

   !> K! (K <= 14 here, far inside 64 bits).
   pure type(rational) function factorial(k)
      integer, intent(in) :: k
      integer :: i

      factorial = one
      do i = 2, k
         factorial = factorial*rational(int(i, int64), 1_int64)
      end do
   end function factorial

   !> What the formula must give for F = X**K with X0 = 0, H = 1: the M-th derivative at 0, or
   !> for M = 0 the integral from A to B, (B**(K+1) - A**(K+1))/(K+1).
   pure type(rational) function exact_moment(m, a, b, k)
      integer, intent(in) :: m, k
      type(rational), intent(in) :: a, b

      if (m >= 1) then
         exact_moment = zero
         if (k == m) exact_moment = factorial(m)
      else
         exact_moment = (power(b, k + 1) + (-power(a, k + 1)))/ &
            rational(int(k + 1, int64), 1_int64)
      end if
   end function exact_moment

   !> The formula applied to F = X**K with X0 = 0, H = 1.
   pure type(rational) function formula_value(s, c, k) result(total)
      type(rational), intent(in) :: s(:), c(:)
      integer, intent(in) :: k
      integer :: i

      total = zero
      do i = 1, size(s)
         total = total + c(i)*power(s(i), k)
      end do
   end function formula_value

   !> The N equations for K = 0..N-1, solved by elimination and back substitution. With the
   !> equations in this order the J-th pivot is the product of S(J) - S(I), I < J: never zero
   !> for distinct offsets, so no rows are interchanged. `ok` is false if a fraction outgrew
   !> 64 bits anywhere.
   pure subroutine solve_conditions(m, a, b, s, c, ok)
      integer, intent(in) :: m
      type(rational), intent(in) :: a, b, s(:)
      type(rational), intent(out) :: c(size(s))
      logical, intent(out) :: ok
      type(rational) :: matrix(size(s), size(s)), right(size(s)), factor, total
      integer :: i, j, col, n

      n = size(s)
      do i = 1, n
         do j = 1, n
            matrix(i, j) = power(s(j), i - 1)
         end do
         right(i) = exact_moment(m, a, b, i - 1)
      end do

      do j = 1, n
         do i = j + 1, n
            factor = -(matrix(i, j)/matrix(j, j))
            do col = j, n
               matrix(i, col) = matrix(i, col) + factor*matrix(j, col)
            end do
            right(i) = right(i) + factor*right(j)
         end do
      end do

      c = zero
      do i = n, 1, -1
         total = right(i)
         do col = i + 1, n
            total = total + (-(matrix(i, col)*c(col)))
         end do
         c(i) = total/matrix(i, i)
      end do

      ok = all(matrix%den > 0_int64) .and. all(right%den > 0_int64) .and. all(c%den > 0_int64)
   end subroutine solve_conditions

   !> The first power P the formula misses, and E/P!, the constant of its error term.
   pure subroutine defect(m, a, b, s, c, p, error, ok)
      integer, intent(in) :: m
      type(rational), intent(in) :: a, b, s(:), c(:)
      integer, intent(out) :: p
      type(rational), intent(out) :: error
      logical, intent(out) :: ok
      type(rational) :: miss
      integer :: k

      ok = .false.
      p = 0
      error = invalid
      ! An N-point formula cannot be exact beyond degree 2N-1 (Gauss), so the loop finds P.
      do k = size(s), 2*size(s)
         miss = exact_moment(m, a, b, k) + (-formula_value(s, c, k))
         if (miss%den == 0_int64) return
         if (miss%num /= 0_int64) then
            p = k
            error = miss/factorial(k)
            ok = error%den > 0_int64
            return
         end if
      end do
   end subroutine defect

   !> Derive the formula for the points `offsets` and apply it (see the module header).
   !>
   !> `values`, when present, are tabulated F at the points and `f` is not called. `repeats`
   !> applies an integration formula to successive strips of length (B - A)*H.
   function undetermined_coefficients(f, offsets, m, a, b, x0, h, repeats, values) result(res)
      procedure(real_function) :: f
      real(wp), intent(in) :: offsets(:)
      integer, intent(in) :: m
      real(wp), intent(in) :: a, b, x0, h
      integer, intent(in) :: repeats
      real(wp), intent(in), optional :: values(:)
      type(undetermined_result) :: res

      type(rational) :: s(size(offsets)), c(size(offsets)), length
      type(undetermined_step) :: rows(size(offsets))
      real(wp) :: width, total, ordinate, at, fx, term, scale, s_real
      integer :: n, i, j, strip
      logical :: ok

      n = size(offsets)
      res%m = m
      res%n = n
      res%repeats = repeats
      allocate (res%steps(0))

      if (m < 0 .or. m > max_order) then
         res%status = status_bad_order
      else if (n < 1 .or. n > max_points) then
         res%status = status_bad_points
      else if (n <= m) then
         res%status = status_too_few_points
      else if (repeats < 1 .or. repeats > max_repeats .or. &
         (repeats > 1 .and. (m /= 0 .or. present(values)))) then
         res%status = status_bad_repeats
      else if (.not. ieee_is_finite(x0) .or. .not. ieee_is_finite(h) .or. .not. h > 0.0_wp) then
         res%status = status_bad_step
      end if
      if (res%status /= status_ok) return
      if (present(values)) then
         ok = size(values) == n
         if (ok) ok = all(ieee_is_finite(values))
         if (.not. ok) then
            res%status = status_bad_values
            return
         end if
      end if

      do i = 1, n
         call to_offset(offsets(i), s(i), ok)
         if (.not. ok) then
            res%status = status_bad_offset
            res%bad_i = i
            return
         end if
      end do
      do i = 1, n
         do j = i + 1, n
            if (s(i)%num == s(j)%num .and. s(i)%den == s(j)%den) then
               res%status = status_equal_offsets
               res%bad_i = i
               res%bad_j = j
               return
            end if
         end do
      end do
      call to_offset(a, res%a, ok)
      if (ok) call to_offset(b, res%b, ok)
      if (ok .and. m == 0) ok = to_real(res%a) < to_real(res%b)
      if (.not. ok) then
         res%status = status_bad_interval
         return
      end if

      ! The formula: exact, independent of X0 and H.
      call solve_conditions(m, res%a, res%b, s, c, ok)
      if (ok) call defect(m, res%a, res%b, s, c, res%error_derivative, res%error, ok)
      length = res%b + (-res%a)
      res%overall = res%error
      if (ok .and. m == 0) then
         res%overall = res%error/length
         ok = res%overall%den > 0_int64
      end if
      if (.not. ok) then
         res%status = status_too_fine
         return
      end if
      if (m == 0) then
         res%h_power = res%error_derivative + 1
      else
         res%h_power = res%error_derivative - m
      end if

      ! The estimate, in floating point.
      width = to_real(length)
      total = 0.0_wp
      do i = 1, n
         s_real = to_real(s(i))
         if (present(values)) then
            ordinate = values(i)
         else
            ordinate = 0.0_wp
            do strip = 0, repeats - 1
               at = x0 + (s_real + real(strip, wp)*width)*h
               fx = f(at)
               if (.not. ieee_is_finite(fx)) then
                  res%status = status_invalid_value
                  res%failed_at = at
                  call keep(i - 1)
                  return
               end if
               ordinate = ordinate + fx
            end do
         end if
         term = to_real(c(i))*ordinate
         total = total + term
         if (.not. (ieee_is_finite(term) .and. ieee_is_finite(total))) then
            res%status = status_overflow
            res%bad_i = i
            call keep(i - 1)
            return
         end if
         rows(i) = undetermined_step(i=i, s=s(i), c=c(i), x=x0 + s_real*h, f=ordinate, term=term)
      end do
      call keep(n)

      if (m == 0) then
         res%value = total*h
      else
         scale = 1.0_wp
         do i = 1, m
            scale = scale*h
         end do
         if (scale > 0.0_wp) then
            res%value = total/scale
         else
            res%status = status_overflow
         end if
      end if
      if (.not. ieee_is_finite(res%value)) res%status = status_overflow
      if (res%status /= status_ok) then
         res%value = 0.0_wp
         res%bad_i = n
         return
      end if
      res%converged = .true.

   contains

      !> Keep the first `done` rows in the result.
      subroutine keep(done)
         integer, intent(in) :: done

         res%steps = rows(1:done)
         res%iterations = done
      end subroutine keep

   end function undetermined_coefficients

end module undetermined_mod

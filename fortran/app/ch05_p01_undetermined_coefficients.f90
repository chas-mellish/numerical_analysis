!===============================================================================
! ch05_p01_undetermined_coefficients.f90
!
! Derivative and integration formulas by the method of undetermined
! coefficients. C. F. Gerald, "Applied Numerical Analysis", Chapter 5 (pp.
! 95-110). Source: legacy_code/fortran/chapter_5/integration_methods_chapter_05.pdf
! (scan of the whole chapter). THE BOOK PRINTS NO PROGRAM FOR THIS CHAPTER: this
! one is new code written from the text, in the style of the other drivers.
!
! This file is the thin I/O driver. The method lives in
! fortran/src/undetermined_mod.f90 (module undetermined_mod), the functions and
! presets in fortran/src/functions_mod.f90, the trace helpers in
! fortran/src/book_format_mod.f90 and the flags in fortran/src/cli_mod.f90.
!
! USAGE
! -----
!   ch05_p01_undetermined_coefficients [--trace] [--verbose] [--preset N]
!                                      [--help]  < data cards
!
!   stdin    four groups of cards, each starting on a new line, list-directed:
!              M N STRIPS TABLE   M = 0 integral, 1 to 4 order of derivative;
!                                 N = number of points, 1 to 7; STRIPS = times an
!                                 integration formula is repeated; TABLE = 1 to
!                                 use the F values on the cards, 0 for F(X)
!              A B                limits of the integral in units of H (M = 0)
!              X0 H               the point where S = 0, and the spacing
!              S F                N cards: offset (X = X0 + S*H) and tabulated F
!   --preset N   function (default 1):  1 SIN(X)   2 EXP(X)   3 LOG(X)
!   --trace      machine-readable records only (STEP / RESULT / ERROR, below)
!   --verbose    extras after the text (check of every power, full precision)
!   --help       usage text
!
!   Exit status 0 on success; an error prints a message on stderr and exits 1.
!   With --trace (protocol DD2, docs/architecture.md):
!     STEP,i=<I0>,s=<r>,num=<I0>,den=<I0>,c=<r>,x=<r>,f=<r>,term=<r>
!     RESULT,value=<r>,converged=T,iterations=<N>,error_num=<I0>,
!            error_den=<I0>,error_constant=<r>,error_derivative=<I0>,
!            h_power=<I0>,global_num=<I0>,global_den=<I0>,global_constant=<r>
!     ERROR,code=<DEGREE|INPUT>,message=<text>
!   reals as ES25.17E3 without leading blanks; on ERROR the exit status is 2.
!
! ERRATA
! ------
! Index of the catalog errata (catalog/ch05_p01_undetermined_coefficients.toml
! [[errata]], also on content/ch05_p01.md), one line per id, in catalog order:
!   1 no-book-listing (modernization): the chapter has no program; the number
!     "Program 1", the data card and the printed layout are this project's.
!   2 eq-3-2-subscript (original_bug): p. 100, C1(1) + C1(1) is C0(1) + C1(1).
!   3 page-101-differential (original_bug): p. 101, "x ds" is "x dx".
!   4 simpson-coefficients (original_bug): p. 101, 1/3 and 4/3 of (B-A) are 1/6
!     and 4/6, as Eq. (3.4) itself has them.
!   5 problem-21-equation (original_bug): p. 108, Eq. (1.7) is Eq. (3.6).
!   6 exact-fractions (modernization): offsets to three decimals; fractions in
!     64-bit integers, an INPUT error when they do not fit.
!   7 leading-error-term (modernization): the constant of the error term is that
!     of the first power the formula misses.
!   8 non-finite-values (modernization): a function value or estimate that is not
!     finite is an INPUT error.
!===============================================================================
program ch05_p01_undetermined_coefficients
   use, intrinsic :: iso_fortran_env, only: input_unit, output_unit, error_unit, int64
   use precision, only: wp, single_precision
   use functions_mod, only: real_function, get_formula_preset, preset_expr_len
   use undetermined_mod, only: undetermined_coefficients, undetermined_result, rational, &
      rational_text, to_real, exact_moment, formula_value, power, operator(+), operator(-), &
      max_points, max_order, max_repeats, status_ok, status_bad_order, status_bad_points, &
      status_too_few_points, status_bad_repeats, status_bad_step, status_bad_values, &
      status_bad_offset, status_equal_offsets, status_bad_interval, status_too_fine, &
      status_invalid_value, status_overflow
   use book_format_mod, only: book_int, trace_real, trace_int, trace_logical, no_commas
   use cli_mod, only: parse_arguments
   implicit none

   logical :: trace, verbose, help, found
   integer :: preset, m, n, repeats, table, i, ios
   character(len=:), allocatable :: arg_error
   character(len=preset_expr_len) :: expr
   procedure(real_function), pointer :: f
   real(wp) :: a, b, x0, h, s(max_points), y(max_points)
   type(undetermined_result) :: res

   call parse_arguments(trace, verbose, help, preset, arg_error)
   if (help) then
      call print_usage(output_unit)
      stop 0, quiet=.true.
   end if
   if (allocated(arg_error)) call fail("INPUT", arg_error)
   call get_formula_preset(preset, f, expr, found)
   if (.not. found) call fail("INPUT", "unknown preset " // trace_int(preset) // &
      " (valid presets are 1 2 3)")

   read (input_unit, *, iostat=ios) m, n, repeats, table
   if (ios /= 0) call fail("INPUT", "could not read card 1: M N STRIPS TABLE (four integers)")
   if (n < 1 .or. n > max_points) call fail("DEGREE", points_message(n))
   if (table < 0 .or. table > 1) call fail("INPUT", "TABLE must be 0 (F(X)) or 1 (tabulated F)")
   read (input_unit, *, iostat=ios) a, b
   if (ios /= 0) call fail("INPUT", "could not read the card A B (two numbers)")
   read (input_unit, *, iostat=ios) x0, h
   if (ios /= 0) call fail("INPUT", "could not read the card X0 H (two numbers)")
   read (input_unit, *, iostat=ios) (s(i), y(i), i = 1, n)
   if (ios /= 0) call fail("INPUT", "could not read " // trace_int(n) // " cards S F")

   if (table == 1) then
      res = undetermined_coefficients(f, s(1:n), m, a, b, x0, h, repeats, y(1:n))
   else
      res = undetermined_coefficients(f, s(1:n), m, a, b, x0, h, repeats)
   end if

   if (res%status /= status_ok) then
      if (trace) call write_steps(res)
      call fail(failure_code(res%status), failure_message(res))
   end if
   if (trace) then
      call write_steps(res)
      call write_result(res)
   else
      call write_text(res)
      if (verbose) call write_verbose(res)
   end if

contains

   !> Report an error and stop: an ERROR record (exit 2) in trace mode, else stderr (exit 1).
   subroutine fail(code, message)
      character(len=*), intent(in) :: code, message

      if (trace) then
         write (output_unit, '(a)') "ERROR,code=" // code // ",message=" // no_commas(message)
         stop 2, quiet=.true.
      else
         write (error_unit, '(a)') "ch05_p01_undetermined_coefficients: " // message
         stop 1, quiet=.true.
      end if
   end subroutine fail

   !> Trace error code of a failed run.
   pure function failure_code(status) result(code)
      integer, intent(in) :: status
      character(len=:), allocatable :: code

      if (status == status_bad_points .or. status == status_too_few_points) then
         code = "DEGREE"
      else
         code = "INPUT"
      end if
   end function failure_code

   !> DEGREE message for N outside 1..7 (identical to the Python engine's msg_points).
   function points_message(n) result(message)
      integer, intent(in) :: n
      character(len=:), allocatable :: message

      message = "N = " // trace_int(n) // " IS NOT BETWEEN 1 AND " // trace_int(max_points)
   end function points_message

   !> Message of a failed run (the DEGREE texts are identical to the Python engine's).
   function failure_message(res) result(message)
      type(undetermined_result), intent(in) :: res
      character(len=:), allocatable :: message

      select case (res%status)
      case (status_bad_order)
         message = "M must be 0 (integral) to " // trace_int(max_order)
      case (status_bad_points)
         message = points_message(res%n)
      case (status_too_few_points)
         message = "A DERIVATIVE OF ORDER " // trace_int(res%m) // " NEEDS AT LEAST " // &
            trace_int(res%m + 1) // " POINTS (GOT " // trace_int(res%n) // &
            "): ONLY POLYNOMIALS OF DEGREE " // trace_int(res%m) // &
            " AND UP HAVE A NONZERO ONE"
      case (status_bad_repeats)
         message = "STRIPS must be 1 to " // trace_int(max_repeats) // &
            " and more than 1 only for an integral of F(X) (M = 0 and TABLE = 0)"
      case (status_bad_step)
         message = "X0 must be finite and H positive and finite"
      case (status_bad_values)
         message = "the tabulated F values must be finite numbers"
      case (status_bad_offset)
         message = "S(" // trace_int(res%bad_i) // &
            ") must lie between -100 and 100 and have at most three decimals"
      case (status_equal_offsets)
         message = "S(" // trace_int(res%bad_i) // ") AND S(" // trace_int(res%bad_j) // &
            ") ARE EQUAL: THE POINTS MUST DIFFER"
      case (status_bad_interval)
         message = "A and B must lie between -100 and 100 with at most three decimals " // &
            "and A < B for an integral"
      case (status_too_fine)
         message = "THE EXACT FRACTIONS OUTGROW 64-BIT INTEGERS: " // &
            "USE FEWER POINTS OR ROUNDER OFFSETS"
      case (status_invalid_value)
         message = "F(X) is not a finite number at X = " // trace_real(res%failed_at)
      case (status_overflow)
         message = "THE ESTIMATE IS NOT A FINITE NUMBER AFTER TERM " // trace_int(res%bad_i)
      case default
         message = "unexpected status"
      end select
   end function failure_message

   !> `text` right-justified in a field of at least `width` columns.
   pure function right_justified(text, width) result(field)
      character(len=*), intent(in) :: text
      integer, intent(in) :: width
      character(len=:), allocatable :: field

      field = repeat(" ", max(0, width - len(text))) // text
   end function right_justified

   !> ES16.7 rounded to nearest.
   function es(x) result(field)
      real(wp), intent(in) :: x
      character(len=16) :: field

      write (field, '(RN, ES16.7)') x
   end function es

   !> The formula, the equations it came from, its error term and the estimate.
   subroutine write_text(res)
      type(undetermined_result), intent(in) :: res
      character(len=:), allocatable :: line, p
      integer :: i, k

      p = trace_int(res%error_derivative)
      write (output_unit, '(a)') " FORMULA BY THE METHOD OF UNDETERMINED COEFFICIENTS"
      if (res%m == 0) then
         write (output_unit, '(a)') " INTEGRAL FROM S = " // rational_text(res%a) // &
            " TO S = " // rational_text(res%b) // ", " // trace_int(res%n) // " POINTS"
      else
         write (output_unit, '(a)') " DERIVATIVE OF ORDER " // trace_int(res%m) // &
            " AT S = 0, " // trace_int(res%n) // " POINTS"
      end if
      write (output_unit, '(a)') ""
      write (output_unit, '(a)') " EQUATIONS (X0 = 0, H = 1)"
      do k = 0, res%n - 1
         line = " F = X**" // trace_int(k) // ":  " // &
            rational_text(exact_moment(res%m, res%a, res%b, k)) // " = "
         do i = 1, res%n
            if (i > 1) line = line // " + "
            line = line // "(" // rational_text(power(res%steps(i)%s, k)) // ")C" // trace_int(i)
         end do
         write (output_unit, '(a)') line
      end do
      write (output_unit, '(a)') ""
      write (output_unit, '(a)') &
         "   I         S             C               X            F(X)"
      do i = 1, res%n
         write (output_unit, '(a)') " " // book_int(res%steps(i)%i, 3) // &
            right_justified(rational_text(res%steps(i)%s), 10) // &
            right_justified(rational_text(res%steps(i)%c), 14) // &
            es(res%steps(i)%x) // es(res%steps(i)%f)
      end do
      write (output_unit, '(a)') ""
      if (res%m == 0) then
         write (output_unit, '(a)') " INTEGRAL = H * SUM OF C*F(X)"
         write (output_unit, '(a)') " LOCAL ERROR = (" // rational_text(res%error) // &
            ") H**" // trace_int(res%h_power) // " F(" // p // ")(XI)"
         write (output_unit, '(a)') " GLOBAL ERROR = (" // rational_text(res%overall) // &
            ") (LENGTH) H**" // p // " F(" // p // ")(XI)"
         if (res%repeats > 1) write (output_unit, '(a)') " REPEATED OVER " // &
            trace_int(res%repeats) // " STRIPS (F(X) IS THE SUM)"
      else
         write (output_unit, '(a)') " DERIVATIVE = (SUM OF C*F(X)) / H**" // trace_int(res%m)
         write (output_unit, '(a)') " ERROR = (" // rational_text(res%error) // ") H**" // &
            trace_int(res%h_power) // " F(" // p // ")(XI)"
      end if
      write (output_unit, '(a)') " ESTIMATE = " // trim(adjustl(es(res%value)))
   end subroutine write_text

   !> A 64-bit integer with I0.
   function long_text(i) result(text)
      integer(int64), intent(in) :: i
      character(len=:), allocatable :: text
      character(len=24) :: buffer

      write (buffer, '(I0)') i
      text = trim(buffer)
   end function long_text

   !> --trace: the STEP records.
   subroutine write_steps(res)
      type(undetermined_result), intent(in) :: res
      integer :: i

      do i = 1, size(res%steps)
         write (output_unit, '(a)') "STEP,i=" // trace_int(res%steps(i)%i) // &
            ",s=" // trace_real(to_real(res%steps(i)%s)) // &
            ",num=" // long_text(res%steps(i)%c%num) // &
            ",den=" // long_text(res%steps(i)%c%den) // &
            ",c=" // trace_real(to_real(res%steps(i)%c)) // &
            ",x=" // trace_real(res%steps(i)%x) // &
            ",f=" // trace_real(res%steps(i)%f) // &
            ",term=" // trace_real(res%steps(i)%term)
      end do
   end subroutine write_steps

   !> --trace: the RESULT record.
   subroutine write_result(res)
      type(undetermined_result), intent(in) :: res

      write (output_unit, '(a)') "RESULT,value=" // trace_real(res%value) // &
         ",converged=" // trace_logical(res%converged) // &
         ",iterations=" // trace_int(res%iterations) // &
         ",error_num=" // long_text(res%error%num) // &
         ",error_den=" // long_text(res%error%den) // &
         ",error_constant=" // trace_real(to_real(res%error)) // &
         ",error_derivative=" // trace_int(res%error_derivative) // &
         ",h_power=" // trace_int(res%h_power) // &
         ",global_num=" // long_text(res%overall%num) // &
         ",global_den=" // long_text(res%overall%den) // &
         ",global_constant=" // trace_real(to_real(res%overall))
   end subroutine write_result

   !> --verbose: the check of every power, then the terms at full precision.
   subroutine write_verbose(res)
      type(undetermined_result), intent(in) :: res
      type(rational) :: exact, formula
      integer :: i, k

      write (output_unit, '(a)') ""
      write (output_unit, '(a)') " VERBOSE OUTPUT (NOT PART OF THE BOOK TEXT)"
      write (output_unit, '(a)') " PRESET " // trace_int(preset) // ": F(X) = " // trim(expr)
      if (single_precision) then
         write (output_unit, '(a)') " WORKING PRECISION: REAL32 (-DSINGLE BUILD)"
      else
         write (output_unit, '(a)') " WORKING PRECISION: REAL64"
      end if
      if (table == 1) write (output_unit, '(a)') " TABULATED VALUES USED INSTEAD OF F(X)"
      write (output_unit, '(a)') " DATA CARD: X0 = " // trace_real(x0) // "  H = " // &
         trace_real(h)
      write (output_unit, '(a)') " CHECK WITH X0 = 0, H = 1:"
      do k = 0, res%error_derivative
         exact = exact_moment(res%m, res%a, res%b, k)
         formula = formula_value(res%steps%s, res%steps%c, k)
         write (output_unit, '(a)') "   F = X**" // trace_int(k) // ": EXACT = " // &
            rational_text(exact) // "  FORMULA = " // rational_text(formula) // &
            "  DIFFERENCE = " // rational_text(exact + (-formula))
      end do
      do i = 1, res%n
         write (output_unit, '(a)') "   TERM " // trace_int(i) // ": C = " // &
            trace_real(to_real(res%steps(i)%c)) // "  F = " // trace_real(res%steps(i)%f) // &
            "  C*F = " // trace_real(res%steps(i)%term)
      end do
      write (output_unit, '(a)') " VALUE = " // trace_real(res%value)
   end subroutine write_verbose

   !> --help text.
   subroutine print_usage(unit)
      integer, intent(in) :: unit

      write (unit, '(a)') "usage: ch05_p01_undetermined_coefficients [--trace] [--verbose] " // &
         "[--preset N] [--help] < data-cards"
      write (unit, '(a)') ""
      write (unit, '(a)') "Derivative and integration formulas by the method of " // &
         "undetermined coefficients, Gerald Ch. 5."
      write (unit, '(a)') "stdin, each group on a new line:"
      write (unit, '(a)') "  M N STRIPS TABLE   M = 0 integral or 1 to 4 order of the " // &
         "derivative; N points (1 to 7);"
      write (unit, '(a)') "                     STRIPS = repeats of an integration formula; " // &
         "TABLE = 1 to use the F below"
      write (unit, '(a)') "  A B                limits of the integral in units of H"
      write (unit, '(a)') "  X0 H               the point S = 0 and the spacing"
      write (unit, '(a)') "  S F                N cards: offset (X = X0 + S*H) and tabulated F"
      write (unit, '(a)') ""
      write (unit, '(a)') "  --preset N  function (default 1): 1 SIN(X)  2 EXP(X)  3 LOG(X)"
      write (unit, '(a)') "  --trace     machine-readable STEP/RESULT/ERROR records only " // &
         "(exit 2 on ERROR)"
      write (unit, '(a)') "  --verbose   extras after the text (check of every power; full " // &
         "precision)"
      write (unit, '(a)') "  --help      show this text"
   end subroutine print_usage

end program ch05_p01_undetermined_coefficients

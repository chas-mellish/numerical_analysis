!> test-drive suite for `undetermined_mod` (Chapter 5, method of undetermined coefficients).
!>
!> Covers the book's formulas with their exact coefficients and error terms, uneven spacing,
!> repeated strips, tabulated values, the presets, and every error status.
module test_undetermined_suite
   use, intrinsic :: iso_fortran_env, only: int64
   use precision, only: wp, single_precision
   use functions_mod, only: real_function, get_formula_preset, formula_preset_count, &
      preset_expr_len, f_exp, f_log, f_sin
   use undetermined_mod, only: undetermined_coefficients, undetermined_result, rational, &
      rational_text, to_real, operator(+), operator(*), operator(/), status_ok, &
      status_bad_order, status_bad_points, status_too_few_points, status_bad_repeats, &
      status_bad_step, status_bad_values, status_bad_offset, status_equal_offsets, &
      status_bad_interval, status_too_fine, status_invalid_value, status_overflow
   use testdrive, only: new_unittest, unittest_type, error_type, check
   implicit none
   private

   public :: collect_undetermined

contains

   !> Collect all exported unit tests.
   subroutine collect_undetermined(testsuite)
      type(unittest_type), allocatable, intent(out) :: testsuite(:)

      testsuite = [ &
         new_unittest("derivative_formulas", test_derivative_formulas), &
         new_unittest("integration_formulas", test_integration_formulas), &
         new_unittest("uneven_spacing", test_uneven_spacing), &
         new_unittest("estimates", test_estimates), &
         new_unittest("input_errors", test_input_errors), &
         new_unittest("run_time_errors", test_run_time_errors), &
         new_unittest("rational_overflow", test_rational_overflow), &
         new_unittest("formula_presets", test_presets) &
      ]
   end subroutine collect_undetermined

   !> The formula for whole-number offsets with X0 = 0, H = 1.
   function derive(s, m, a, b) result(res)
      integer, intent(in) :: s(:), m, a, b
      type(undetermined_result) :: res

      res = undetermined_coefficients(f_exp, real(s, wp), m, real(a, wp), real(b, wp), &
         0.0_wp, 1.0_wp, 1)
   end function derive

   !> Compare coefficients, error constant, power of H and derivative with their printed form.
   subroutine check_formula(error, res, coefficients, constant, h_power, derivative)
      type(error_type), allocatable, intent(out) :: error
      type(undetermined_result), intent(in) :: res
      character(len=*), intent(in) :: coefficients, constant
      integer, intent(in) :: h_power, derivative
      character(len=:), allocatable :: text
      integer :: i

      call check(error, res%status, status_ok)
      if (allocated(error)) return
      text = ""
      do i = 1, res%n
         text = text // rational_text(res%steps(i)%c) // " "
      end do
      call check(error, trim(text), coefficients)
      if (allocated(error)) return
      call check(error, rational_text(res%error), constant)
      if (allocated(error)) return
      call check(error, res%h_power, h_power)
      if (allocated(error)) return
      call check(error, res%error_derivative, derivative)
   end subroutine check_formula

   !> Eqs. (1.4), (1.6), (1.9) to (1.12) with the error terms of Section 2.
   subroutine test_derivative_formulas(error)
      type(error_type), allocatable, intent(out) :: error

      call check_formula(error, derive([0, 1], 1, 0, 1), "-1 1", "-1/2", 1, 2)
      if (allocated(error)) return
      call check_formula(error, derive([0, 1, 2], 1, 0, 1), "-3/2 2 -1/2", "1/3", 2, 3)
      if (allocated(error)) return
      call check_formula(error, derive([-1, 0, 1], 1, 0, 1), "-1/2 0 1/2", "-1/6", 2, 3)
      if (allocated(error)) return
      call check_formula(error, derive([-1, 0, 1], 2, 0, 1), "1 -2 1", "-1/12", 2, 4)
      if (allocated(error)) return
      call check_formula(error, derive([-2, -1, 0, 1, 2], 3, 0, 1), "-1/2 1 0 -1 1/2", &
         "-1/4", 2, 5)
      if (allocated(error)) return
      call check_formula(error, derive([-2, -1, 0, 1, 2], 4, 0, 1), "1 -4 6 -4 1", "-1/6", 2, 6)
   end subroutine test_derivative_formulas

   !> Eqs. (3.3), (3.5) and (4.2) to (4.4) with the local errors of p. 106.
   subroutine test_integration_formulas(error)
      type(error_type), allocatable, intent(out) :: error
      type(undetermined_result) :: res

      call check_formula(error, derive([0, 1], 0, 0, 1), "1/2 1/2", "-1/12", 3, 2)
      if (allocated(error)) return
      res = derive([0, 1, 2], 0, 0, 2)
      call check_formula(error, res, "1/3 4/3 1/3", "-1/90", 5, 4)
      if (allocated(error)) return
      call check(error, rational_text(res%overall), "-1/180")
      if (allocated(error)) return
      call check_formula(error, derive([-3, -2, -1, 0], 0, 0, 1), "-3/8 37/24 -59/24 55/24", &
         "251/720", 5, 4)
      if (allocated(error)) return
      call check_formula(error, derive([-2, -1, 0, 1], 0, 0, 1), "1/24 -5/24 19/24 3/8", &
         "-19/720", 5, 4)
      if (allocated(error)) return
      call check_formula(error, derive([-2, -1, 0], 0, -3, 1), "8/3 -4/3 8/3", "14/45", 5, 4)
   end subroutine test_integration_formulas

   !> Problems 5 and 11: alpha = 0.4, tabulated values.
   subroutine test_uneven_spacing(error)
      type(error_type), allocatable, intent(out) :: error
      type(undetermined_result) :: res

      res = undetermined_coefficients(f_exp, [-1.0_wp, 0.0_wp, 0.4_wp], 2, 0.0_wp, 1.0_wp, &
         0.92_wp, 0.05_wp, 1, [18.402_wp, 19.307_wp, 19.006_wp])
      call check_formula(error, res, "10/7 -5 25/7", "1/5", 1, 3)
      if (allocated(error)) return
      call check(error, res%value, -947.142857_wp, thr=merge(0.05_wp, 1.0e-5_wp, single_precision))
   end subroutine test_uneven_spacing

   !> Problem 8(c) for SIN(X), Problem 23 (Simpson, two strips) for EXP(X).
   subroutine test_estimates(error)
      type(error_type), allocatable, intent(out) :: error
      type(undetermined_result) :: res

      res = undetermined_coefficients(f_sin, [-1.0_wp, 0.0_wp, 1.0_wp], 1, 0.0_wp, 1.0_wp, &
         1.0_wp, 0.1_wp, 1)
      call check(error, res%converged)
      if (allocated(error)) return
      call check(error, res%value, 0.53940225216976_wp, &
         thr=merge(1.0e-5_wp, 1.0e-13_wp, single_precision))
      if (allocated(error)) return
      res = undetermined_coefficients(f_exp, [0.0_wp, 1.0_wp, 2.0_wp], 0, 0.0_wp, 2.0_wp, &
         0.0_wp, 0.25_wp, 2)
      call check(error, res%value, 1.718318841921747_wp, &
         thr=merge(1.0e-5_wp, 1.0e-13_wp, single_precision))
   end subroutine test_estimates

   !> Every status reported before the function is evaluated.
   subroutine test_input_errors(error)
      type(error_type), allocatable, intent(out) :: error
      real(wp), parameter :: two(2) = [0.0_wp, 1.0_wp]
      real(wp), parameter :: eight(8) = [0.0_wp, 1.0_wp, 2.0_wp, 3.0_wp, 4.0_wp, 5.0_wp, &
         6.0_wp, 7.0_wp]

      call expect(two, 5, 1.0_wp, 1.0_wp, 1, status_bad_order)
      if (allocated(error)) return
      call expect(eight, 0, 1.0_wp, 1.0_wp, 1, status_bad_points)
      if (allocated(error)) return
      call expect(two, 2, 1.0_wp, 1.0_wp, 1, status_too_few_points)
      if (allocated(error)) return
      call expect(two, 1, 1.0_wp, 1.0_wp, 2, status_bad_repeats)
      if (allocated(error)) return
      call expect(two, 1, 1.0_wp, 0.0_wp, 1, status_bad_step)
      if (allocated(error)) return
      call expect([0.0_wp, 0.3333_wp], 1, 1.0_wp, 1.0_wp, 1, status_bad_offset)
      if (allocated(error)) return
      call expect([0.0_wp, 101.0_wp], 1, 1.0_wp, 1.0_wp, 1, status_bad_offset)
      if (allocated(error)) return
      call expect([1.0_wp, 1.0_wp], 1, 1.0_wp, 1.0_wp, 1, status_equal_offsets)
      if (allocated(error)) return
      call expect(two, 0, 0.0_wp, 1.0_wp, 1, status_bad_interval)
      if (allocated(error)) return
      call expect([-9.871_wp, -3.137_wp, 0.001_wp, 4.567_wp, 8.999_wp], 1, 1.0_wp, 1.0_wp, 1, &
         status_too_fine)

   contains

      subroutine expect(s, m, b, h, repeats, status)
         real(wp), intent(in) :: s(:), b, h
         integer, intent(in) :: m, repeats, status
         type(undetermined_result) :: res

         res = undetermined_coefficients(f_exp, s, m, 0.0_wp, b, 1.0_wp, h, repeats)
         call check(error, res%status, status)
      end subroutine expect

   end subroutine test_input_errors

   !> LOG at X = 0 after one good row; a sum that overflows; the wrong number of values.
   subroutine test_run_time_errors(error)
      type(error_type), allocatable, intent(out) :: error
      type(undetermined_result) :: res

      res = undetermined_coefficients(f_log, [1.0_wp, -1.0_wp], 1, 0.0_wp, 1.0_wp, 1.0_wp, &
         1.0_wp, 1)
      call check(error, res%status, status_invalid_value)
      if (allocated(error)) return
      call check(error, size(res%steps), 1)
      if (allocated(error)) return
      res = undetermined_coefficients(f_log, [0.0_wp, 1.0_wp], 0, 0.0_wp, 2.0_wp, 1.0_wp, &
         1.0_wp, 1, [1.0_wp, 0.9_wp*huge(1.0_wp)])
      call check(error, res%status, status_overflow)
      if (allocated(error)) return
      res = undetermined_coefficients(f_log, [0.0_wp, 1.0_wp], 1, 0.0_wp, 1.0_wp, 1.0_wp, &
         1.0_wp, 1, [1.0_wp])
      call check(error, res%status, status_bad_values)
   end subroutine test_run_time_errors

   !> A fraction that outgrows 64 bits is marked, and stays marked.
   subroutine test_rational_overflow(error)
      type(error_type), allocatable, intent(out) :: error
      type(rational) :: big, c

      big = rational(huge(1_int64), 1_int64)
      c = big + rational(1_int64, 1_int64)
      call check(error, c%den == 0_int64, "the sum must be marked")
      if (allocated(error)) return
      c = big*rational(2_int64, 1_int64)
      call check(error, c%den == 0_int64, "the product must be marked")
      if (allocated(error)) return
      c = c*rational(0_int64, 1_int64)
      call check(error, c%den == 0_int64, "the mark must propagate")
      if (allocated(error)) return
      c = rational(1_int64, 2_int64)/rational(-3_int64, 4_int64)
      call check(error, rational_text(c), "-2/3")
      if (allocated(error)) return
      call check(error, to_real(c), -2.0_wp/3.0_wp, thr=1.0e-6_wp)
   end subroutine test_rational_overflow

   !> The three presets, and an unknown one.
   subroutine test_presets(error)
      type(error_type), allocatable, intent(out) :: error
      procedure(real_function), pointer :: f
      character(len=preset_expr_len) :: expr
      character(len=6), parameter :: names(3) = ["SIN(X)", "EXP(X)", "LOG(X)"]
      real(wp) :: expected(3)
      logical :: found
      integer :: id

      expected = [sin(2.0_wp), exp(2.0_wp), log(2.0_wp)]
      do id = 1, formula_preset_count
         call get_formula_preset(id, f, expr, found)
         call check(error, found)
         if (allocated(error)) return
         call check(error, trim(expr), names(id))
         if (allocated(error)) return
         call check(error, f(2.0_wp), expected(id), thr=1.0e-6_wp)
         if (allocated(error)) return
      end do
      call get_formula_preset(4, f, expr, found)
      call check(error, .not. found)
   end subroutine test_presets

end module test_undetermined_suite

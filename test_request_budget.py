"""Deterministic regression tests for request deadlines and cancellation."""
import unittest
from request_budget import RequestBudget, RequestCancelled, RequestDeadlineExceeded


class RequestBudgetTests(unittest.TestCase):
    def setUp(self):
        self.reset()

    def reset(self, seconds=10):
        self.now = 0.0
        self.cancelled = False
        self.calls = []
        self.budget = RequestBudget(seconds, self.interrupted, clock=self.clock)

    def clock(self):
        return self.now

    def interrupted(self):
        return self.cancelled

    def waiter(self, ms):
        self.calls.append(ms)
        self.now += ms / 1000

    def cancel_waiter(self, ms):
        self.waiter(ms)
        self.cancelled = True

    def slow_waiter(self, ms):
        self.waiter(ms)
        self.now += 1

    def test_initial_checkpoint(self):
        self.assertIsNone(self.budget.checkpoint())

    def test_initial_remaining(self):
        self.assertEqual(self.budget.remaining_seconds(), 10)

    def test_operation_cap(self):
        self.assertEqual(self.budget.timeout_ms(3000), 3000)

    def test_overall_cap(self):
        self.assertEqual(self.budget.timeout_ms(30000), 10000)

    def test_elapsed_time(self):
        self.now = 4
        self.assertEqual(self.budget.remaining_seconds(), 6)

    def test_deadline_not_reset(self):
        self.now = 4
        self.assertEqual(self.budget.timeout_ms(30000), 6000)

    def test_checkpoint_cancelled(self):
        self.cancelled = True
        with self.assertRaises(RequestCancelled):
            self.budget.checkpoint()

    def test_timeout_cancelled(self):
        self.cancelled = True
        with self.assertRaises(RequestCancelled):
            self.budget.timeout_ms(1000)

    def test_cancellation_priority(self):
        self.now = 10
        self.cancelled = True
        with self.assertRaises(RequestCancelled):
            self.budget.checkpoint()

    def test_exact_deadline(self):
        self.now = 10
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.checkpoint()

    def test_expired_remaining(self):
        self.now = 11
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.remaining_seconds()

    def test_submillisecond_timeout(self):
        self.now = 9.9995
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.timeout_ms(1000)

    def test_invalid_total_budget(self):
        for value in (0, -1, float(chr(105)+chr(110)+chr(102)), float(chr(110)+chr(97)+chr(110)), True, str(10)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    RequestBudget(value, self.interrupted, clock=self.clock)

    def test_invalid_operation_cap(self):
        for value in (0, -1, True, 1.5, float(chr(105)+chr(110)+chr(102))):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.budget.timeout_ms(value)

    def test_independent_budgets(self):
        other = RequestBudget(20, self.interrupted, clock=self.clock)
        self.now = 5
        self.assertEqual(self.budget.remaining_seconds(), 5)
        self.assertEqual(other.remaining_seconds(), 15)

    def test_distinct_exceptions(self):
        self.assertIsNot(RequestCancelled, RequestDeadlineExceeded)
        self.assertTrue(issubclass(RequestDeadlineExceeded, TimeoutError))

    def test_zero_wait(self):
        self.budget.wait_ms(0, self.waiter)
        self.assertEqual(self.calls, [])

    def test_default_quantum(self):
        self.budget.wait_ms(250, self.waiter)
        self.assertEqual(self.calls, [100, 100, 50])

    def test_custom_quantum(self):
        self.budget.wait_ms(250, self.waiter, quantum_ms=80)
        self.assertEqual(self.calls, [80, 80, 80, 10])

    def test_short_wait(self):
        self.budget.wait_ms(35, self.waiter)
        self.assertEqual(self.calls, [35])

    def test_cancel_before_wait(self):
        self.cancelled = True
        with self.assertRaises(RequestCancelled):
            self.budget.wait_ms(500, self.waiter)
        self.assertEqual(self.calls, [])

    def test_cancel_during_wait(self):
        with self.assertRaises(RequestCancelled):
            self.budget.wait_ms(500, self.cancel_waiter)
        self.assertEqual(self.calls, [100])

    def test_zero_wait_cancelled(self):
        self.cancelled = True
        with self.assertRaises(RequestCancelled):
            self.budget.wait_ms(0, self.waiter)

    def test_wait_deadline_cap(self):
        self.reset(0.25)
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.wait_ms(500, self.waiter)
        self.assertLessEqual(sum(self.calls), 250)

    def test_first_quantum_capped(self):
        self.reset(0.05)
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.wait_ms(500, self.waiter)
        self.assertEqual(self.calls, [50])

    def test_submillisecond_wait(self):
        self.reset(0.0005)
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.wait_ms(100, self.waiter)
        self.assertEqual(self.calls, [])

    def test_slow_waiter(self):
        self.reset(0.5)
        with self.assertRaises(RequestDeadlineExceeded):
            self.budget.wait_ms(200, self.slow_waiter)
        self.assertEqual(self.calls, [100])

    def test_invalid_wait_duration(self):
        for value in (-1, True, 1.5, str(100)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.budget.wait_ms(value, self.waiter)

    def test_invalid_wait_quantum(self):
        for value in (0, -1, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.budget.wait_ms(100, self.waiter, quantum_ms=value)

    def test_repeated_waits(self):
        self.reset(1)
        self.budget.wait_ms(250, self.waiter)
        self.budget.wait_ms(250, self.waiter)
        self.assertAlmostEqual(self.budget.remaining_seconds(), 0.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)

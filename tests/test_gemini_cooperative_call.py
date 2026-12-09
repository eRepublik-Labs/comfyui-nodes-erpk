# ABOUTME: Tests for the ThreadPoolExecutor + /interrupt polling helper used by Gemini nodes.
# ABOUTME: Covers normal return, timeout, interrupt-during-call, and exception propagation.

import os
import sys
import time
from unittest.mock import patch

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _REPO)

from erpk.gemini.gemini_api.cooperative_call import (
    GeminiCallInterrupted,
    call_with_interrupt,
    call_with_retry,
)


def test_returns_result_on_success():
    result = call_with_interrupt(lambda x, y: x + y, 2, 3, timeout_s=5)
    assert result == 5


def test_propagates_exception_from_fn():
    def fn_that_raises():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        call_with_interrupt(fn_that_raises, timeout_s=5)


def test_raises_timeout_when_fn_runs_too_long():
    start = time.monotonic()
    with pytest.raises(TimeoutError):
        call_with_interrupt(time.sleep, 10, timeout_s=0.3, poll_interval_s=0.05)
    elapsed = time.monotonic() - start
    assert elapsed < 1.5, f"Timeout took {elapsed:.2f}s — should be ~0.3s"


def test_timeout_raised_by_fn_propagates_at_once():
    # concurrent.futures.TimeoutError is the builtin TimeoutError, so the
    # poll loop must tell fn's own TimeoutError apart from a poll tick.
    def times_out():
        raise TimeoutError("read timed out")

    start = time.monotonic()
    with pytest.raises(TimeoutError, match="^read timed out$"):
        call_with_interrupt(times_out, timeout_s=5, poll_interval_s=0.05)
    assert time.monotonic() - start < 1.0


def test_a_call_that_finishes_just_after_a_poll_tick_returns_its_result(monkeypatch):
    # The poll tick times out, then the call completes before done() is read.
    from concurrent.futures import TimeoutError as FutureTimeoutError

    from erpk.gemini.gemini_api import cooperative_call

    class _LateFuture:
        def __init__(self):
            self.polls = 0

        def result(self, timeout=None):
            self.polls += 1
            if self.polls == 1:
                raise FutureTimeoutError()
            return "ok"

        def done(self):
            return True

        def cancel(self):
            return False

    class _Executor:
        def submit(self, fn, *args, **kwargs):
            return _LateFuture()

    monkeypatch.setattr(cooperative_call, "_executor", _Executor())
    assert call_with_interrupt(lambda: None, timeout_s=5, poll_interval_s=0.05) == "ok"


def test_raises_interrupted_when_flag_flips_mid_call():
    flips = {"n": 0}

    def fake_interrupted():
        flips["n"] += 1
        return flips["n"] >= 3

    with patch(
        "erpk.gemini.gemini_api.cooperative_call._resolve_interrupt_checker",
        return_value=fake_interrupted,
    ):
        with pytest.raises(GeminiCallInterrupted):
            call_with_interrupt(time.sleep, 10, timeout_s=5, poll_interval_s=0.05)


# ---------- call_with_retry ----------


class _FakeServerError(Exception):
    """Stand-in for a google-genai ServerError; class name matches the retry filter."""


def test_retry_eventually_succeeds_on_transient_error():
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise _FakeServerError("transient")
        return "ok"

    result = call_with_retry(flaky, max_retries=2, initial_delay_s=0.01, backoff_factor=1.0)
    assert result == "ok"
    assert attempts["n"] == 3


def test_retry_gives_up_after_max_retries():
    attempts = {"n": 0}

    def always_fails():
        attempts["n"] += 1
        raise _FakeServerError("never recovers")

    with pytest.raises(_FakeServerError):
        call_with_retry(always_fails, max_retries=2, initial_delay_s=0.01, backoff_factor=1.0)
    assert attempts["n"] == 3, "should have tried 1 + max_retries times"


def test_no_retry_on_permanent_error():
    attempts = {"n": 0}

    def value_error_always():
        attempts["n"] += 1
        raise ValueError("bad input")

    with pytest.raises(ValueError):
        call_with_retry(value_error_always, max_retries=5, initial_delay_s=0.01)
    assert attempts["n"] == 1, "ValueError is not transient; must not retry"


def test_no_retry_on_user_interrupt():
    """GeminiCallInterrupted must propagate without retry."""
    flips = {"n": 0}

    def fake_interrupted():
        flips["n"] += 1
        return True

    attempts = {"n": 0}

    def slow_fn():
        attempts["n"] += 1
        time.sleep(10)

    with patch(
        "erpk.gemini.gemini_api.cooperative_call._resolve_interrupt_checker",
        return_value=fake_interrupted,
    ):
        with pytest.raises(GeminiCallInterrupted):
            call_with_retry(slow_fn, max_retries=3, initial_delay_s=0.01,
                            timeout_s=5, poll_interval_s=0.02)
    assert attempts["n"] == 1, "interrupt must not trigger retry"


def test_retry_treats_status_code_500_as_transient():
    class _StatusError(Exception):
        def __init__(self):
            super().__init__("server down")
            self.code = 503

    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise _StatusError()
        return "recovered"

    result = call_with_retry(flaky, max_retries=2, initial_delay_s=0.01)
    assert result == "recovered"
    assert attempts["n"] == 2


# ---------- retry_timeouts ----------
# A timed-out image call may already have been generated and billed, so the
# image nodes turn timeout retries off; text calls keep the default.


def test_timeout_is_not_retried_when_retry_timeouts_is_off():
    attempts = {"n": 0}

    def times_out():
        attempts["n"] += 1
        raise TimeoutError("Gemini call exceeded 900.0s without completing")

    with pytest.raises(TimeoutError, match=r"^Gemini call exceeded 900\.0s without completing$"):
        call_with_retry(times_out, max_retries=2, initial_delay_s=0.01, timeout_s=5,
                        retry_timeouts=False)
    assert attempts["n"] == 1


def test_other_transient_errors_still_retry_when_retry_timeouts_is_off():
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise _FakeServerError("transient")
        return "ok"

    result = call_with_retry(flaky, max_retries=2, initial_delay_s=0.01, backoff_factor=1.0,
                             retry_timeouts=False)
    assert result == "ok"
    assert attempts["n"] == 3


def test_timeout_is_retried_by_default():
    attempts = {"n": 0}

    def times_out():
        attempts["n"] += 1
        raise TimeoutError("slow")

    with pytest.raises(TimeoutError):
        call_with_retry(times_out, max_retries=2, initial_delay_s=0.01, backoff_factor=1.0,
                        timeout_s=5)
    assert attempts["n"] == 3

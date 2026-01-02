"""Tests for the data models."""

import pytest

from luper.models import CommandResult, IterationResult


class TestCommandResult:
    """Tests for CommandResult dataclass."""

    def test_success_with_zero_return_code(self):
        result = CommandResult(
            command="echo hello",
            return_code=0,
            stdout="hello\n",
            stderr="",
            duration=0.1,
        )
        assert result.success is True

    def test_failure_with_nonzero_return_code(self):
        result = CommandResult(
            command="exit 1",
            return_code=1,
            stdout="",
            stderr="error",
            duration=0.1,
        )
        assert result.success is False

    def test_negative_duration_raises(self):
        with pytest.raises(ValueError, match="Duration cannot be negative"):
            CommandResult(
                command="echo",
                return_code=0,
                stdout="",
                stderr="",
                duration=-1.0,
            )


class TestIterationResult:
    """Tests for IterationResult dataclass."""

    def test_all_success_with_successful_commands(self):
        result = IterationResult(iteration=0)
        result.results = [
            CommandResult("echo a", 0, "a", "", 0.1),
            CommandResult("echo b", 0, "b", "", 0.1),
        ]
        assert result.all_success is True
        assert result.any_error is False

    def test_all_success_with_failed_command(self):
        result = IterationResult(iteration=0)
        result.results = [
            CommandResult("echo a", 0, "a", "", 0.1),
            CommandResult("exit 1", 1, "", "error", 0.1),
        ]
        assert result.all_success is False
        assert result.any_error is True

    def test_empty_results(self):
        result = IterationResult(iteration=0)
        assert result.all_success is False
        assert result.any_error is False

    def test_negative_iteration_raises(self):
        with pytest.raises(ValueError, match="Iteration cannot be negative"):
            IterationResult(iteration=-1)

    def test_negative_total_duration_raises(self):
        with pytest.raises(ValueError, match="Total duration cannot be negative"):
            IterationResult(iteration=0, total_duration=-1.0)

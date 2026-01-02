"""Tests for the Runner class."""

import pytest

from luper.runner import CommandResult, IterationResult, Runner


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


class TestRunnerValidation:
    """Tests for Runner input validation."""

    def test_empty_commands_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            Runner(commands=[])

    def test_non_string_commands_raises(self):
        with pytest.raises(ValueError, match="must be strings"):
            Runner(commands=["echo", 123])

    def test_whitespace_commands_raises(self):
        with pytest.raises(ValueError, match="cannot be empty or whitespace"):
            Runner(commands=["echo hello", "  "])

    def test_negative_iterations_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            Runner(commands=["echo"], iterations=0)

    def test_negative_delay_raises(self):
        with pytest.raises(ValueError, match="cannot be negative"):
            Runner(commands=["echo"], delay=-1)

    def test_negative_timeout_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            Runner(commands=["echo"], timeout=-1)

    def test_zero_timeout_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            Runner(commands=["echo"], timeout=0)

    def test_conflicting_stop_conditions_raises(self):
        with pytest.raises(ValueError, match="Cannot use both"):
            Runner(commands=["echo"], stop_on_error=True, stop_on_success=True)


class TestRunnerExecution:
    """Tests for Runner command execution."""

    def test_single_successful_command(self):
        runner = Runner(commands=["echo hello"], iterations=1, verbose=False)
        results = runner.run()

        assert len(results) == 1
        assert results[0].all_success
        assert "hello" in results[0].results[0].stdout

    def test_single_failing_command(self):
        runner = Runner(commands=["exit 1"], iterations=1, verbose=False)
        results = runner.run()

        assert len(results) == 1
        assert results[0].any_error
        assert results[0].results[0].return_code == 1

    def test_multiple_commands(self):
        runner = Runner(
            commands=["echo a", "echo b"],
            iterations=1,
            verbose=False,
        )
        results = runner.run()

        assert len(results) == 1
        assert len(results[0].results) == 2
        assert "a" in results[0].results[0].stdout
        assert "b" in results[0].results[1].stdout

    def test_multiple_iterations(self):
        runner = Runner(commands=["echo test"], iterations=3, verbose=False)
        results = runner.run()

        assert len(results) == 3
        for i, result in enumerate(results):
            assert result.iteration == i

    def test_command_not_found(self):
        runner = Runner(
            commands=["nonexistent_command_xyz"],
            iterations=1,
            verbose=False,
            shell=False,
        )
        results = runner.run()

        assert len(results) == 1
        assert results[0].any_error
        assert results[0].results[0].return_code == 127


class TestStopConditions:
    """Tests for stop conditions."""

    def test_stop_on_error(self):
        runner = Runner(
            commands=["exit 1"],
            iterations=5,
            stop_on_error=True,
            verbose=False,
        )
        results = runner.run()

        assert len(results) == 1

    def test_stop_on_success(self):
        runner = Runner(
            commands=["echo ok"],
            iterations=5,
            stop_on_success=True,
            verbose=False,
        )
        results = runner.run()

        assert len(results) == 1

    def test_custom_stop_condition(self):
        counter = {"count": 0}

        def stop_after_two(result):
            counter["count"] += 1
            return counter["count"] >= 2

        runner = Runner(
            commands=["echo test"],
            stop_condition=stop_after_two,
            verbose=False,
        )
        results = runner.run()

        assert len(results) == 2

    def test_manual_stop(self):
        import threading

        runner = Runner(
            commands=["sleep 0.2"],
            verbose=False,
        )

        def delayed_stop():
            runner.stop()

        # Start stop while command is running
        threading.Timer(0.05, delayed_stop).start()

        results = runner.run()

        # Should stop after first iteration completes
        assert len(results) == 1


class TestTimeout:
    """Tests for command timeout."""

    def test_command_timeout(self):
        runner = Runner(
            commands=["sleep 10"],
            iterations=1,
            timeout=0.1,
            verbose=False,
        )
        results = runner.run()

        assert len(results) == 1
        assert results[0].any_error
        assert results[0].results[0].return_code == 124

    def test_command_within_timeout(self):
        runner = Runner(
            commands=["echo fast"],
            iterations=1,
            timeout=5.0,
            verbose=False,
        )
        results = runner.run()

        assert len(results) == 1
        assert results[0].all_success

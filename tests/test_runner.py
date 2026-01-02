"""Tests for the Runner class."""

import threading

import pytest

from luper.runner import Runner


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


class TestStopConditions:
    """Tests for stop conditions."""

    def test_stop_on_error(self):
        runner = Runner(
            commands=["exit 1"], iterations=5, stop_on_error=True, verbose=False)
        assert len(runner.run()) == 1

    def test_stop_on_success(self):
        runner = Runner(
            commands=["echo ok"], iterations=5, stop_on_success=True, verbose=False)
        assert len(runner.run()) == 1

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
        runner = Runner(
            commands=["sleep 0.2"],
            verbose=False,
        )

        def delayed_stop():
            runner.stop()

        threading.Timer(0.05, delayed_stop).start()
        results = runner.run()
        assert len(results) == 1


class TestShellMode:
    """Tests for shell execution mode."""

    def test_shell_mode_default(self):
        runner = Runner(commands=["echo hello"], iterations=1, verbose=False)
        assert runner.shell is True

    def test_no_shell_mode(self):
        runner = Runner(
            commands=["echo hello"], iterations=1, shell=False, verbose=False)
        results = runner.run()
        assert len(results) == 1
        assert results[0].all_success

    def test_shell_features_work_in_shell_mode(self):
        runner = Runner(
            commands=["echo hello && echo world"],
            iterations=1,
            shell=True,
            verbose=False,
        )
        results = runner.run()
        assert results[0].all_success
        assert "hello" in results[0].results[0].stdout
        assert "world" in results[0].results[0].stdout


class TestInterruptibleDelay:
    """Tests for interruptible delay functionality."""

    def test_stop_interrupts_delay(self):
        import time

        runner = Runner(
            commands=["echo test"],
            delay=10.0,
            verbose=False,
        )

        def stop_after_short_delay():
            time.sleep(0.05)
            runner.stop()

        threading.Timer(0.05, stop_after_short_delay).start()
        start = time.time()
        results = runner.run()
        elapsed = time.time() - start

        assert len(results) == 1
        assert elapsed < 1.0


class TestVerboseOutput:
    """Tests for verbose output mode."""

    def test_verbose_output_prints_iteration(self, capsys):
        runner = Runner(commands=["echo test"], iterations=1, verbose=True)
        runner.run()
        captured = capsys.readouterr()
        assert "Iteration 1/1" in captured.out

    def test_verbose_output_prints_success(self, capsys):
        runner = Runner(commands=["echo ok"], iterations=1, verbose=True)
        runner.run()
        captured = capsys.readouterr()
        assert "✓" in captured.out
        assert "ok" in captured.out

    def test_verbose_output_prints_failure(self, capsys):
        runner = Runner(commands=["exit 1"], iterations=1, verbose=True)
        runner.run()
        captured = capsys.readouterr()
        assert "✗" in captured.out

    def test_verbose_output_prints_stderr(self, capsys):
        runner = Runner(
            commands=["python -c \"import sys; sys.stderr.write('error\\n')\""],
            iterations=1,
            verbose=True,
        )
        runner.run()
        captured = capsys.readouterr()
        assert "error" in captured.err

    def test_verbose_output_with_stop(self, capsys):
        runner = Runner(
            commands=["echo ok"],
            iterations=5,
            stop_on_success=True,
            verbose=True,
        )
        runner.run()
        captured = capsys.readouterr()
        assert "Loop stopped." in captured.out

    def test_verbose_output_with_delay(self, capsys):
        runner = Runner(
            commands=["echo test"],
            iterations=2,
            delay=0.01,
            verbose=True,
        )
        runner.run()
        captured = capsys.readouterr()
        assert "Waiting" in captured.out

    def test_verbose_infinite_iterations_display(self, capsys):
        runner = Runner(
            commands=["echo ok"],
            iterations=None,
            stop_on_success=True,
            verbose=True,
        )
        runner.run()
        captured = capsys.readouterr()
        assert "Iteration 1\n" in captured.out or "Iteration 1" in captured.out

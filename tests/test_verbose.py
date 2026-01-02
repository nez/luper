"""Tests for verbose output mode."""

from luper.runner import Runner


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
        assert "\u2713" in captured.out
        assert "ok" in captured.out

    def test_verbose_output_prints_failure(self, capsys):
        runner = Runner(commands=["exit 1"], iterations=1, verbose=True)
        runner.run()
        captured = capsys.readouterr()
        assert "\u2717" in captured.out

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

    def test_verbose_output_stop_during_delay(self, capsys):
        import threading
        import time

        runner = Runner(
            commands=["echo test"],
            delay=10.0,
            verbose=True,
        )

        def stop_after_short_delay():
            time.sleep(0.05)
            runner.stop()

        threading.Thread(target=stop_after_short_delay).start()
        runner.run()
        captured = capsys.readouterr()
        assert "Loop stopped." in captured.out
        assert "Waiting" in captured.out

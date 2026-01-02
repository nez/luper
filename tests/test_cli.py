"""Tests for the CLI module."""

import pytest

from luper.cli import main, parse_args


class TestParseArgs:
    """Tests for argument parsing."""

    def test_single_command(self):
        args = parse_args(["-c", "echo hello"])
        assert args.commands == ["echo hello"]

    def test_multiple_commands(self):
        args = parse_args(["-c", "echo a", "-c", "echo b"])
        assert args.commands == ["echo a", "echo b"]

    def test_iterations(self):
        args = parse_args(["-c", "echo", "-n", "5"])
        assert args.iterations == 5

    def test_forever_flag(self):
        args = parse_args(["-c", "echo", "--forever"])
        assert args.forever is True

    def test_stop_on_error(self):
        args = parse_args(["-c", "echo", "--until-error"])
        assert args.stop_on_error is True

    def test_stop_on_success(self):
        args = parse_args(["-c", "echo", "--until-success"])
        assert args.stop_on_success is True

    def test_delay(self):
        args = parse_args(["-c", "echo", "-d", "2.5"])
        assert args.delay == 2.5

    def test_timeout(self):
        args = parse_args(["-c", "echo", "-t", "30"])
        assert args.timeout == 30.0

    def test_quiet_flag(self):
        args = parse_args(["-c", "echo", "-q"])
        assert args.quiet is True

    def test_no_shell_flag(self):
        args = parse_args(["-c", "echo", "--no-shell"])
        assert args.no_shell is True

    def test_no_shell_flag_default(self):
        args = parse_args(["-c", "echo"])
        assert args.no_shell is False

    def test_missing_command_raises(self):
        with pytest.raises(SystemExit):
            parse_args([])


class TestMain:
    """Tests for main entry point."""

    def test_successful_command(self):
        exit_code = main(["-c", "echo hello", "-n", "1", "-q"])
        assert exit_code == 0

    def test_failing_command(self):
        exit_code = main(["-c", "exit 1", "-n", "1", "-q"])
        assert exit_code == 1

    def test_invalid_arguments(self):
        exit_code = main([])
        assert exit_code == 2

    def test_conflicting_stop_conditions(self):
        exit_code = main([
            "-c", "echo",
            "--until-error",
            "--until-success",
            "-q",
        ])
        assert exit_code == 2

    def test_invalid_iterations(self):
        exit_code = main(["-c", "echo", "-n", "0", "-q"])
        assert exit_code == 2

    def test_negative_delay(self):
        exit_code = main(["-c", "echo", "-d", "-1", "-q"])
        assert exit_code == 2

    def test_negative_timeout(self):
        exit_code = main(["-c", "echo", "-t", "-1", "-q"])
        assert exit_code == 2

    def test_forever_overrides_iterations(self):
        exit_code = main([
            "-c", "echo test",
            "-n", "5",
            "--forever",
            "--until-success",
            "-q",
        ])
        assert exit_code == 0

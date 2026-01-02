"""Tests for the command executor."""

from luper.executor import execute_command


class TestExecuteCommand:
    """Tests for execute_command function."""

    def test_successful_command(self):
        result = execute_command("echo hello")
        assert result.success
        assert "hello" in result.stdout
        assert result.return_code == 0

    def test_failing_command(self):
        result = execute_command("exit 1")
        assert not result.success
        assert result.return_code == 1

    def test_command_not_found(self):
        result = execute_command("nonexistent_command_xyz", shell=False)
        assert not result.success
        assert result.return_code == 127
        assert "not found" in result.stderr.lower()

    def test_command_timeout(self):
        result = execute_command("sleep 10", timeout=0.1)
        assert not result.success
        assert result.return_code == 124
        assert "timed out" in result.stderr.lower()

    def test_command_within_timeout(self):
        result = execute_command("echo fast", timeout=5.0)
        assert result.success
        assert result.return_code == 0

    def test_shell_mode_with_pipes(self):
        result = execute_command("echo hello | cat", shell=True)
        assert result.success
        assert "hello" in result.stdout

    def test_non_shell_mode(self):
        result = execute_command("echo hello", shell=False)
        assert result.success
        assert "hello" in result.stdout

    def test_invalid_command_syntax(self):
        result = execute_command("echo 'unclosed", shell=False)
        assert not result.success
        assert result.return_code == 2
        assert "syntax" in result.stderr.lower()

    def test_permission_denied(self):
        result = execute_command("/etc/shadow", shell=False)
        assert not result.success
        assert result.return_code in (126, 127)

    def test_timeout_with_output(self):
        result = execute_command(
            "echo 'partial output' && sleep 10",
            shell=True,
            timeout=0.2,
        )
        assert not result.success
        assert result.return_code == 124
        assert "timed out" in result.stderr.lower()

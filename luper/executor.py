"""Command execution logic with error handling."""

import shlex
import subprocess
import time

from luper.models import CommandResult


def execute_command(
    command: str,
    shell: bool = True,
    timeout: float | None = None,
) -> CommandResult:
    """
    Execute a single command and return the result.

    When shell=True, commands are executed through the shell.
    When shell=False, commands are parsed and executed directly (safer).

    Args:
        command: The command to execute.
        shell: Execute through shell.
        timeout: Timeout in seconds for the command.

    Returns:
        CommandResult with execution details.
    """
    start = time.time()
    try:
        if shell:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        else:
            args = shlex.split(command)
            result = subprocess.run(
                args,
                shell=False,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

        duration = time.time() - start
        return CommandResult(
            command=command,
            return_code=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
            duration=duration,
        )
    except FileNotFoundError as e:
        duration = time.time() - start
        return CommandResult(
            command=command,
            return_code=127,
            stdout="",
            stderr=f"Command not found: {e}",
            duration=duration,
        )
    except subprocess.TimeoutExpired as e:
        duration = time.time() - start
        stdout = e.stdout or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        return CommandResult(
            command=command,
            return_code=124,
            stdout=stdout,
            stderr=f"Command timed out: {e}",
            duration=duration,
        )
    except ValueError as e:
        duration = time.time() - start
        return CommandResult(
            command=command,
            return_code=2,
            stdout="",
            stderr=f"Invalid command syntax: {e}",
            duration=duration,
        )
    except (OSError, PermissionError) as e:
        duration = time.time() - start
        return CommandResult(
            command=command,
            return_code=126,
            stdout="",
            stderr=f"System error: {e}",
            duration=duration,
        )

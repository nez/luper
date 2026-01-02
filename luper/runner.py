"""Core command loop execution logic."""

import shlex
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from colorama import Fore, Style, init as colorama_init

# Initialize colorama for cross-platform color support
colorama_init(autoreset=False)


@dataclass
class CommandResult:
    """Result of a single command execution."""

    command: str
    return_code: int
    stdout: str
    stderr: str
    duration: float

    @property
    def success(self) -> bool:
        """Return True if command executed successfully (exit code 0)."""
        return self.return_code == 0


@dataclass
class IterationResult:
    """Result of a complete loop iteration."""

    iteration: int
    results: list[CommandResult] = field(default_factory=list)
    total_duration: float = 0.0

    @property
    def all_success(self) -> bool:
        """Return True if all commands succeeded. Returns False for empty results."""
        return len(self.results) > 0 and all(r.success for r in self.results)

    @property
    def any_error(self) -> bool:
        """Return True if any command failed. Returns False for empty results."""
        return any(not r.success for r in self.results)


class Runner:
    """Execute commands in a loop with configurable stop conditions."""

    def __init__(
        self,
        commands: list[str],
        iterations: int | None = None,
        stop_on_error: bool = False,
        stop_on_success: bool = False,
        stop_condition: Callable[[IterationResult], bool] | None = None,
        delay: float = 0.0,
        timeout: float | None = None,
        shell: bool = True,
        verbose: bool = True,
    ):
        """
        Initialize the runner.

        Args:
            commands: List of shell commands to execute sequentially.
            iterations: Number of iterations (None for infinite).
            stop_on_error: Stop if any command fails.
            stop_on_success: Stop when all commands in an iteration succeed.
            stop_condition: Custom callable that receives IterationResult
                           and returns True to stop.
            delay: Delay in seconds between iterations.
            timeout: Timeout in seconds for each command (None for no timeout).
            shell: Execute commands through shell.
            verbose: Print output during execution.

        Raises:
            ValueError: If validation fails on input parameters.
        """
        # Validate commands
        if not commands:
            raise ValueError("Commands list cannot be empty")
        if not all(isinstance(cmd, str) for cmd in commands):
            raise ValueError("All commands must be strings")
        if any(not cmd.strip() for cmd in commands):
            raise ValueError("Commands cannot be empty or whitespace-only")

        # Validate iterations
        if iterations is not None and iterations < 1:
            raise ValueError(f"Iterations must be positive, got {iterations}")

        # Validate delay
        if delay < 0:
            raise ValueError(f"Delay cannot be negative, got {delay}")

        # Validate timeout
        if timeout is not None and timeout <= 0:
            raise ValueError(f"Timeout must be positive, got {timeout}")

        # Check for conflicting stop conditions
        if stop_on_error and stop_on_success:
            raise ValueError(
                "Cannot use both stop_on_error and stop_on_success. "
                "Use stop_condition for custom logic."
            )

        self.commands = commands
        self.iterations = iterations
        self.stop_on_error = stop_on_error
        self.stop_on_success = stop_on_success
        self.stop_condition = stop_condition
        self.delay = delay
        self.timeout = timeout
        self.shell = shell
        self.verbose = verbose
        self._stopped = False
        self._stop_lock = threading.Lock()

    def stop(self) -> None:
        """Signal the runner to stop after the current iteration. Thread-safe."""
        with self._stop_lock:
            self._stopped = True

    def _execute_command(self, command: str) -> CommandResult:
        """
        Execute a single command and return the result.

        When shell=True, commands are executed through the shell.
        When shell=False, commands are parsed and executed directly (safer).
        """
        start = time.time()
        try:
            if self.shell:
                # Shell mode: execute as-is through shell
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )
            else:
                # Non-shell mode: parse command and execute directly (safer)
                # This prevents shell injection attacks
                args = shlex.split(command)
                result = subprocess.run(
                    args,
                    shell=False,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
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
            # Command executable not found
            duration = time.time() - start
            return CommandResult(
                command=command,
                return_code=127,  # Standard "command not found" exit code
                stdout="",
                stderr=f"Command not found: {e}",
                duration=duration,
            )
        except subprocess.TimeoutExpired as e:
            # Command timed out
            duration = time.time() - start
            return CommandResult(
                command=command,
                return_code=124,  # Standard timeout exit code
                stdout=e.stdout or "",
                stderr=f"Command timed out: {e}",
                duration=duration,
            )
        except ValueError as e:
            # Invalid command (e.g., shlex parsing failed)
            duration = time.time() - start
            return CommandResult(
                command=command,
                return_code=2,  # Shell syntax error
                stdout="",
                stderr=f"Invalid command syntax: {e}",
                duration=duration,
            )
        except (OSError, PermissionError) as e:
            # System errors or permission denied
            duration = time.time() - start
            return CommandResult(
                command=command,
                return_code=126,  # Standard "permission denied" exit code
                stdout="",
                stderr=f"System error: {e}",
                duration=duration,
            )

    def _print_result(self, result: CommandResult, cmd_index: int) -> None:
        """Print command result to stdout/stderr with color formatting."""
        if result.success:
            status = f"{Fore.GREEN}✓{Style.RESET_ALL}"
        else:
            status = f"{Fore.RED}✗{Style.RESET_ALL}"

        print(f"  [{status}] Command {cmd_index + 1}: {result.command}")

        if result.stdout:
            for line in result.stdout.rstrip().split("\n"):
                print(f"      {line}")

        if result.stderr:
            for line in result.stderr.rstrip().split("\n"):
                print(f"      {Fore.YELLOW}{line}{Style.RESET_ALL}", file=sys.stderr)

    def _should_stop(self, iteration_result: IterationResult) -> bool:
        """Check if the loop should stop based on conditions. Thread-safe."""
        with self._stop_lock:
            if self._stopped:
                return True
        if self.stop_on_error and iteration_result.any_error:
            return True
        if self.stop_on_success and iteration_result.all_success:
            return True
        if self.stop_condition and self.stop_condition(iteration_result):
            return True
        return False

    def run(self) -> list[IterationResult]:
        """
        Execute the command loop.

        Returns:
            List of IterationResult for each completed iteration.
        """
        with self._stop_lock:
            self._stopped = False
        results: list[IterationResult] = []
        iteration = 0

        while True:
            if self.iterations is not None and iteration >= self.iterations:
                break

            iteration_start = time.time()
            iteration_result = IterationResult(iteration=iteration)

            if self.verbose:
                iter_display = f"{iteration + 1}"
                if self.iterations:
                    iter_display += f"/{self.iterations}"
                print(f"\n{Style.BRIGHT}Iteration {iter_display}{Style.RESET_ALL}")

            for i, command in enumerate(self.commands):
                cmd_result = self._execute_command(command)
                iteration_result.results.append(cmd_result)

                if self.verbose:
                    self._print_result(cmd_result, i)

            iteration_result.total_duration = time.time() - iteration_start
            results.append(iteration_result)

            if self._should_stop(iteration_result):
                if self.verbose:
                    print(f"\n{Style.BRIGHT}Loop stopped.{Style.RESET_ALL}")
                break

            iteration += 1

            if self.delay > 0 and (
                self.iterations is None or iteration < self.iterations
            ):
                if self.verbose:
                    print(f"  Waiting {self.delay}s...")
                time.sleep(self.delay)

        return results

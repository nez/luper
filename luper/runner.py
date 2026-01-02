"""Core command loop execution logic."""

import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Callable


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
        return self.return_code == 0


@dataclass
class IterationResult:
    """Result of a complete loop iteration."""

    iteration: int
    results: list[CommandResult] = field(default_factory=list)
    total_duration: float = 0.0

    @property
    def all_success(self) -> bool:
        return len(self.results) > 0 and all(r.success for r in self.results)

    @property
    def any_error(self) -> bool:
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
            shell: Execute commands through shell.
            verbose: Print output during execution.
        """
        self.commands = commands
        self.iterations = iterations
        self.stop_on_error = stop_on_error
        self.stop_on_success = stop_on_success
        self.stop_condition = stop_condition
        self.delay = delay
        self.shell = shell
        self.verbose = verbose
        self._stopped = False

    def stop(self) -> None:
        """Signal the runner to stop after the current iteration."""
        self._stopped = True

    def _execute_command(self, command: str) -> CommandResult:
        """Execute a single command and return the result."""
        start = time.time()
        try:
            result = subprocess.run(
                command,
                shell=self.shell,
                capture_output=True,
                text=True,
            )
            duration = time.time() - start
            return CommandResult(
                command=command,
                return_code=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                duration=duration,
            )
        except Exception as e:
            duration = time.time() - start
            return CommandResult(
                command=command,
                return_code=-1,
                stdout="",
                stderr=str(e),
                duration=duration,
            )

    def _print_result(self, result: CommandResult, cmd_index: int) -> None:
        """Print command result to stdout/stderr."""
        status = "\033[32m✓\033[0m" if result.success else "\033[31m✗\033[0m"
        print(f"  [{status}] Command {cmd_index + 1}: {result.command}")
        if result.stdout:
            for line in result.stdout.rstrip().split("\n"):
                print(f"      {line}")
        if result.stderr:
            for line in result.stderr.rstrip().split("\n"):
                print(f"      \033[33m{line}\033[0m", file=sys.stderr)

    def _should_stop(self, iteration_result: IterationResult) -> bool:
        """Check if the loop should stop based on conditions."""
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
                print(f"\n\033[1mIteration {iter_display}\033[0m")

            for i, command in enumerate(self.commands):
                cmd_result = self._execute_command(command)
                iteration_result.results.append(cmd_result)

                if self.verbose:
                    self._print_result(cmd_result, i)

            iteration_result.total_duration = time.time() - iteration_start
            results.append(iteration_result)

            if self._should_stop(iteration_result):
                if self.verbose:
                    print("\n\033[1mLoop stopped.\033[0m")
                break

            iteration += 1

            if self.delay > 0 and (
                self.iterations is None or iteration < self.iterations
            ):
                if self.verbose:
                    print(f"  Waiting {self.delay}s...")
                time.sleep(self.delay)

        return results

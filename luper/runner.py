"""Core command loop execution logic."""

import sys
import threading
import time
from collections.abc import Callable

from colorama import Fore, Style  # type: ignore[import-untyped]
from colorama import init as colorama_init  # type: ignore[import-untyped]

from luper.executor import execute_command
from luper.models import CommandResult, IterationResult

colorama_init(autoreset=False)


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
        self._validate_inputs(commands, iterations, delay, timeout,
                              stop_on_error, stop_on_success)

        self.commands = commands
        self.iterations = iterations
        self.stop_on_error = stop_on_error
        self.stop_on_success = stop_on_success
        self.stop_condition = stop_condition
        self.delay = delay
        self.timeout = timeout
        self.shell = shell
        self.verbose = verbose
        self._stop_event = threading.Event()

    def _validate_inputs(
        self,
        commands: list[str],
        iterations: int | None,
        delay: float,
        timeout: float | None,
        stop_on_error: bool,
        stop_on_success: bool,
    ) -> None:
        """Validate all input parameters."""
        if not commands:
            raise ValueError("Commands list cannot be empty")
        if not all(isinstance(cmd, str) for cmd in commands):
            raise ValueError("All commands must be strings")
        if any(not cmd.strip() for cmd in commands):
            raise ValueError("Commands cannot be empty or whitespace-only")
        if iterations is not None and iterations < 1:
            raise ValueError(f"Iterations must be positive, got {iterations}")
        if delay < 0:
            raise ValueError(f"Delay cannot be negative, got {delay}")
        if timeout is not None and timeout <= 0:
            raise ValueError(f"Timeout must be positive, got {timeout}")
        if stop_on_error and stop_on_success:
            raise ValueError(
                "Cannot use both stop_on_error and stop_on_success. "
                "Use stop_condition for custom logic."
            )

    def stop(self) -> None:
        """Signal the runner to stop after the current iteration. Thread-safe."""
        self._stop_event.set()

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
        if self._stop_event.is_set():
            return True
        if self.stop_on_error and iteration_result.any_error:
            return True
        if self.stop_on_success and iteration_result.all_success:
            return True
        return (
            self.stop_condition is not None
            and self.stop_condition(iteration_result)
        )

    def run(self) -> list[IterationResult]:
        """
        Execute the command loop.

        Returns:
            List of IterationResult for each completed iteration.
        """
        self._stop_event.clear()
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
                cmd_result = execute_command(command, self.shell, self.timeout)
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
                if self._stop_event.wait(self.delay):
                    if self.verbose:
                        print(f"\n{Style.BRIGHT}Loop stopped.{Style.RESET_ALL}")
                    break

        return results

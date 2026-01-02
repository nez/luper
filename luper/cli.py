"""Command-line interface for luper."""

from __future__ import annotations

import argparse
import signal
import sys
from typing import TYPE_CHECKING

from colorama import Fore, Style  # type: ignore[import-untyped]

if TYPE_CHECKING:
    from types import FrameType

from luper import __version__
from luper.runner import Runner


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="luper",
        description="Execute commands in a loop with configurable stop conditions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  luper -c "echo hello" -c "echo world" -n 3
      Run two commands 3 times

  luper -c "make test" --until-success
      Run make test until it succeeds

  luper -c "curl http://localhost:8080/health" --until-success -d 5
      Poll a health endpoint every 5 seconds until it responds

  luper -c "date" --forever -d 1
      Print the date every second indefinitely
""",
    )

    parser.add_argument(
        "-c", "--command",
        action="append",
        dest="commands",
        required=True,
        metavar="CMD",
        help="Command to execute (can be specified multiple times)",
    )

    parser.add_argument(
        "-n", "--iterations",
        type=int,
        default=None,
        metavar="N",
        help="Number of iterations (default: infinite)",
    )

    parser.add_argument(
        "--forever",
        action="store_true",
        help="Run indefinitely (same as not specifying -n)",
    )

    parser.add_argument(
        "--until-error",
        action="store_true",
        dest="stop_on_error",
        help="Stop when any command fails",
    )

    parser.add_argument(
        "--until-success",
        action="store_true",
        dest="stop_on_success",
        help="Stop when all commands succeed",
    )

    parser.add_argument(
        "-d", "--delay",
        type=float,
        default=0.0,
        metavar="SECS",
        help="Delay in seconds between iterations (default: 0)",
    )

    parser.add_argument(
        "-t", "--timeout",
        type=float,
        default=None,
        metavar="SECS",
        help="Timeout in seconds for each command (default: no timeout)",
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress output",
    )

    parser.add_argument(
        "--no-shell",
        action="store_true",
        dest="no_shell",
        help="Execute commands without shell (safer, no pipes/redirects)",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser.parse_args(args)


def main(args: list[str] | None = None) -> int:
    """
    Main entry point for the CLI.

    Returns:
        Exit code: 0 for success, non-zero for errors.
        - 0: All commands succeeded or no errors in last iteration
        - 1: Commands failed (generic error)
        - 2: Invalid arguments or configuration
        - 130: Interrupted by user (Ctrl+C)
    """
    try:
        parsed = parse_args(args)
    except SystemExit as e:
        # argparse exits with code 2 for invalid arguments
        return e.code if isinstance(e.code, int) else 2

    iterations = None if parsed.forever else parsed.iterations

    # Validate CLI arguments
    try:
        runner = Runner(
            commands=parsed.commands,
            iterations=iterations,
            stop_on_error=parsed.stop_on_error,
            stop_on_success=parsed.stop_on_success,
            delay=parsed.delay,
            timeout=parsed.timeout,
            shell=not parsed.no_shell,
            verbose=not parsed.quiet,
        )
    except ValueError as e:
        print(f"{Fore.RED}Error:{Style.RESET_ALL} {e}", file=sys.stderr)
        return 2

    # Track interrupt state for double Ctrl+C handling
    interrupt_count = 0

    def handle_interrupt(_signum: int, _frame: FrameType | None) -> None:
        nonlocal interrupt_count
        interrupt_count += 1

        if interrupt_count == 1:
            # First Ctrl+C: graceful stop
            print(f"\n{Fore.YELLOW}Interrupted, stopping...{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}Press Ctrl+C again to force exit.{Style.RESET_ALL}")
            runner.stop()
        else:
            # Second Ctrl+C: force exit
            print(f"\n{Fore.RED}Force interrupted!{Style.RESET_ALL}")
            sys.exit(130)

    # Set up signal handler
    old_handler = signal.signal(signal.SIGINT, handle_interrupt)

    try:
        results = runner.run()
    except KeyboardInterrupt:
        # This should not happen due to signal handler, but keep as fallback
        print(f"\n{Fore.YELLOW}Interrupted.{Style.RESET_ALL}")
        return 130
    finally:
        # Restore original signal handler
        signal.signal(signal.SIGINT, old_handler)

    # Return exit code based on results
    if not results:
        # No iterations completed (shouldn't happen normally)
        return 0

    # Check the last iteration for errors
    last = results[-1]
    if last.any_error:
        # Return the exit code of the first failed command
        for cmd_result in last.results:
            if not cmd_result.success:
                return cmd_result.return_code

    return 0


if __name__ == "__main__":
    sys.exit(main())

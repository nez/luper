"""Command-line interface for luper."""

import argparse
import signal
import sys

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
        "-q", "--quiet",
        action="store_true",
        help="Suppress output",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser.parse_args(args)


def main(args: list[str] | None = None) -> int:
    """Main entry point for the CLI."""
    parsed = parse_args(args)

    iterations = None if parsed.forever else parsed.iterations

    runner = Runner(
        commands=parsed.commands,
        iterations=iterations,
        stop_on_error=parsed.stop_on_error,
        stop_on_success=parsed.stop_on_success,
        delay=parsed.delay,
        verbose=not parsed.quiet,
    )

    def handle_interrupt(signum: int, frame: object) -> None:
        print("\n\033[33mInterrupted, stopping after current iteration...\033[0m")
        runner.stop()

    signal.signal(signal.SIGINT, handle_interrupt)

    try:
        results = runner.run()
    except KeyboardInterrupt:
        print("\n\033[33mForce interrupted.\033[0m")
        return 130

    if results:
        last = results[-1]
        if last.any_error:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

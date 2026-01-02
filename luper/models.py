"""Data models for command execution results."""

from dataclasses import dataclass, field


@dataclass
class CommandResult:
    """Result of a single command execution."""

    command: str
    return_code: int
    stdout: str
    stderr: str
    duration: float

    def __post_init__(self) -> None:
        """Validate fields after initialization."""
        if self.duration < 0:
            raise ValueError(f"Duration cannot be negative, got {self.duration}")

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

    def __post_init__(self) -> None:
        """Validate fields after initialization."""
        if self.iteration < 0:
            raise ValueError(f"Iteration cannot be negative, got {self.iteration}")
        if self.total_duration < 0:
            raise ValueError(
                f"Total duration cannot be negative, got {self.total_duration}"
            )

    @property
    def all_success(self) -> bool:
        """Return True if all commands succeeded. Returns False for empty results."""
        return len(self.results) > 0 and all(r.success for r in self.results)

    @property
    def any_error(self) -> bool:
        """Return True if any command failed. Returns False for empty results."""
        return any(not r.success for r in self.results)

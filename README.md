# Luper

Execute commands sequentially in a loop with configurable stop conditions.

## Installation

```bash
pip install -e .
```

## Usage

### Basic Examples

Run two commands 3 times:

```bash
luper -c "echo hello" -c "echo world" -n 3
```

Run indefinitely (Ctrl+C to stop):

```bash
luper -c "date" --forever -d 1
```

Run until a command succeeds:

```bash
luper -c "curl http://localhost:8080/health" --until-success -d 5
```

Run until a command fails:

```bash
luper -c "make test" --until-error
```

### Options

| Option | Description |
|--------|-------------|
| `-c`, `--command CMD` | Command to execute (can be specified multiple times) |
| `-n`, `--iterations N` | Number of iterations (default: infinite) |
| `--forever` | Run indefinitely |
| `--until-error` | Stop when any command fails |
| `--until-success` | Stop when all commands succeed |
| `-d`, `--delay SECS` | Delay in seconds between iterations |
| `-q`, `--quiet` | Suppress output |
| `--version` | Show version |

### Signal Handling

- **Ctrl+C once**: Gracefully stop after current iteration completes
- **Ctrl+C twice**: Force immediate exit

## Python API

```python
from luper import Runner

# Simple loop with fixed iterations
runner = Runner(
    commands=["echo hello", "echo world"],
    iterations=5,
)
results = runner.run()

# Loop until success
runner = Runner(
    commands=["make test"],
    stop_on_success=True,
    delay=2.0,
)
results = runner.run()

# Custom stop condition
runner = Runner(
    commands=["./check_status.sh"],
    stop_condition=lambda r: "ready" in r.results[0].stdout,
)
results = runner.run()

# Access results
for iteration in results:
    print(f"Iteration {iteration.iteration}: {'OK' if iteration.all_success else 'FAILED'}")
    for cmd_result in iteration.results:
        print(f"  {cmd_result.command}: {cmd_result.return_code}")
```

## License

MIT

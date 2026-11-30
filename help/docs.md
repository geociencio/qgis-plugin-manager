# qgis-manage docs

```text
qgis-manage docs v0.18.0
Validate docstring structure (Args, Returns, Raises)

Usage: qgis-manage docs [-h] SUBCOMMAND ...

Arguments:
  SUBCOMMAND
    validate  Validate docstrings against signatures and bodies

Options:
  -h, --help  show this help message and exit

Examples:
    # Validate docstrings in the current project
    qgis-manage docs validate

    # Fail on findings in CI
    qgis-manage docs validate --strict --json
```

# qgis-manage docs validate

```text
Usage: qgis-manage docs validate [-h] [--style {auto,google,numpy,sphinx}]
                                 [--strict] [--include-private]
                                 [--skip-short-docstrings] [--exclude EXCLUDE]
                                 [--json]
                                 [path]

Arguments:
  path                  Project directory (default: .)

Options:
  -h, --help            show this help message and exit
  --style {auto,google,numpy,sphinx}
                        Expected docstring style (default: auto)
  --strict              Exit 1 when findings are reported
  --include-private     Validate private functions and methods
  --skip-short-docstrings
                        Skip docstrings that only contain a summary
  --exclude EXCLUDE     Additional analyzer ignore pattern (repeatable)
  --json                Emit a machine-readable report
```

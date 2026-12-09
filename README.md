# Configuration Validator & Automated Issue Reporter

A beginner-friendly Python software engineering project. It validates JSON service configurations, reports errors and warnings, saves a JSON report, and records runs in SQLite.

## Features

- Checks required fields and allowed values.
- Detects invalid ports, duplicate service names, and conflicting enabled-service ports.
- Distinguishes errors from warnings.
- Handles missing files and invalid JSON with readable messages.
- Writes a JSON report and keeps a SQLite validation history.
- Includes unit tests.

## Requirements

Python 3.10 or newer. The project uses only Python's standard library; no third-party packages are required.

## Run it

From the project folder:

```</> bash
python main.py sample-config.json
```

Expected result: validation passes. Outputs are written to `validation-report.json`, `validation-history.db`, and `validator.log`.

Try the invalid sample:

```</> bash
python main.py sample-invalid-config.json
```

This should report errors and return exit code `1`.

Choose custom output paths:

```</> bash
python main.py sample-config.json --report reports/run1.json --database data/history.db
```

The output directories must already exist.

## Run tests

```</> bash
python -m unittest discover -s tests -v
```

## Configuration format
</> JSON
```{
  "environment": "development",
  "services": [
    {
      "name": "api",
      "port": 8080,
      "enabled": true
    }
  ]
}
```

Allowed environments: `development`, `testing`, `staging`, `production`.
Port numbers must be integers from 1 to 65535. Enabled services cannot share a port.

## Suggested next improvements

1. Add a `--strict` option that treats warnings as failures.
2. Add a command to show validation history from SQLite.
3. Add more configuration rules and tests.
4. Add a GitHub Actions workflow to run tests on every push.
5. Optionally upload reports to an AWS S3 bucket (use a test bucket and never commit credentials).

## Resume guidance

After you have run the program, reviewed the code, and can explain it, describe what you actually implemented. Do not claim AWS integration unless you build and test it.

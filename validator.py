"""Validate service configuration files and report actionable issues."""

from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logging.basicConfig(
    filename="validator.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
LOGGER = logging.getLogger(__name__)

REQUIRED_TOP_LEVEL = {"environment", "services"}
ALLOWED_ENVIRONMENTS = {"development", "testing", "staging", "production"}
REQUIRED_SERVICE_FIELDS = {"name", "port", "enabled"}
ALLOWED_SERVICE_FIELDS = REQUIRED_SERVICE_FIELDS | {"description"}


@dataclass
class Issue:
    severity: str
    code: str
    location: str
    message: str


def _issue(severity: str, code: str, location: str, message: str) -> Issue:
    return Issue(severity, code, location, message)


def validate_config(data: Any) -> list[Issue]:
    """Return validation issues. An empty list means the config is valid."""
    issues: list[Issue] = []

    if not isinstance(data, dict):
        return [_issue("ERROR", "ROOT_NOT_OBJECT", "$", "Top-level JSON value must be an object.")]

    missing_top = REQUIRED_TOP_LEVEL - data.keys()
    for field in sorted(missing_top):
        issues.append(_issue("ERROR", "MISSING_FIELD", field, f"Required top-level field '{field}' is missing."))

    unknown_top = data.keys() - REQUIRED_TOP_LEVEL
    for field in sorted(unknown_top):
        issues.append(_issue("WARNING", "UNKNOWN_FIELD", field, f"Unrecognized top-level field '{field}'."))

    environment = data.get("environment")
    if "environment" in data and environment not in ALLOWED_ENVIRONMENTS:
        issues.append(_issue(
            "ERROR", "INVALID_ENVIRONMENT", "environment",
            f"Environment must be one of: {', '.join(sorted(ALLOWED_ENVIRONMENTS))}."
        ))

    services = data.get("services")
    if "services" not in data:
        return issues
    if not isinstance(services, list):
        issues.append(_issue("ERROR", "SERVICES_NOT_LIST", "services", "'services' must be a list."))
        return issues

    seen_names: set[str] = set()
    port_owners: dict[int, str] = {}

    for index, service in enumerate(services):
        location = f"services[{index}]"
        if not isinstance(service, dict):
            issues.append(_issue("ERROR", "SERVICE_NOT_OBJECT", location, "Each service must be an object."))
            continue

        for field in sorted(REQUIRED_SERVICE_FIELDS - service.keys()):
            issues.append(_issue("ERROR", "MISSING_FIELD", f"{location}.{field}", f"Required field '{field}' is missing."))

        for field in sorted(service.keys() - ALLOWED_SERVICE_FIELDS):
            issues.append(_issue("WARNING", "UNKNOWN_FIELD", f"{location}.{field}", f"Unrecognized service field '{field}'."))

        name = service.get("name")
        if not isinstance(name, str) or not name.strip():
            if "name" in service:
                issues.append(_issue("ERROR", "INVALID_NAME", f"{location}.name", "Service name must be a non-empty string."))
        elif name in seen_names:
            issues.append(_issue("ERROR", "DUPLICATE_NAME", f"{location}.name", f"Service name '{name}' is duplicated."))
        else:
            seen_names.add(name)

        port = service.get("port")
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            if "port" in service:
                issues.append(_issue("ERROR", "INVALID_PORT", f"{location}.port", "Port must be an integer from 1 to 65535."))
        elif service.get("enabled") is True:
            if port in port_owners:
                issues.append(_issue(
                    "ERROR", "PORT_CONFLICT", f"{location}.port",
                    f"Port {port} is also used by enabled service '{port_owners[port]}'."
                ))
            else:
                port_owners[port] = str(name or f"service at index {index}")

        enabled = service.get("enabled")
        if "enabled" in service and not isinstance(enabled, bool):
            issues.append(_issue("ERROR", "INVALID_ENABLED", f"{location}.enabled", "'enabled' must be true or false."))

    return issues


def load_json(path: str | Path) -> Any:
    """Load JSON, allowing the caller to handle file and parse errors."""
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_report(issues: list[Issue], output_path: str | Path) -> None:
    """Write a readable JSON report."""
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if not any(i.severity == "ERROR" for i in issues) else "FAIL",
        "error_count": sum(i.severity == "ERROR" for i in issues),
        "warning_count": sum(i.severity == "WARNING" for i in issues),
        "issues": [asdict(issue) for issue in issues],
    }
    Path(output_path).write_text(json.dumps(report, indent=2), encoding="utf-8")


def store_run(database_path: str | Path, config_path: str, issues: list[Issue]) -> int:
    """Store a validation run and its issues in SQLite; return the run ID."""
    with sqlite3.connect(database_path) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS validation_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_path TEXT NOT NULL,
                created_at_utc TEXT NOT NULL,
                status TEXT NOT NULL,
                issue_count INTEGER NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS validation_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                severity TEXT NOT NULL,
                code TEXT NOT NULL,
                location TEXT NOT NULL,
                message TEXT NOT NULL,
                FOREIGN KEY(run_id) REFERENCES validation_runs(id)
            )
        """)
        status = "FAIL" if any(i.severity == "ERROR" for i in issues) else "PASS"
        cursor = connection.execute(
            "INSERT INTO validation_runs (config_path, created_at_utc, status, issue_count) VALUES (?, ?, ?, ?)",
            (config_path, datetime.now(timezone.utc).isoformat(), status, len(issues)),
        )
        run_id = int(cursor.lastrowid)
        connection.executemany(
            "INSERT INTO validation_issues (run_id, severity, code, location, message) VALUES (?, ?, ?, ?, ?)",
            [(run_id, i.severity, i.code, i.location, i.message) for i in issues],
        )
        return run_id

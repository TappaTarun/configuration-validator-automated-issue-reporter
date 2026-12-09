import unittest

from validator import validate_config


class ValidateConfigTests(unittest.TestCase):
    def test_valid_config_has_no_issues(self):
        data = {
            "environment": "development",
            "services": [{"name": "api", "port": 8080, "enabled": True}],
        }
        self.assertEqual(validate_config(data), [])

    def test_missing_top_level_field_is_reported(self):
        issues = validate_config({"environment": "testing"})
        self.assertIn("MISSING_FIELD", [issue.code for issue in issues])

    def test_invalid_port_is_reported(self):
        data = {
            "environment": "development",
            "services": [{"name": "api", "port": 70000, "enabled": True}],
        }
        self.assertIn("INVALID_PORT", [issue.code for issue in validate_config(data)])

    def test_enabled_services_cannot_share_port(self):
        data = {
            "environment": "development",
            "services": [
                {"name": "api", "port": 8080, "enabled": True},
                {"name": "worker", "port": 8080, "enabled": True},
            ],
        }
        self.assertIn("PORT_CONFLICT", [issue.code for issue in validate_config(data)])

    def test_unknown_field_is_warning(self):
        data = {
            "environment": "development",
            "services": [{"name": "api", "port": 8080, "enabled": True, "extra": 1}],
        }
        issues = validate_config(data)
        self.assertIn("UNKNOWN_FIELD", [issue.code for issue in issues])
        self.assertFalse(any(issue.severity == "ERROR" for issue in issues))


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from test_prompt import _normalize_endpoint_result


class NormalizeEndpointResultTests(unittest.TestCase):
    def setUp(self):
        self.endpoint = {
            "endpoint_id": "GET /users/{user_id}",
            "path": "/users/{user_id}",
            "method": "GET",
            "operation_id": "get_user",
            "summary": "Get a user",
        }

    def test_normalizes_flat_v4_response_with_ir_metadata(self):
        parsed_answer = {
            "semantic_metadata": {"crud": "READ"},
            "status": {"BOLA": "no_indicator"},
            "findings": [],
        }

        result = _normalize_endpoint_result(
            parsed_answer, self.endpoint, self.endpoint["endpoint_id"]
        )

        self.assertEqual(result["endpoint_id"], self.endpoint["endpoint_id"])
        self.assertEqual(result["path"], self.endpoint["path"])
        self.assertEqual(result["method"], self.endpoint["method"])
        self.assertEqual(result["operation_id"], self.endpoint["operation_id"])
        self.assertEqual(result["summary"], self.endpoint["summary"])
        self.assertEqual(result["semantic_metadata"], parsed_answer["semantic_metadata"])
        self.assertEqual(result["findings"], [])

    def test_preserves_nested_endpoint_response_and_uses_ir_metadata(self):
        parsed_answer = {
            "endpoint": {
                "endpoint_id": self.endpoint["endpoint_id"],
                "path": "/incorrect",
                "findings": [],
            }
        }

        result = _normalize_endpoint_result(
            parsed_answer, self.endpoint, self.endpoint["endpoint_id"]
        )

        self.assertEqual(result["path"], self.endpoint["path"])
        self.assertEqual(result["method"], self.endpoint["method"])
        self.assertEqual(result["findings"], [])

    def test_rejects_mismatched_nested_endpoint_id(self):
        parsed_answer = {"endpoint": {"endpoint_id": "POST /different"}}

        with self.assertRaisesRegex(ValueError, "không khớp"):
            _normalize_endpoint_result(
                parsed_answer, self.endpoint, self.endpoint["endpoint_id"]
            )


if __name__ == "__main__":
    unittest.main()

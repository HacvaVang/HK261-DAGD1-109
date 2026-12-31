import sys
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import prompt_architecture.prompt as prompt
from prompt_architecture.prompt import _normalize_endpoint_result
from api_context_selector import APIContextSelector, api_context_selector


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


class OutputDirectoryTests(unittest.TestCase):
    def setUp(self):
        self.original_result_dir = prompt.RESULT_DIR

    def tearDown(self):
        prompt.RESULT_DIR = self.original_result_dir

    def test_creates_folder_from_model_and_ir_title(self):
        with TemporaryDirectory() as temp_dir:
            prompt.RESULT_DIR = Path(temp_dir)
            output_directory = prompt.create_output_directory(
                "llama3.1:8b",
                "VAmPI",
            )

            self.assertEqual(
                output_directory,
                Path(temp_dir) / "llama3.1_8b_VAmPI",
            )
            self.assertTrue(output_directory.is_dir())


class APIContextSelectorTests(unittest.TestCase):
    def setUp(self):
        self.ir_data = {
            "endpoints": [
                {"endpoint_id": "GET /users", "path": "/users", "method": "GET"},
            ],
            "dependency_stats": {
                "edges": [],
                "stats": {"login_endpoint": None},
            },
            "resource_tree": {
                "root": {
                    "kind": "root",
                    "path": "/",
                    "children": [],
                    "operations": [],
                    "id_sources": [],
                },
            },
        }

    def test_selector_has_no_similarity_output(self):
        selector = APIContextSelector(self.ir_data)
        context, debug = api_context_selector(
            selector,
            {"endpoint_id": "GET /users"},
            hops=1,
        )

        self.assertNotIn("similarity", debug)
        self.assertNotIn("top_k", debug)
        self.assertEqual(context["endpoint_count"], 1)


if __name__ == "__main__":
    unittest.main()

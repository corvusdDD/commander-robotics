import unittest

from agent_result import (
    create_agent_result,
    validate_agent_result_contract
)


class TestAgentResult(unittest.TestCase):

    def test_create_success_result(self):
        result = create_agent_result(
            agent="research",
            status="success",
            result="Research completed."
        )

        self.assertEqual(result["agent"], "research")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["result"], "Research completed.")
        self.assertIsNone(result["error"])

    def test_create_failed_result(self):
        result = create_agent_result(
            agent="general",
            status="failed",
            error="Local model unavailable."
        )

        self.assertEqual(result["agent"], "general")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["result"], "")
        self.assertEqual(result["error"], "Local model unavailable.")

    def test_reject_non_dictionary(self):
        validation = validate_agent_result_contract("invalid")
        self.assertFalse(validation["valid"])

    def test_reject_missing_error_field(self):
        result = {
            "agent": "research",
            "status": "success",
            "result": "Completed."
        }

        validation = validate_agent_result_contract(result)
        self.assertFalse(validation["valid"])

    def test_reject_empty_agent(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent=" ",
                status="success",
                result="Completed."
            )

    def test_reject_invalid_status(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status="running",
                result="Completed."
            )

    def test_reject_non_string_status(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status=None,
                result="Completed."
            )

    def test_reject_empty_success_result(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status="success",
                result=" "
            )

    def test_reject_failed_result_without_error(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status="failed"
            )

    def test_reject_failed_result_with_output(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status="failed",
                result="Partial output.",
                error="Execution failed."
            )

    def test_reject_non_string_result(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="general",
                status="success",
                result={"answer": "hello"}
            )

    def test_reject_success_with_error(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status="success",
                result="Completed.",
                error="Unexpected error."
            )


    def test_reject_non_string_agent(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent=123,
                status="success",
                result="Completed."
            )

    def test_reject_non_string_error(self):
        with self.assertRaises(ValueError):
            create_agent_result(
                agent="research",
                status="failed",
                error=123
            )

    def test_reject_missing_error_field_on_success(self):
        result = {
            "agent": "research",
            "status": "success",
            "result": "Completed."
        }

        validation = validate_agent_result_contract(result)
        self.assertFalse(validation["valid"])
        self.assertEqual(
            validation["reason"],
            "Missing field: error"
        )


if __name__ == "__main__":
    unittest.main()

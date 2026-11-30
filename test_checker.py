import unittest
from checker import check_groundedness
from examples import EXAMPLE_CASES, REFERENCE_POLICY


class TestGroundedChecker(unittest.TestCase):
    def test_fully_supported_case(self):
        case = EXAMPLE_CASES[0]
        result = check_groundedness(
            REFERENCE_POLICY,
            case["answer"],
            required_facts=case.get("required_facts"),
        )
        self.assertEqual(result["overall_verdict"], "SUPPORTED")
        self.assertEqual(result["supported_count"], 2)
        self.assertEqual(result["unsupported_count"], 0)
        self.assertEqual(
            result["missing_required_facts"],
            ["Original tags must remain attached and proof of purchase is required."],
        )

    def test_unsupported_hallucinated_case(self):
        case = EXAMPLE_CASES[1]
        result = check_groundedness(REFERENCE_POLICY, case["answer"])
        self.assertEqual(result["overall_verdict"], "UNSUPPORTED")
        self.assertEqual(result["supported_count"], 0)
        self.assertGreaterEqual(result["unsupported_count"], 2)

    def test_partially_supported_in_between_case(self):
        case = EXAMPLE_CASES[2]
        result = check_groundedness(REFERENCE_POLICY, case["answer"])
        self.assertEqual(result["overall_verdict"], "PARTIALLY_SUPPORTED")
        self.assertEqual(result["claims"][0]["verdict"], "SUPPORTED")
        self.assertEqual(result["claims"][1]["verdict"], "UNSUPPORTED")

    def test_numeric_contradiction_detection(self):
        result = check_groundedness(
            REFERENCE_POLICY,
            "Customers may return unworn items within 60 days of delivery for a full refund.",
        )
        self.assertEqual(result["claims"][0]["verdict"], "CONTRADICTED")


if __name__ == "__main__":
    unittest.main()

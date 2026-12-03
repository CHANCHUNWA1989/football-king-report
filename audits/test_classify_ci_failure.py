import unittest
from classify_ci_failure import classify

class ClassificationTests(unittest.TestCase):
    def test_pre_step(self):
        self.assertEqual(classify({"conclusion":"failure","runner_name":"","steps":[]}),
                         "PRE_STEP_FAILURE_INVESTIGATE_RUNNER_OR_POLICY")
    def test_failed_step(self):
        self.assertEqual(classify({"conclusion":"failure","runner_name":"runner-1",
                                   "steps":[{"conclusion":"failure"}]}),
                         "STEP_FAILURE_INSPECT_LOGS")
    def test_success_is_not_production_certification(self):
        self.assertEqual(classify({"conclusion":"success"}), "SUCCESS_CHECK_ARTIFACTS")
    def test_unknown(self):
        self.assertEqual(classify({}), "UNKNOWN_NOT_FAILED")
    def test_invalid_steps_fail_closed(self):
        for steps in ({}, "bad", [None]):
            self.assertEqual(classify({"conclusion":"failure","runner_name":"","steps":steps}),
                             "UNKNOWN_INVALID_STEPS")
    def test_missing_steps_is_pre_step(self):
        self.assertEqual(classify({"conclusion":"failure","runner_name":None}),
                         "PRE_STEP_FAILURE_INVESTIGATE_RUNNER_OR_POLICY")
    def test_no_invented_step(self):
        self.assertEqual(classify({"conclusion":"failure","runner_name":"runner-1","steps":[]}),
                         "FAILURE_WITHOUT_IDENTIFIED_STEP")
if __name__ == "__main__":
    unittest.main()

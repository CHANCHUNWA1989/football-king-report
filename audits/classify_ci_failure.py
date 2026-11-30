"""Classify GitHub Actions job metadata without guessing root cause.

This offline helper does not access networks, secrets or trading APIs.
"""
import json
import sys

def classify(job):
    if not isinstance(job, dict):
        return "UNKNOWN_INVALID_JOB"
    if job.get("conclusion") == "success":
        return "SUCCESS_CHECK_ARTIFACTS"
    if job.get("conclusion") != "failure":
        return "UNKNOWN_NOT_FAILED"
    if not job.get("runner_name") and not job.get("steps"):
        return "PRE_STEP_FAILURE_INVESTIGATE_RUNNER_OR_POLICY"
    steps = job.get("steps") or []
    if any(step.get("conclusion") == "failure" for step in steps):
        return "STEP_FAILURE_INSPECT_LOGS"
    return "FAILURE_WITHOUT_IDENTIFIED_STEP"

if __name__ == "__main__":
    data = json.load(sys.stdin)
    print(classify(data))

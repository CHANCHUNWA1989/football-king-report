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
    raw_steps = job.get("steps", [])
    if raw_steps is None:
        raw_steps = []
    if not isinstance(raw_steps, list) or any(not isinstance(step, dict) for step in raw_steps):
        return "UNKNOWN_INVALID_STEPS"
    steps = raw_steps
    if not job.get("runner_name") and not steps:
        return "PRE_STEP_FAILURE_INVESTIGATE_RUNNER_OR_POLICY"
    if any(step.get("conclusion") == "failure" for step in steps):
        return "STEP_FAILURE_INSPECT_LOGS"
    return "FAILURE_WITHOUT_IDENTIFIED_STEP"

if __name__ == "__main__":
    data = json.load(sys.stdin)
    print(classify(data))

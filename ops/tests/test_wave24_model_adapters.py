from datetime import datetime, timedelta, timezone
import unittest
from ops.wave24_model_contract import MODELS
from ops.wave24_model_adapters import evaluate_models


class AdapterTests(unittest.TestCase):
    def setUp(self):
        k = datetime(2026, 1, 2, tzinfo=timezone.utc)
        self.args = dict(fixture_id="fixture", kickoff=k,
                         cutoff=k-timedelta(hours=2), captured=k-timedelta(hours=1),
                         training_available_until={m:k-timedelta(days=1) for m in MODELS})
        self.adapters = {m:lambda **kw: (.5,.25,.25) for m in MODELS}

    def test_valid(self):
        result = evaluate_models(self.adapters, **self.args)
        self.assertEqual(set(result["probabilities"]), MODELS)
        self.assertFalse(result["promotion_eligible"])

    def test_missing(self):
        self.adapters.pop(next(iter(MODELS)))
        with self.assertRaises(ValueError):
            evaluate_models(self.adapters, **self.args)

    def test_bad_output(self):
        self.adapters[next(iter(MODELS))] = lambda **kw: (.8,.8,.8)
        with self.assertRaises(ValueError):
            evaluate_models(self.adapters, **self.args)

"""Research-only adapter interface; no model fitting or source authentication."""
from ops.wave24_model_contract import MODELS, Forecast, compare_contract


def evaluate_models(adapters, *, fixture_id, kickoff, cutoff, captured,
                    training_available_until):
    if set(adapters) != MODELS:
        raise ValueError("exactly four named adapters required")
    if set(training_available_until) != MODELS:
        raise ValueError("per-model training timestamps required")
    rows = []
    for name in sorted(MODELS):
        adapter = adapters[name]
        if not callable(adapter):
            raise ValueError("adapter must be callable")
        probabilities = adapter(fixture_id=fixture_id, cutoff=cutoff)
        rows.append(Forecast(fixture_id, name, kickoff, cutoff, captured,
                             training_available_until[name], probabilities))
    return compare_contract(rows)

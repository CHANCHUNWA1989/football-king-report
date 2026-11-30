"""Offline import-only research dependency check. Never publishes predictions."""
from importlib import import_module, metadata

PACKAGES = (
    ("penaltyblog", "penaltyblog", "1.13.2"),
    ("dixon-coles", "dixon_coles", "0.1.0"),
)

for distribution, module, expected in PACKAGES:
    installed = metadata.version(distribution)
    assert installed == expected, (distribution, installed, expected)
    import_module(module)
    print(f"{distribution} {installed}: import OK")

print("RESEARCH_ONLY: no model calibration, no market data, no production enablement")

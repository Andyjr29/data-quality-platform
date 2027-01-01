"""Mêmes preuves sur les vrais fichiers ; ignoré s'ils sont absents (ex. CI)."""

from pathlib import Path

import pytest
from evidence import EVIDENCE

from chaos import SCENARIOS, SPECS, inject, load


@pytest.mark.parametrize("name", SPECS)
def test_real_dataset(name):
    spec = SPECS[name]
    if not (Path("data/raw") / spec.filename).exists():
        pytest.skip("dataset non téléchargé")
    clean = load(spec)
    assert not clean.isna().any().any()
    for scenario in SCENARIOS:
        bad, _ = inject(clean, spec, scenario)
        assert EVIDENCE[scenario](clean, bad, spec), scenario
        assert not EVIDENCE[scenario](clean, clean, spec), scenario

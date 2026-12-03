import os
import sys

# Ensure project root is importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import xc_engine
import systems.morphogenesis as morph_mod


def test_xc_runtime_initialization_and_step():
    xc_path = os.path.join(ROOT, "xembra.xc") if os.path.exists(os.path.join(ROOT, "xembra.xc")) else None
    rt = xc_engine.XCBlueprintRuntime(xc_path=xc_path)
    assert len(rt.psi) >= 5
    rt.step(0.35, {"bond_delta": 0.20}, "calm", 0.40)
    assert "DN" in rt.last_measures
    assert rt.last_measures["DN"] >= 0.0
    assert isinstance(rt.last_action, str) and len(rt.last_action) > 0


def test_decode_live_state_layers():
    xc_path = os.path.join(ROOT, "xembra.xc") if os.path.exists(os.path.join(ROOT, "xembra.xc")) else None
    rt = xc_engine.XCBlueprintRuntime(xc_path=xc_path)
    rt.step(0.30, {"bond_delta": 0.15}, "warm", 0.35)
    report = morph_mod.decode_live_state(rt)
    assert "Continuous State Vector" in report
    assert "Operator Discrepancy" in report
    assert "Policy Arbitration" in report
    assert "Cross-Modal Translation" in report


def test_stage2_memory_ablation_divergence():
    _, _, rec = morph_mod.run_memory_ablation(seed=17701, turns=6)
    assert rec["turns"] == 6
    assert rec["mean_divergence"] > 0.0
    assert len(rec["psi_with_memory"]) == len(rec["psi_no_memory"])


def test_stage7_and_stage9_morphogenesis_metrics():
    canvas, stats = morph_mod.grow_society_lattice(
        [0.7, -0.5, 0.7, 0.6, -0.5], 0.07, "Mara",
        [0.8, -0.6, 0.8, 0.65, -0.6], 0.08, "XembraCore",
        peer_div=0.25
    )
    assert "+" in canvas and "|" in canvas
    assert 0.0 < stats["occupancy_density"] <= 1.0
    assert stats["bridge_count"] >= 0

    tri_canvas, tri_stats = morph_mod.grow_triadic_lattice(
        [
            {"name": "Mara", "psi": [0.7, -0.5, 0.7, 0.6, -0.5], "dn": 0.07},
            {"name": "XembraCore", "psi": [0.8, -0.6, 0.8, 0.65, -0.6], "dn": 0.08},
            {"name": "Solis", "psi": [0.65, -0.4, 0.7, 0.7, -0.45], "dn": 0.065},
        ],
        coherence=0.60,
        mean_div=0.28,
    )
    assert "+" in tri_canvas
    assert 0.0 < tri_stats["occupancy_density"] <= 1.0
    assert len(tri_stats["territory_shares"]) == 3


def test_stage8_perturbation_and_recovery():
    xc_path = os.path.join(ROOT, "xembra.xc") if os.path.exists(os.path.join(ROOT, "xembra.xc")) else None
    rt = xc_engine.XCBlueprintRuntime(xc_path=xc_path)
    _, _, rec = morph_mod.run_perturbation_experiment(rt, mode="noise", steps=4)
    assert rec["mode"] == "noise"
    assert rec["symmetry_recovery_pct"] > 50.0
    assert len(rec["trajectory"]) == 6

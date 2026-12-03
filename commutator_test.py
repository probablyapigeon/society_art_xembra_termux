import sys, json, time
import numpy as np
from xc_engine import XCBlueprintRuntime

def run_commutator_experiment(xc_path="xembra.xc", steps=10):
    rt_ab = XCBlueprintRuntime(xc_path)
    rt_ba = XCBlueprintRuntime(xc_path)

    op_names = list(rt_ab.op_fns.keys())
    if len(op_names) in (0, 1):
        raise ValueError("Need at least 2 operators in .xc file to test operator order.")

    op_a_name, op_b_name = op_names[0], op_names[1]
    op_a = rt_ab.op_fns[op_a_name]
    op_b = rt_ab.op_fns[op_b_name]

    # Measure linear commutator norm ||[A, B]|| if matrices exist
    mats = list(rt_ab.matrices.values())
    lin_comm = float(np.linalg.norm(mats[0] @ mats[1] - mats[1] @ mats[0])) if len(mats) in (2, 3, 4, 5) else 0.0

    # Commuting null control (symmetric identity-scaled operators)
    n = len(rt_ab.psi)
    c1 = np.eye(n) * 0.85
    c2 = np.eye(n) * 0.75
    ctrl_ab = np.tanh(c2 @ np.tanh(c1 @ rt_ab.psi.copy()))
    ctrl_ba = np.tanh(c1 @ np.tanh(c2 @ rt_ba.psi.copy()))
    ctrl_div = float(np.linalg.norm(ctrl_ab - ctrl_ba))

    print(f"=== Stage 1 Operator-Order Experiment: {rt_ab.name} (seed={rt_ab.seed}) ===")
    print(f"Order AB: {op_a_name} -> {op_b_name}   vs   Order BA: {op_b_name} -> {op_a_name}")
    print(f"Linear Commutator Norm ||[A, B]|| = {round(lin_comm, 5)}")
    print(f"Commuting Null Control Divergence = {round(ctrl_div, 8)} (Level A invariant check)\n")

    psi_ab = rt_ab.psi.copy()
    psi_ba = rt_ba.psi.copy()
    history = []

    for step in range(1, steps + 1):
        # Local single-step order discrepancy at current state
        local_dn = float(np.linalg.norm(op_b(op_a(psi_ab)) - op_a(op_b(psi_ab))))

        # Advance AB trajectory
        psi_ab = op_b(op_a(psi_ab))
        rt_ab.psi = psi_ab
        act_ab, _ = rt_ab.eval_policy()

        # Advance BA trajectory
        psi_ba = op_a(op_b(psi_ba))
        rt_ba.psi = psi_ba
        act_ba, _ = rt_ba.eval_policy()

        # Cumulative trajectory divergence D(Psi_t^AB, Psi_t^BA)
        traj_div = float(np.linalg.norm(psi_ab - psi_ba))
        action_flip = (act_ab != act_ba)

        print(
            f"Step {step:02d} | Local DN={round(local_dn, 5)} | "
            f"Cumul Div D(AB,BA)={round(traj_div, 5)} | "
            f"Action AB={act_ab} vs BA={act_ba} (Flip={action_flip})"
        )

        rec = {
            "step": step,
            "program": rt_ab.name,
            "seed": rt_ab.seed,
            "timestamp": time.time(),
            "linear_commutator": round(lin_comm, 6),
            "local_dn": round(local_dn, 6),
            "trajectory_divergence": round(traj_div, 6),
            "psi_ab": [round(float(v), 5) for v in psi_ab],
            "psi_ba": [round(float(v), 5) for v in psi_ba],
            "action_ab": act_ab,
            "action_ba": act_ba,
            "action_flip": action_flip
        }
        history.append(rec)
        with open("commutator_experiment.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    print("\n--- Final State Comparison at Step", steps, "---")
    for i, fname in enumerate(rt_ab.field_names):
        diff = round(float(psi_ab[i] - psi_ba[i]), 5)
        print(f"  {fname:12s}: AB={round(float(psi_ab[i]), 4):7.4f} | BA={round(float(psi_ba[i]), 4):7.4f} | delta={diff:+.5f}")

    return history

if __name__ == "__main__":
    xc_file = sys.argv[1] if len(sys.argv) in (2, 3) and not sys.argv[1].isdigit() else "xembra.xc"
    n_steps = int(sys.argv[-1]) if len(sys.argv) in (2, 3) and sys.argv[-1].isdigit() else 10
    run_commutator_experiment(xc_file, steps=n_steps)


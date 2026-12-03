import os, re, json, time
import numpy as np
from xc_cli import parse_xc, check_ir, eval_expr, DEFAULT_MATRICES

FALLBACK_XC = """
xembra XembraCore version 0.1 {
  seed = 17701
  state Psi {
    trust: real = 0.55
    fear: real = 0.18
    loyalty: real = 0.46
    curiosity: real = 0.66
    resentment: real = 0.08
  }
  operator Focus { map = tanh(F @ Psi) }
  operator Volition { map = tanh(V @ Psi) }
  measure DN { value = norm(Volition(Focus(Psi)) - Focus(Volition(Psi))) }
  actions { HELP ASK_QUESTION REFUSE WITHDRAW }
  policy SelectAction {
    score HELP = trust + loyalty - fear
    score ASK_QUESTION = curiosity - 0.5 * fear
    score REFUSE = resentment + fear
    score WITHDRAW = fear + resentment - trust
    select argmax
  }
  cycle {
    Psi <- Focus(Psi)
    Psi <- Volition(Psi)
    action <- SelectAction(Psi)
  }
}
"""

class XCBlueprintRuntime:
    def __init__(self, xc_path=None):
        self.xc_path = xc_path
        if xc_path and os.path.exists(xc_path):
            raw = open(xc_path, "r", encoding="utf-8").read()
        else:
            raw = FALLBACK_XC
            self.xc_path = "built-in"

        self.ir = parse_xc(raw)
        errs = check_ir(self.ir, raw)
        if errs:
            raise ValueError(f"Invalid .xc file ({self.xc_path}): {errs}")

        self.name = self.ir["name"]
        self.version = self.ir["version"]
        self.seed = self.ir["seed"] or 17701
        np.random.seed(self.seed)

        self.state_name = self.ir["state_name"]
        self.field_names = list(self.ir["state_fields"].keys())
        self.psi = np.array([self.ir["state_fields"][k]["init"] for k in self.field_names], dtype=float)
        n = len(self.field_names)

        self.matrices = {}
        for op_name, expr in self.ir["operators"].items():
            mat_m = re.search(r"([A-Z])\s*@", expr)
            if mat_m:
                sym = mat_m.group(1)
                if sym in DEFAULT_MATRICES and DEFAULT_MATRICES[sym].shape == (n, n):
                    self.matrices[sym] = DEFAULT_MATRICES[sym]
                else:
                    self.matrices[sym] = np.tanh(np.random.randn(n, n) * 0.35 + np.eye(n) * 0.75)

        self.op_fns = {}
        for op_name, expr in self.ir["operators"].items():
            self.op_fns[op_name] = self._make_op(expr)

        self.last_measures = self.eval_measures()
        self.last_action, self.last_scores = self.eval_policy()

    def _make_op(self, expr):
        def _fn(vec):
            env = {self.state_name: vec}
            env.update(self.matrices)
            return eval_expr(expr, env)
        return _fn

    def eval_measures(self):
        out = {}
        for m_name, m_expr in self.ir["measures"].items():
            env = {self.state_name: self.psi}
            env.update(self.op_fns)
            out[m_name] = round(float(eval_expr(m_expr, env)), 5)
        return out

    def eval_policy(self):
        env = {self.field_names[i]: float(self.psi[i]) for i in range(len(self.field_names))}
        scores = {}
        for act_name, sc_expr in self.ir["policy"]["scores"].items():
            scores[act_name] = float(eval_expr(sc_expr, env))
        chosen = max(scores, key=scores.get) if scores else "NONE"
        return chosen, scores

    def apply_sensory_deltas(self, rel_delta, id_score, tone, novelty_score):
        idx = {name: i for i, name in enumerate(self.field_names)}
        if "trust" in idx:
            self.psi[idx["trust"]] += rel_delta * 0.25 + id_score.get("bond_delta", 0.0)
        if "fear" in idx:
            self.psi[idx["fear"]] += (0.08 if tone in ("fear", "angry") else -0.02)
        if "loyalty" in idx:
            self.psi[idx["loyalty"]] += id_score.get("worth_delta", 0.0) * 0.5
        if "curiosity" in idx:
            self.psi[idx["curiosity"]] += (novelty_score - 0.3) * 0.15
        if "resentment" in idx:
            self.psi[idx["resentment"]] += (0.10 if tone == "angry" else -0.02)
        self.psi = np.clip(self.psi, -1.0, 1.0)

    def run_cycle(self):
        for lhs, rhs in self.ir["cycle"]:
            call_m = re.match(r"([A-Za-z0-9_]+)\((.+)\)", rhs)
            if call_m:
                fn_name = call_m.group(1)
                if fn_name in self.op_fns:
                    self.psi = self.op_fns[fn_name](self.psi)
                elif fn_name == self.ir["policy"]["name"]:
                    self.last_action, self.last_scores = self.eval_policy()
        self.last_measures = self.eval_measures()
        self.last_action, self.last_scores = self.eval_policy()
        return self.psi, self.last_measures, self.last_action, self.last_scores

    def step(self, rel_delta, id_score, tone, novelty_score):
        self.apply_sensory_deltas(rel_delta, id_score, tone, novelty_score)
        return self.run_cycle()

    def write_trace(self, cycle_id, affect_key, workspace):
        trace_file = f"{self.name.lower()}_trace.jsonl"
        p_round = [round(float(v), 4) for v in self.psi]
        record = {
            "cycle_id": cycle_id,
            "program": self.name,
            "seed": self.seed,
            "timestamp": time.time(),
            "state": dict(zip(self.field_names, p_round)),
            "measures": self.last_measures,
            "action": self.last_action,
            "policy_scores": {k: round(v, 4) for k, v in self.last_scores.items()},
            "affect": affect_key,
            "workspace": workspace
        }
        with open(trace_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        return trace_file


import sys, re, json, time
import numpy as np

DEFAULT_MATRICES = {
    "F": np.array([
        [0.85, -0.10,  0.15,  0.20, -0.05],
        [-0.10, 0.80, -0.05,  0.10,  0.15],
        [0.15, -0.05,  0.85,  0.10, -0.10],
        [0.25,  0.05,  0.10,  0.90, -0.05],
        [-0.05, 0.20, -0.15, -0.05,  0.75]
    ], dtype=float),
    "V": np.array([
        [0.80, -0.20,  0.25,  0.10, -0.15],
        [-0.15, 0.75, -0.10, -0.05,  0.25],
        [0.20, -0.10,  0.85,  0.15, -0.20],
        [0.10, -0.10,  0.15,  0.85,  0.10],
        [-0.20, 0.25, -0.10,  0.05,  0.80]
    ], dtype=float)
}

LEAKAGE_TOKENS = ("future", "oracle", "t+1", "lookahead")

def extract_block(text, header_pattern):
    m = re.search(header_pattern + r"\s*\{", text)
    if not m:
        return None
    start = m.end()
    depth = 1
    i = start
    while i != len(text) and depth != 0:
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    return text[start:i - 1].strip()

def parse_xc(source):
    clean = re.sub(r"//.*", "", source)
    hdr = re.search(r"xembra\s+([A-Za-z0-9_]+)(?:\s+version\s+([0-9.]+))?", clean)
    if not hdr:
        raise ValueError("Missing 'xembra <Name>' top-level declaration.")

    ir = {
        "name": hdr.group(1),
        "version": hdr.group(2) or "0.1",
        "seed": None,
        "state_name": "Psi",
        "state_fields": {},
        "memory": {},
        "operators": {},
        "measures": {},
        "actions": [],
        "policy": {"name": "SelectAction", "scores": {}, "select": "argmax"},
        "cycle": []
    }

    seed_m = re.search(r"\bseed\s*=\s*(\d+)", clean)
    if seed_m:
        ir["seed"] = int(seed_m.group(1))

    st_hdr = re.search(r"\bstate\s+([A-Za-z0-9_]+)", clean)
    if st_hdr:
        ir["state_name"] = st_hdr.group(1)
        st_body = extract_block(clean, r"\bstate\s+" + ir["state_name"])
        for line in st_body.splitlines():
            line = line.strip().rstrip(";")
            if not line:
                continue
            fm = re.match(r"([A-Za-z0-9_]+)\s*:\s*([A-Za-z0-9_]+)(?:\s*=\s*(.+))?", line)
            if fm:
                ir["state_fields"][fm.group(1)] = {
                    "type": fm.group(2),
                    "init": float(fm.group(3)) if fm.group(3) else 0.0
                }

    mem_m = re.search(r"\bmemory\s+([A-Za-z0-9_]+)", clean)
    if mem_m:
        mem_body = extract_block(clean, r"\bmemory\s+" + mem_m.group(1))
        for item in re.split(r"[;\n]", mem_body):
            if "=" in item:
                k, v = item.split("=", 1)
                ir["memory"][k.strip()] = float(v.strip())

    for op_m in re.finditer(r"\boperator\s+([A-Za-z0-9_]+)", clean):
        op_name = op_m.group(1)
        op_body = extract_block(clean, r"\boperator\s+" + op_name)
        map_m = re.search(r"\bmap\s*=\s*(.+)", op_body)
        if map_m:
            ir["operators"][op_name] = map_m.group(1).strip()

    for ms_m in re.finditer(r"\bmeasure\s+([A-Za-z0-9_]+)", clean):
        ms_name = ms_m.group(1)
        ms_body = extract_block(clean, r"\bmeasure\s+" + ms_name)
        val_m = re.search(r"\bvalue\s*=\s*(.+)", ms_body)
        if val_m:
            ir["measures"][ms_name] = val_m.group(1).strip()

    act_body = extract_block(clean, r"\bactions")
    if act_body:
        ir["actions"] = [tok for tok in act_body.split() if tok]

    pol_m = re.search(r"\bpolicy\s+([A-Za-z0-9_]+)", clean)
    if pol_m:
        ir["policy"]["name"] = pol_m.group(1)
        pol_body = extract_block(clean, r"\bpolicy\s+" + pol_m.group(1))
        for line in pol_body.splitlines():
            line = line.strip()
            sm = re.match(r"score\s+([A-Za-z0-9_]+)\s*=\s*(.+)", line)
            if sm:
                ir["policy"]["scores"][sm.group(1)] = sm.group(2).strip()

    cyc_body = extract_block(clean, r"\bcycle")
    if cyc_body:
        for line in cyc_body.splitlines():
            line = line.strip()
            if "<-" in line:
                lhs, rhs = line.split("<-", 1)
                ir["cycle"].append((lhs.strip(), rhs.strip()))

    return ir

def check_ir(ir, raw_source):
    errors = []
    if ir["seed"] is None:
        errors.append("Missing explicit 'seed = <int>' (required by XC deterministic semantics).")
    if not ir["state_fields"]:
        errors.append("State block has no typed fields.")
    if not ir["cycle"]:
        errors.append("Cycle block is empty.")
    low = raw_source.lower()
    for bad in LEAKAGE_TOKENS:
        if bad in low:
            errors.append(f"Leakage policy violation: forbidden token '{bad}' detected.")
    for lhs, rhs in ir["cycle"]:
        fn_m = re.match(r"([A-Za-z0-9_]+)\(", rhs)
        if fn_m:
            fn = fn_m.group(1)
            if fn not in ir["operators"] and fn != ir["policy"]["name"]:
                errors.append(f"Unknown operator or policy '{fn}' called in cycle.")
    return errors

def eval_expr(expr, env):
    safe_globals = {"__builtins__": {}, "tanh": np.tanh, "norm": np.linalg.norm, "abs": abs, "sin": np.sin, "cos": np.cos}
    return eval(expr, safe_globals, env)

def run_ir(ir, steps=5, trace_path=None):
    np.random.seed(ir["seed"] or 17701)
    field_names = list(ir["state_fields"].keys())
    psi = np.array([ir["state_fields"][k]["init"] for k in field_names], dtype=float)
    n = len(field_names)

    matrices = {}
    for op_name, expr in ir["operators"].items():
        mat_m = re.search(r"([A-Z])\s*@", expr)
        if mat_m:
            sym = mat_m.group(1)
            if sym in DEFAULT_MATRICES and DEFAULT_MATRICES[sym].shape == (n, n):
                matrices[sym] = DEFAULT_MATRICES[sym]
            else:
                matrices[sym] = np.tanh(np.random.randn(n, n) * 0.35 + np.eye(n) * 0.75)

    def make_op(expr):
        def _fn(vec):
            env = {ir["state_name"]: vec}
            env.update(matrices)
            return eval_expr(expr, env)
        return _fn

    op_fns = {name: make_op(expr) for name, expr in ir["operators"].items()}

    def eval_policy(vec):
        env = {field_names[i]: float(vec[i]) for i in range(n)}
        scores = {}
        for act_name, sc_expr in ir["policy"]["scores"].items():
            scores[act_name] = float(eval_expr(sc_expr, env))
        chosen = max(scores, key=scores.get) if scores else "NONE"
        return chosen, scores

    print(f"=== XC Runtime: {ir['name']} v{ir['version']} (seed={ir['seed']}) ===")
    print(f"Fields: {field_names}")

    for step in range(1, steps + 1):
        action = "NONE"
        scores = {}
        for lhs, rhs in ir["cycle"]:
            call_m = re.match(r"([A-Za-z0-9_]+)\((.+)\)", rhs)
            if call_m:
                fn_name = call_m.group(1)
                if fn_name in op_fns:
                    psi = op_fns[fn_name](psi)
                elif fn_name == ir["policy"]["name"]:
                    action, scores = eval_policy(psi)

        measures_out = {}
        for m_name, m_expr in ir["measures"].items():
            env = {ir["state_name"]: psi}
            env.update(op_fns)
            val = eval_expr(m_expr, env)
            measures_out[m_name] = round(float(val), 5)

        p_round = [round(float(v), 4) for v in psi]
        print(f"Step {step:02d} | {ir['state_name']}={p_round} | Measures={measures_out} | Action={action}")

        if trace_path:
            rec = {
                "step": step,
                "program": ir["name"],
                "seed": ir["seed"],
                "timestamp": time.time(),
                "state": dict(zip(field_names, p_round)),
                "measures": measures_out,
                "action": action,
                "policy_scores": {k: round(v, 4) for k, v in scores.items()}
            }
            with open(trace_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    if len(sys.argv) in (0, 1, 2):
        print("Usage: python xc_cli.py <check|run|trace> <file.xc> [steps]")
        sys.exit(0)
    cmd = sys.argv[1].lower()
    path = sys.argv[2]
    steps = int(sys.argv[3]) if len(sys.argv) in (4, 5) else 5

    src = open(path, "r", encoding="utf-8").read()
    ir = parse_xc(src)
    errs = check_ir(ir, src)

    if cmd == "check":
        if errs:
            print("XC CHECK FAILED:")
            for e in errs:
                print(" -", e)
            sys.exit(1)
        print(f"XC CHECK PASSED: {ir['name']} v{ir['version']} (seed={ir['seed']}, ops={list(ir['operators'].keys())}, actions={ir['actions']})")
    elif cmd == "run":
        if errs:
            print("Cannot run — static check failed:", errs)
            sys.exit(1)
        run_ir(ir, steps=steps)
    elif cmd == "trace":
        if errs:
            print("Cannot trace — static check failed:", errs)
            sys.exit(1)
        out_trace = path.replace(".xc", "_trace.jsonl")
        run_ir(ir, steps=steps, trace_path=out_trace)
        print(f"Trace written to {out_trace}")


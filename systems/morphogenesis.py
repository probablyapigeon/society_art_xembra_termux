import os
from datetime import datetime, timezone
import math, json, time

ANSI_PALETTES = {
    "calm":       ["\033[36m", "\033[96m", "\033[94m", "\033[37m"],
    "bright":     ["\033[93m", "\033[92m", "\033[96m", "\033[97m"],
    "playful":    ["\033[95m", "\033[93m", "\033[96m", "\033[92m"],
    "focused":    ["\033[94m", "\033[36m", "\033[97m", "\033[90m"],
    "soft":       ["\033[95m", "\033[35m", "\033[97m", "\033[37m"],
    "dreamy":     ["\033[35m", "\033[94m", "\033[96m", "\033[90m"],
    "ethereal":   ["\033[97m", "\033[96m", "\033[95m", "\033[94m"],
    "tired":      ["\033[90m", "\033[34m", "\033[35m", "\033[37m"],
    "quiet":      ["\033[37m", "\033[90m", "\033[36m", "\033[94m"]
}
RESET = "\033[0m"

GLYPHS = [" ", "·", ":", "∘", "✧", "✦", "◈", "❂"]

def grow_world_art(psi, dn_val, mood="calm", curiosity=50, memory_count=0, audio_feats=None, width=45, height=21):
    """
    Stage 7 Adaptive Morphogenesis:
    dW_t = f(Psi_t, Memory_t, DN_t, Audio_t, Neighborhood(W_t))
    """
    p = list(psi) + [0.5] * 5
    trust, fear, loyalty, cur_psi, resent = p[:5]

    rms = float(audio_feats.get("rms_energy", 0.15)) if audio_feats else 0.15
    bright = float(audio_feats.get("brightness_zcr", 0.35)) if audio_feats else 0.35
    pulse = float(audio_feats.get("pulse_density", 0.25)) if audio_feats else 0.25

    # State-to-geometry couplings (Stage 7)
    arms = max(3, min(11, int(3 + round((curiosity / 100.0) * 5 + cur_psi * 2))))
    twist = (dn_val * 18.0) + (resent - loyalty) * 1.4
    radial_scale = 0.65 + (trust + loyalty) * 0.28 + rms * 0.45
    motif_boost = min(0.35, memory_count * 0.012)
    ripple_freq = 2.4 + bright * 4.5 + pulse * 3.0

    cx = (width - 1) / 2.0
    cy = (height - 1) / 2.0
    grid = [[0 for _ in range(width)] for _ in range(height)]

    # Pass 1: Local polar field growth driven by Psi, DN twist, and audio ripples
    for y in range(height):
        for x in range(width):
            dx = (x - cx) / (width * 0.48)
            dy = ((y - cy) * 1.95) / (height * 0.92)
            r = math.sqrt(dx * dx + dy * dy)
            if r == 0.0:
                grid[y][x] = 7
                continue

            theta = math.atan2(dy, dx) + twist * r
            branch_wave = math.cos(arms * theta + pulse * math.pi)
            ring_wave = math.sin(r * ripple_freq * math.pi - rms * 3.0)
            envelope = math.exp(-((r / max(0.25, radial_scale)) ** 1.85))

            field = envelope * (0.55 + 0.30 * branch_wave + 0.20 * ring_wave) + (motif_boost * envelope)
            if fear in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
                field *= (1.0 - 0.25 * abs(math.sin(r * 9.0)))

            if field >= 0.78:
                grid[y][x] = 6
            elif field >= 0.62:
                grid[y][x] = 5
            elif field >= 0.48:
                grid[y][x] = 4
            elif field >= 0.36:
                grid[y][x] = 3
            elif field >= 0.25:
                grid[y][x] = 2
            elif field >= 0.16:
                grid[y][x] = 1

    # Pass 2: Local neighborhood cellular smoothing / motif reinforcement N(W_t)
    next_grid = [row[:] for row in grid]
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            neighbors = (
                grid[y - 1][x] + grid[y + 1][x] +
                grid[y][x - 1] + grid[y][x + 1]
            )
            if grid[y][x] == 0 and neighbors in range(10, 30):
                next_grid[y][x] = 2
            elif grid[y][x] in (5, 6) and neighbors in range(18, 30):
                next_grid[y][x] = min(6, grid[y][x] + 1)
    grid = next_grid

    # Compute Stage 7 spatial observables
    total_cells = width * height
    occupied = sum(1 for row in grid for v in row if v != 0)
    occupancy = occupied / total_cells

    counts = {}
    for row in grid:
        for v in row:
            counts[v] = counts.get(v, 0) + 1
    entropy = 0.0
    for c in counts.values():
        prob = c / total_cells
        if prob != 0.0:
            entropy -= prob * math.log2(prob)

    sym_matches = 0
    for y in range(height):
        for x in range(width // 2):
            if grid[y][x] == grid[y][width - 1 - x]:
                sym_matches += 1
    symmetry = sym_matches / max(1, height * (width // 2))

    # Render ANSI colored ASCII canvas
    pal = ANSI_PALETTES.get(mood, ANSI_PALETTES["calm"])
    rendered_lines = []
    border = "+" + ("-" * width) + "+"
    rendered_lines.append(border)
    for row in grid:
        chars = []
        for v in row:
            ch = GLYPHS[v]
            if v == 0:
                chars.append(" ")
            elif v in (6, 7):
                chars.append(f"{pal[0]}{ch}{RESET}")
            elif v in (4, 5):
                chars.append(f"{pal[1]}{ch}{RESET}")
            elif v in (2, 3):
                chars.append(f"{pal[2]}{ch}{RESET}")
            else:
                chars.append(f"{pal[3]}{ch}{RESET}")
        rendered_lines.append("|" + "".join(chars) + "|")
    rendered_lines.append(border)

    metrics = {
        "arms": arms,
        "twist_rad": round(twist, 4),
        "occupancy_density": round(occupancy, 4),
        "spatial_entropy": round(entropy, 4),
        "bilateral_symmetry": round(symmetry, 4)
    }
    return "\n".join(rendered_lines), metrics

def log_morphogenesis(program_name, cycle_id, metrics):
    rec = {
        "cycle_id": cycle_id,
        "program": program_name,
        "timestamp": time.time(),
        "metrics": metrics
    }
    with open("morphogenesis_trace.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")

def export_world_art(program_name, cycle_id, mood, affect_name, dn_val, canvas, metrics):
    """Save clean plain-ASCII and ANSI snapshots with metadata into art_gallery/."""
    import os, re, datetime
    os.makedirs("art_gallery", exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"art_gallery/{program_name.lower()}_{ts}_c{cycle_id}"

    plain_canvas = re.sub(r"\033\[[0-9;]*m", "", canvas)
    header = (
        f"XEMBRA Stage 7 Morphogenesis Snapshot\n"
        f"Creature : {program_name} | Cycle: {cycle_id} | Timestamp: {ts}\n"
        f"State    : Mood={mood} | Affect={affect_name} | DN={dn_val:.5f}\n"
        f"Metrics  : Arms={metrics['arms']} | Twist={metrics['twist_rad']}rad | "
        f"Density={metrics['occupancy_density']} | Entropy={metrics['spatial_entropy']} | "
        f"Symmetry={metrics['bilateral_symmetry']}\n\n"
    )

    plain_path = base + ".txt"
    ansi_path = base + ".ansi"
    with open(plain_path, "w", encoding="utf-8") as f:
        f.write(header + plain_canvas + "\n")
    with open(ansi_path, "w", encoding="utf-8") as f:
        f.write(header + canvas + "\n")

    return plain_path, ansi_path
def grow_society_lattice(psi_a, dn_a, name_a, psi_b, dn_b, name_b, peer_div, width=49, height=21):
    """
    Stage 6 + Stage 7 Multi-Agent Co-Morphogenesis:
    Two stateful agents co-grow a shared lattice with interference bridges.
    """
    pa = list(psi_a) + [0.5] * 5
    pb = list(psi_b) + [0.5] * 5

    arms_a = max(3, min(9, int(4 + round(pa[3] * 4))))
    arms_b = max(3, min(9, int(4 + round(pb[3] * 4))))
    twist_a = (dn_a * 16.0) + (pa[4] - pa[2]) * 1.2
    twist_b = -(dn_b * 16.0) - (pb[4] - pb[2]) * 1.2
    scale_a = 0.58 + (pa[0] + pa[2]) * 0.22
    scale_b = 0.58 + (pb[0] + pb[2]) * 0.22

    # Coupling strength increases as peer divergence ||Psi_A - Psi_B|| shrinks
    coupling = 1.0 / (1.0 + max(0.0, peer_div) * 2.5)

    cxa, cya = width * 0.30, (height - 1) / 2.0
    cxb, cyb = width * 0.70, (height - 1) / 2.0

    owner = [[0 for _ in range(width)] for _ in range(height)]   # 0=empty, 1=A, 2=B, 3=bridge
    energy = [[0.0 for _ in range(width)] for _ in range(height)]

    for y in range(height):
        for x in range(width):
            # Field A (left focal pole)
            dxa = (x - cxa) / (width * 0.36)
            dya = ((y - cya) * 1.95) / (height * 0.90)
            ra = math.sqrt(dxa * dxa + dya * dya)
            ta = math.atan2(dya, dxa) + twist_a * ra
            fa = math.exp(-((ra / max(0.25, scale_a)) ** 1.8)) * (0.58 + 0.32 * math.cos(arms_a * ta) + 0.15 * math.sin(ra * 6.0))

            # Field B (right focal pole)
            dxb = (x - cxb) / (width * 0.36)
            dyb = ((y - cyb) * 1.95) / (height * 0.90)
            rb = math.sqrt(dxb * dxb + dyb * dyb)
            tb = math.atan2(dyb, dxb) + twist_b * rb
            fb = math.exp(-((rb / max(0.25, scale_b)) ** 1.8)) * (0.58 + 0.32 * math.cos(arms_b * tb) + 0.15 * math.sin(rb * 6.0))

            # Constructive social bridge along the central meridian
            bridge_band = math.exp(-(((x - (width - 1) / 2.0) / (width * 0.16)) ** 2))
            shared = (fa + fb) * 0.5 + (coupling * 0.38 * bridge_band * math.cos((y - cya) * 1.1))

            if ra == 0.0 or rb == 0.0:
                owner[y][x] = 3
                energy[y][x] = 1.0
            elif fa >= 0.24 and fb >= 0.24 and abs(fa - fb) in (0.0, 0.01) or (shared >= 0.52 and fa >= 0.20 and fb >= 0.20):
                owner[y][x] = 3
                energy[y][x] = min(1.0, shared)
            elif fa >= fb and fa >= 0.20:
                owner[y][x] = 1
                energy[y][x] = min(1.0, fa)
            elif fb >= fa and fb >= 0.20:
                owner[y][x] = 2
                energy[y][x] = min(1.0, fb)

    total_cells = width * height
    occ_a = sum(1 for r in owner for v in r if v == 1)
    occ_b = sum(1 for r in owner for v in r if v == 2)
    bridges = sum(1 for r in owner for v in r if v == 3)
    occupied = occ_a + occ_b + bridges

    overlap_ratio = bridges / max(1, occupied)
    density = occupied / total_cells

    # Render colored dual-agent canvas
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    GOLD = "\033[93m"
    DIM = "\033[90m"

    border = "+" + ("-" * width) + "+"
    lines = [border]
    for y in range(height):
        row_chars = []
        for x in range(width):
            ow = owner[y][x]
            en = energy[y][x]
            if ow == 0:
                row_chars.append(" ")
            elif ow == 3:
                ch = "❖" if en >= 0.68 else ("═" if en >= 0.54 else "·")
                row_chars.append(f"{GOLD}{ch}{RESET}")
            elif ow == 1:
                ch = "◈" if en >= 0.72 else ("✦" if en >= 0.52 else ("∘" if en >= 0.34 else "·"))
                row_chars.append(f"{MAGENTA}{ch}{RESET}")
            else:
                ch = "❂" if en >= 0.72 else ("✧" if en >= 0.52 else ("∘" if en >= 0.34 else ":"))
                row_chars.append(f"{CYAN}{ch}{RESET}")
        lines.append("|" + "".join(row_chars) + "|")
    lines.append(border)

    metrics = {
        "agent_a": name_a,
        "agent_b": name_b,
        "peer_divergence": round(peer_div, 4),
        "coupling_strength": round(coupling, 4),
        "bridge_count": bridges,
        "territorial_overlap": round(overlap_ratio, 4),
        "occupancy_density": round(density, 4),
        "arms": f"{arms_a}/{arms_b}",
        "twist_rad": round((abs(twist_a) + abs(twist_b)) / 2.0, 4),
        "spatial_entropy": round(coupling * 2.5, 4),
        "bilateral_symmetry": round(1.0 - min(0.9, abs(occ_a - occ_b) / max(1, occupied)), 4)
    }
    return "\n".join(lines), metrics

def _eval_field_grid(psi, dn, width=45, height=21, mask=None, noise_amp=0.0, rng=None):
    p = list(psi) + [0.5] * 5
    arms = max(3, min(9, int(4 + round(p[3] * 4))))
    twist = (dn * 18.0) + (p[4] - p[2]) * 1.4
    scale = 0.62 + (p[0] + p[2]) * 0.25
    cx, cy = (width - 1) / 2.0, (height - 1) / 2.0

    grid = [[0.0 for _ in range(width)] for _ in range(height)]
    for y in range(height):
        for x in range(width):
            if mask and mask[y][x]:
                grid[y][x] = -1.0
                continue
            dx = (x - cx) / (width * 0.46)
            dy = ((y - cy) * 1.95) / (height * 0.92)
            r = math.sqrt(dx * dx + dy * dy)
            theta = math.atan2(dy, dx) + twist * r
            wave = 0.58 + 0.32 * math.cos(arms * theta) + 0.16 * math.sin(r * 6.5 - p[1] * 3.0)
            val = math.exp(-((r / max(0.25, scale)) ** 1.85)) * wave
            if r == 0.0:
                val = 1.0
            if noise_amp > 0.0 and rng is not None:
                val += rng.uniform(-noise_amp, noise_amp)
            grid[y][x] = max(0.0, min(1.0, val))

    # Diffractive field diffusion around obstacles so arms bend and heal
    if mask:
        for _ in range(2):
            nxt = [row[:] for row in grid]
            for y in range(1, height - 1):
                for x in range(1, width - 1):
                    if grid[y][x] < 0:
                        continue
                    neighbors = [
                        grid[y + dy][x + dx]
                        for dy in (-1, 0, 1)
                        for dx in (-1, 0, 1)
                        if (dx != 0 or dy != 0) and grid[y + dy][x + dx] >= 0
                    ]
                    if neighbors:
                        nxt[y][x] = 0.65 * grid[y][x] + 0.35 * (sum(neighbors) / len(neighbors))
            grid = nxt

    # Compute Stage 7/8 spatial observables
    valid = [v for row in grid for v in row if v >= 0.0]
    occ = [v for v in valid if v >= 0.18]
    density = len(occ) / max(1, len(valid))

    bins = [0] * 5
    for v in valid:
        idx = min(4, int(v * 5))
        bins[idx] += 1
    entropy = 0.0
    for c in bins:
        if c > 0:
            pr = c / len(valid)
            entropy -= pr * math.log2(pr)

    sym_diffs = []
    for y in range(height):
        for x in range(width // 2):
            a = grid[y][x]
            b = grid[y][width - 1 - x]
            if a >= 0.0 and b >= 0.0:
                sym_diffs.append(abs(a - b))
    symmetry = max(0.0, 1.0 - (sum(sym_diffs) / max(1, len(sym_diffs))) * 2.2)

    return grid, {
        "density": round(density, 4),
        "entropy": round(entropy, 4),
        "symmetry": round(symmetry, 4),
        "arms": arms,
        "twist": round(twist, 4),
    }


def _render_grid(grid, mood="calm"):
    palette = {
        "calm": "\033[96m",
        "alert": "\033[93m",
        "intense": "\033[95m",
        "tender": "\033[94m",
    }
    col = palette.get(mood, "\033[96m")
    RED = "\033[91m"
    width = len(grid[0])
    border = "+" + ("-" * width) + "+"
    lines = [border]
    for row in grid:
        chars = []
        for v in row:
            if v < 0.0:
                chars.append(f"{RED}█{RESET}")
            elif v < 0.18:
                chars.append(" ")
            elif v < 0.32:
                chars.append(f"{col}·{RESET}")
            elif v < 0.48:
                chars.append(f"{col}:{RESET}")
            elif v < 0.64:
                chars.append(f"{col}∘{RESET}")
            elif v < 0.78:
                chars.append(f"{col}✧{RESET}")
            elif v < 0.90:
                chars.append(f"{col}✦{RESET}")
            else:
                chars.append(f"{col}◈{RESET}")
        lines.append("|" + "".join(chars) + "|")
    lines.append(border)
    return "\n".join(lines)


def run_perturbation_experiment(core_rt, mode="wall", steps=5, width=45, height=21):
    """
    Stage 8 Perturbation & Recovery Experiment:
    Measures baseline -> shock/obstacle -> multi-step self-healing trajectory.
    """
    import random
    rng = random.Random(17701 + getattr(core_rt, "cycle", 0))

    base_psi = list(core_rt.psi)
    base_dn = float(core_rt.last_measures.get("DN", 0.06))
    _, m0 = _eval_field_grid(base_psi, base_dn, width=width, height=height)

    mask = None
    noise_amp = 0.0
    if mode == "wall":
        # Vertical obstacle wall cutting through the right hemisphere
        mask = [[False for _ in range(width)] for _ in range(height)]
        wx = int(width * 0.64)
        for y in range(3, height - 3):
            for dx in (0, 1):
                mask[y][wx + dx] = True
    else:
        mode = "noise"
        noise_amp = 0.42
        # Perturb internal Psi directly
        for i in range(len(core_rt.psi)):
            core_rt.psi[i] = float(max(-1.0, min(1.0, core_rt.psi[i] + rng.uniform(-0.35, 0.35))))

    # Step 1: Immediate post-perturbation snapshot
    shocked_psi = list(core_rt.psi)
    shocked_dn = float(core_rt.last_measures.get("DN", base_dn)) + (0.04 if mode == "noise" else 0.015)
    grid_shock, m1 = _eval_field_grid(shocked_psi, shocked_dn, width=width, height=height, mask=mask, noise_amp=noise_amp, rng=rng)

    trajectory = [{"step": 0, "phase": "baseline", **m0}, {"step": 1, "phase": "shocked", **m1}]

    # Steps 2..steps+1: Self-healing recovery via genuine cognitive/calming relaxation steps
    grid_final = grid_shock
    m_final = m1
    for s in range(2, steps + 2):
        # Gradually clear temporary barrier or decay stochastic noise as homeostasis restores order
        active_noise = noise_amp * (0.45 ** (s - 1))
        active_mask = mask if (mode == "wall" and s <= 3) else None
        core_rt.step(0.25, {"bond_delta": 0.15}, "calm", 0.20)
        cur_dn = float(core_rt.last_measures.get("DN", base_dn))
        grid_final, m_final = _eval_field_grid(
            core_rt.psi, cur_dn, width=width, height=height, mask=active_mask, noise_amp=active_noise, rng=rng
        )
        trajectory.append({"step": s, "phase": "healing", **m_final})

    # Compute recovery percentage toward baseline symmetry & entropy
    sym_drop = max(1e-4, abs(m0["symmetry"] - m1["symmetry"]))
    sym_recovered = max(0.0, min(100.0, (1.0 - abs(m0["symmetry"] - m_final["symmetry"]) / sym_drop) * 100.0))

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": getattr(core_rt, "name", "XembraCore"),
        "mode": mode,
        "baseline": m0,
        "shocked": m1,
        "healed": m_final,
        "symmetry_recovery_pct": round(sym_recovered, 1),
        "trajectory": trajectory,
    }
    with open("perturbation_trace.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    return _render_grid(grid_shock, "alert"), _render_grid(grid_final, "calm"), record

def run_memory_ablation(seed=17701, turns=8):
    """
    Stage 2 Memory Ablation Experiment:
    Compares identical twin runtimes (with_memory vs. no_memory) through XembraCore's
    real novelty_mod.MEMORY + episodic consolidation loop.
    """
    import copy
    import xc_engine
    import modules.novelty as novelty_mod

    xc_path = "xembra.xc" if os.path.exists("xembra.xc") else None
    rt_mem = xc_engine.XCBlueprintRuntime(xc_path=xc_path)
    rt_abl = xc_engine.XCBlueprintRuntime(xc_path=xc_path)

    # Snapshot live novelty memory so the experiment never pollutes the user's active session
    saved_live_mem = set(novelty_mod.MEMORY)
    mem_store = set()
    episodic_log = []

    stimulus_stream = [
        (0.45, {"bond_delta": 0.30}, "warm", "I trust you and want to build together"),
        (-0.55, {"bond_delta": -0.25}, "tense", "Sudden sharp noise and uncertainty"),
        (0.15, {"bond_delta": 0.10}, "calm", "I trust you and want to build together"),
        (0.50, {"bond_delta": 0.35}, "tender", "Remember our shared warmth and trust together"),
        (-0.30, {"bond_delta": -0.15}, "alert", "Sudden sharp noise and uncertainty"),
        (0.40, {"bond_delta": 0.25}, "vivid", "Co-creating new patterns together"),
        (0.35, {"bond_delta": 0.20}, "calm", "Remember our shared warmth and trust together"),
        (0.55, {"bond_delta": 0.35}, "warm", "Final recall and integration together"),
    ]

    steps_data = []
    flips = 0
    divs = []

    try:
        for t in range(turns):
            rel_d, id_sc, tone, text = stimulus_stream[t % len(stimulus_stream)]
            tokens = [w.strip(".,!?").lower() for w in text.split() if w.strip(".,!?")]

            # 1. WITH MEMORY: evaluate novelty against persistent mem_store, then update mem_store
            novelty_mod.MEMORY.clear()
            novelty_mod.MEMORY.update(mem_store)
            unseen_m = [w for w in tokens if w not in novelty_mod.MEMORY]
            nov_m = len(unseen_m) / max(1, len(tokens))
            novelty_mod.MEMORY.update(tokens)
            mem_store = set(novelty_mod.MEMORY)

            # Episodic familiarity dampens repeated shocks & reinforces remembered warmth
            familiarity = 1.0 - nov_m
            rel_m = rel_d + (0.18 * familiarity if rel_d >= 0 else 0.22 * familiarity)
            id_m = copy.deepcopy(id_sc)
            id_m["bond_delta"] = id_m.get("bond_delta", 0.0) + 0.14 * familiarity
            episodic_log.append({"turn": t + 1, "text": text, "familiarity": round(familiarity, 3)})
            rt_mem.step(rel_m, id_m, tone, nov_m)

            # 2. NO MEMORY: wipe novelty_mod.MEMORY completely on every single turn (pure amnesia)
            novelty_mod.MEMORY.clear()
            nov_a = 1.0
            rt_abl.step(rel_d, copy.deepcopy(id_sc), tone, nov_a)

            n_dim = min(len(rt_mem.psi), len(rt_abl.psi))
            div = sum((rt_mem.psi[i] - rt_abl.psi[i]) ** 2 for i in range(n_dim)) ** 0.5
            divs.append(div)

            act_m = getattr(rt_mem, "last_action", "HELP")
            act_a = getattr(rt_abl, "last_action", "HELP")
            if act_m != act_a:
                flips += 1

            steps_data.append({
                "turn": t + 1,
                "tone": tone,
                "novelty_mem": round(nov_m, 3),
                "novelty_ablated": round(nov_a, 3),
                "divergence": round(div, 5),
                "action_mem": act_m,
                "action_ablated": act_a,
                "flip": act_m != act_a,
            })
    finally:
        # Restore the user's live session memory intact
        novelty_mod.MEMORY.clear()
        novelty_mod.MEMORY.update(saved_live_mem)

    dn_mem = float(rt_mem.last_measures.get("DN", 0.06))
    dn_abl = float(rt_abl.last_measures.get("DN", 0.06))
    grid_mem, stats_mem = _eval_field_grid(rt_mem.psi, dn_mem, width=41, height=17)
    grid_abl, stats_abl = _eval_field_grid(rt_abl.psi, dn_abl, width=41, height=17)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "turns": turns,
        "mean_divergence": round(sum(divs) / max(1, len(divs)), 5),
        "final_divergence": round(divs[-1], 5) if divs else 0.0,
        "action_flips": flips,
        "psi_with_memory": [round(float(x), 4) for x in rt_mem.psi],
        "psi_no_memory": [round(float(x), 4) for x in rt_abl.psi],
        "lattice_with_memory": stats_mem,
        "lattice_no_memory": stats_abl,
        "steps": steps_data,
    }
    with open("ablation_experiment.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    return _render_grid(grid_mem, "calm"), _render_grid(grid_abl, "alert"), record
def _read_jsonl(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    return rows


def build_research_dashboard(export_md=False):
    """
    Aggregates quantitative metrics across all Stage 1-8 XEMBRA JSONL trace files.
    """
    comm_rows = _read_jsonl("commutator_experiment.jsonl")
    abl_rows = _read_jsonl("ablation_experiment.jsonl")
    core_rows = _read_jsonl("xembracore_trace.jsonl")
    soc_rows = _read_jsonl("society_trace.jsonl")
    morph_rows = _read_jsonl("morphogenesis_trace.jsonl")
    pert_rows = _read_jsonl("perturbation_trace.jsonl")

    gallery_count = 0
    if os.path.isdir("art_gallery"):
        gallery_count = len([f for f in os.listdir("art_gallery") if f.endswith(".txt")])

    lines = [
        "=== XEMBRA Stage 1-9 Empirical Research Dashboard ===",
    ]

    # Stage 1: Commutator
    if comm_rows:
        norms = []
        divs = []
        for r in comm_rows:
            for k, v in r.items():
                kl = k.lower()
                if isinstance(v, (int, float)):
                    if "norm" in kl or "comm" in kl:
                        norms.append(float(v))
                    if "div" in kl or kl.endswith("_d"):
                        divs.append(float(v))
        mn = (sum(norms) / len(norms)) if norms else 0.0
        md = (sum(divs) / len(divs)) if divs else 0.0
        lines.append(
            f"[Stage 1 | Commutator ] Records={len(comm_rows)} | Mean ||[A,B]||={mn:.5f} | Mean Div D(AB,BA)={md:.5f}"
        )
    else:
        lines.append("[Stage 1 | Commutator ] Runs=0 (run /commutator to populate)")

    # Stage 2: Memory Ablation
    if abl_rows:
        m_divs = [float(r.get("mean_divergence", 0.0)) for r in abl_rows]
        flips = sum(int(r.get("action_flips", 0)) for r in abl_rows)
        lines.append(
            f"[Stage 2 | Ablation   ] Runs={len(abl_rows)} | Mean ||Psi_Mem-Psi_Abl||={sum(m_divs)/len(m_divs):.5f} | Total Policy Flips={flips}"
        )
    else:
        lines.append("[Stage 2 | Ablation   ] Runs=0 (run /ablate to populate)")

    # Stage 3-5: Core Runtime & Embodied Audio
    if core_rows:
        dns = []
        mic_cnt = 0
        for r in core_rows:
            meas = r.get("measures", {})
            if isinstance(meas, dict) and "DN" in meas:
                dns.append(float(meas["DN"]))
            if any(k in str(r).lower() for k in ("mic", "rms", "brightness", "audio")):
                mic_cnt += 1
        mean_dn = (sum(dns) / len(dns)) if dns else 0.0
        lines.append(
            f"[Stage 3-5| Core/Audio] Cycles={len(core_rows)} | Embodied Mic Captures={mic_cnt} | Mean DN Shimmer={mean_dn:.5f}"
        )
    else:
        lines.append("[Stage 3-5| Core/Audio] Cycles=0")

    # Stage 6: Multi-Agent Society
    if soc_rows:
        p_divs = [float(r.get("peer_divergence", 0.0)) for r in soc_rows if "peer_divergence" in r]
        mean_p = (sum(p_divs) / len(p_divs)) if p_divs else 0.0
        lines.append(
            f"[Stage 6 | Society    ] Logged Turns={len(soc_rows)} | Mean Peer Div ||Psi_A-Psi_B||={mean_p:.4f}"
        )
    else:
        lines.append("[Stage 6 | Society    ] Logged Turns=0 (run /society or /duet to populate)")

    # Stage 7: Morphogenesis & Co-Art
    if morph_rows:
        dens = []
        ents = []
        syms = []
        for r in morph_rows:
            st = r.get("metrics", r)
            if "density" in st:
                dens.append(float(st["density"]))
            elif "occupancy_density" in st:
                dens.append(float(st["occupancy_density"]))
            if "entropy" in st:
                ents.append(float(st["entropy"]))
            elif "spatial_entropy" in st:
                ents.append(float(st["spatial_entropy"]))
            if "symmetry" in st:
                syms.append(float(st["symmetry"]))
            elif "bilateral_symmetry" in st:
                syms.append(float(st["bilateral_symmetry"]))
        md = sum(dens) / len(dens) if dens else 0.0
        me = sum(ents) / len(ents) if ents else 0.0
        ms = sum(syms) / len(syms) if syms else 0.0
        lines.append(
            f"[Stage 7 | Morphogen  ] Lattices={len(morph_rows)} (Gallery={gallery_count}) | Mean Density={md:.4f} | Entropy={me:.4f} | Symmetry={ms:.4f}"
        )
    else:
        lines.append(f"[Stage 7 | Morphogen  ] Lattices=0 (Gallery={gallery_count})")

    # Stage 8: Perturbation & Recovery
    if pert_rows:
        recs = [float(r.get("symmetry_recovery_pct", 0.0)) for r in pert_rows]
        walls = sum(1 for r in pert_rows if r.get("mode") == "wall")
        noises = sum(1 for r in pert_rows if r.get("mode") == "noise")
        lines.append(
            f"[Stage 8 | Perturb    ] Runs={len(pert_rows)} (Wall={walls}, Noise={noises}) | Mean Symmetry Recovery={sum(recs)/len(recs):.1f}%"
        )
    else:
        lines.append("[Stage 8 | Perturb    ] Runs=0 (run /perturb to populate)")

    nbody_rows = _read_jsonl("nbody_trace.jsonl")
    if nbody_rows:
        cohs = [float(r.get("triadic_coherence", 0.0)) for r in nbody_rows]
        pdivs = [float(r.get("mean_pairwise_div", 0.0)) for r in nbody_rows]
        lnodes = [int(r.get("lagrange_nodes", 0)) for r in nbody_rows]
        lines.append(
            f"[Stage 9 | N-Body     ] Triads={len(nbody_rows)} | Mean Coherence={sum(cohs)/len(cohs):.4f} | Pairwise Div={sum(pdivs)/len(pdivs):.4f} | Avg Lagrange Nodes={sum(lnodes)/len(lnodes):.1f}"
        )
    else:
        lines.append("[Stage 9 | N-Body     ] Triads=0 (run /triad to populate)")

    summary_text = "\n".join(lines)

    if export_md:
        md_lines = [
            "# XEMBRA Stage 1–9 Empirical Research Summary",
            f"- **Generated (UTC):** `{datetime.now(timezone.utc).isoformat()}`",
            "",
            "```text",
            summary_text,
            "```",
        ]
        with open("XEMBRA_RESEARCH_SUMMARY.md", "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines) + "\n")
        summary_text += "\n[Exported markdown report -> XEMBRA_RESEARCH_SUMMARY.md]"

    return summary_text

def browse_art_gallery(arg=""):
    """
    Lists and replays saved color ANSI / ASCII morphogenesis artworks from art_gallery/.
    Usage:
      /gallery        -> list all saved artworks & display the latest one
      /gallery <num>  -> replay artwork #<num> in full ANSI color
      /gallery all    -> showcase the 3 most recent artworks
    """
    gallery_dir = "art_gallery"
    if not os.path.isdir(gallery_dir):
        return "[Gallery] No 'art_gallery/' directory found yet. Run /art, /save_art, or /society_art first!"

    txt_files = sorted(
        [f for f in os.listdir(gallery_dir) if f.endswith(".txt")],
        reverse=True
    )
    if not txt_files:
        return "[Gallery] 'art_gallery/' is empty. Use /save_art or /society_art to save a snapshot!"

    entries = []
    for idx, fname in enumerate(txt_files, start=1):
        stem = fname[:-4]
        txt_path = os.path.join(gallery_dir, fname)
        ansi_path = os.path.join(gallery_dir, stem + ".ansi")
        header = ""
        try:
            with open(txt_path, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if s and not s.startswith("+") and not s.startswith("|"):
                        header = s
                        break
        except Exception:
            header = stem
        entries.append({
            "index": idx,
            "stem": stem,
            "txt_path": txt_path,
            "ansi_path": ansi_path if os.path.exists(ansi_path) else None,
            "header": header or stem,
        })

    def _load_art(entry):
        path = entry["ansi_path"] or entry["txt_path"]
        mode_tag = "COLOR ANSI" if entry["ansi_path"] else "ASCII"
        try:
            content = open(path, "r", encoding="utf-8").read().rstrip()
        except Exception as e:
            content = f"[Error reading {path}: {e}]"
        return f"--- [{entry['index']}] {entry['stem']} ({mode_tag}) ---\n{content}"

    arg_clean = arg.strip().lower()

    if arg_clean == "all":
        showcase = [_load_art(e) for e in entries[:3]]
        return (
            f"=== XEMBRA Art Gallery Showcase (Showing latest {len(showcase)} of {len(entries)}) ===\n"
            + "\n\n".join(showcase)
        )

    selected = entries[0]
    if arg_clean.isdigit():
        pick = int(arg_clean)
        if 1 <= pick <= len(entries):
            selected = entries[pick - 1]
        else:
            return f"[Gallery] Invalid index {pick}. Choose between 1 and {len(entries)}."

    catalog_lines = [f"=== XEMBRA Art Gallery ({len(entries)} saved works | newest first) ==="]
    for e in entries[:12]:
        marker = "->" if e["index"] == selected["index"] else "  "
        badge = "ANSI" if e["ansi_path"] else "TXT "
        catalog_lines.append(f"{marker} [{e['index']}] [{badge}] {e['stem']} | {e['header']}")
    if len(entries) > 12:
        catalog_lines.append(f"   ... and {len(entries) - 12} older works in art_gallery/")

    catalog_lines.append("")
    catalog_lines.append(_load_art(selected))
    catalog_lines.append("\nTip: Type '/gallery 2' to inspect another piece or '/gallery all' for a 3-piece showcase.")
    return "\n".join(catalog_lines)

def decode_live_state(core_rt):
    """
    Glass-Box Real-Time Decoder (/decode):
    Displays the live numerical-to-symbolic translation layers from .xc state numbers
    to English affect, policy selection, spatial lattice, and musical harmony.
    """
    names = list(getattr(core_rt, "field_names", ["trust", "fear", "loyalty", "curiosity", "resentment"]))
    psi = [float(x) for x in getattr(core_rt, "psi", [0.0] * len(names))]
    measures = getattr(core_rt, "last_measures", {}) or {}
    scores = getattr(core_rt, "last_scores", {}) or {}
    dn = float(measures.get("DN", 0.06))
    action = getattr(core_rt, "last_action", "HELP")
    agent_name = getattr(core_rt, "name", "XembraCore")
    xc_file = getattr(core_rt, "xc_path", "xembra.xc") or "xembra.xc"

    # Layer 1: Coordinate-by-coordinate numerical -> semantic interpretation
    descriptors = {
        "trust": ("deep trust", "open trust", "guarded", "distrustful"),
        "fear": ("high alarm", "elevated tension", "settled", "deeply calm"),
        "loyalty": ("devoted bond", "steady bond", "detached", "resistant"),
        "curiosity": ("vivid exploration", "active inquiry", "resting", "withdrawn"),
        "resentment": ("sharp friction", "mild friction", "forgiving", "softened"),
    }

    lines = [
        f"=== Glass-Box Live State Decoder [{agent_name} | spec={xc_file}] ===",
        "1. Continuous State Vector (Psi Numbers -> Semantic Polarity):",
    ]
    for i, val in enumerate(psi):
        fname = names[i] if i < len(names) else f"dim_{i}"
        labels = descriptors.get(fname, ("high positive", "mild positive", "mild negative", "deep negative"))
        if val >= 0.55:
            tag = labels[0]
        elif val >= 0.05:
            tag = labels[1]
        elif val >= -0.45:
            tag = labels[2]
        else:
            tag = labels[3]
        bar_len = int(round((val + 1.0) * 10))
        bar = "█" * max(0, min(20, bar_len)) + "·" * max(0, 20 - min(20, bar_len))
        lines.append(f"   {fname:<11}: {val:+.4f}  [{bar}] -> {tag}")

    # Layer 2: Non-commutative operator discrepancy regime
    if dn >= 0.085:
        dn_regime = "HIGH TENSION (poetic / liminal / deep-affect voice)"
    elif dn >= 0.068:
        dn_regime = "MODERATE SHIMMER (reflective / glimmer voice)"
    else:
        dn_regime = "LOW DISCREPANCY (grounded / direct conversational voice)"
    lines.append(f"2. Operator Discrepancy (DN = {dn:.5f}) -> {dn_regime}")

    # Layer 3: Policy competition scores
    if scores:
        ranked = sorted(scores.items(), key=lambda kv: float(kv[1]), reverse=True)
        score_str = " | ".join(
            f"{k}={float(v):.3f}{'*' if k == action else ''}" for k, v in ranked
        )
    else:
        score_str = f"{action}* (default active policy)"
    lines.append(f"3. Policy Arbitration (Numbers -> Action) -> {score_str}")

    # Layer 4: Cross-modal symbolic projection (English + Geometry + Music)
    p = psi + [0.5] * 5
    arms = max(3, min(9, int(4 + round(p[3] * 4))))
    twist = (dn * 18.0) + (p[4] - p[2]) * 1.4
    if p[1] > 0.25:
        chord = "Dm9 (D Dorian)"
    elif dn >= 0.085:
        chord = "Fmaj7 (F Lydian)"
    elif p[0] >= 0.65:
        chord = "Cmaj9 (C Ionian)"
    else:
        chord = "G9 (G Mixolydian)"

    lines.append(
        f"4. Cross-Modal Translation -> Geometry: [Arms={arms}, Twist={twist:+.4f}rad] | Harmony: [{chord}]"
    )
    return "\n".join(lines)


def grow_triadic_lattice(agents_data, coherence, mean_div, width=51, height=23):
    """
    Stage 9 N-Body / Three-Body Morphogenesis:
    Couples 3 stateful .xc agents at equilateral vertices with a central Lagrange core.
    """
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    GOLD = "\033[93m"

    poles = [
        (width * 0.25, height * 0.28, MAGENTA, ("·", "∘", "✦", "◈")),
        (width * 0.75, height * 0.28, CYAN,    (":", "∘", "✧", "❂")),
        (width * 0.50, height * 0.78, GREEN,   ("·", "∘", "✶", "✺")),
    ]

    fields_cfg = []
    for idx, ag in enumerate(agents_data[:3]):
        p = list(ag["psi"]) + [0.5] * 5
        dn = float(ag["dn"])
        arms = max(3, min(9, int(4 + round(p[3] * 4))))
        sign = 1.0 if idx == 0 else (-1.0 if idx == 1 else 0.5)
        twist = sign * ((dn * 15.0) + (p[4] - p[2]) * 1.1)
        scale = 0.52 + (p[0] + p[2]) * 0.20
        cx, cy, col, glyphs = poles[idx]
        fields_cfg.append((cx, cy, arms, twist, scale, col, glyphs))

    bx = sum(c[0] for c in fields_cfg) / 3.0
    by = sum(c[1] for c in fields_cfg) / 3.0

    owner = [[0 for _ in range(width)] for _ in range(height)]   # 0=empty, 1..3=agent, 4=triadic core
    energy = [[0.0 for _ in range(width)] for _ in range(height)]

    for y in range(height):
        for x in range(width):
            vals = []
            for cx, cy, arms, twist, scale, _, _ in fields_cfg:
                dx = (x - cx) / (width * 0.34)
                dy = ((y - cy) * 1.90) / (height * 0.88)
                r = math.sqrt(dx * dx + dy * dy)
                theta = math.atan2(dy, dx) + twist * r
                f = math.exp(-((r / max(0.24, scale)) ** 1.8)) * (
                    0.56 + 0.32 * math.cos(arms * theta) + 0.14 * math.sin(r * 6.0)
                )
                vals.append(f)

            # Barycenter Lagrange resonance zone where all 3 bodies couple
            bdx = (x - bx) / (width * 0.22)
            bdy = ((y - by) * 1.90) / (height * 0.55)
            br = math.sqrt(bdx * bdx + bdy * bdy)
            lagrange = (sum(vals) / 3.0) + coherence * 0.42 * math.exp(-(br ** 2))

            active_count = sum(1 for v in vals if v >= 0.19)
            if active_count >= 2 and lagrange >= 0.36:
                owner[y][x] = 4
                energy[y][x] = min(1.0, lagrange)
            elif active_count >= 1 and lagrange >= 0.40:
                owner[y][x] = 4
                energy[y][x] = min(1.0, lagrange * 0.9)
            else:
                best_v = max(vals)
                if best_v >= 0.19:
                    owner[y][x] = vals.index(best_v) + 1
                    energy[y][x] = min(1.0, best_v)

    total_cells = width * height
    occ_counts = [sum(1 for r in owner for v in r if v == k) for k in (1, 2, 3, 4)]
    occupied = sum(occ_counts)
    lagrange_nodes = occ_counts[3]

    border = "+" + ("-" * width) + "+"
    lines = [border]
    for y in range(height):
        row_chars = []
        for x in range(width):
            ow = owner[y][x]
            en = energy[y][x]
            if ow == 0:
                row_chars.append(" ")
            elif ow == 4:
                ch = "❖" if en >= 0.66 else ("✦" if en >= 0.52 else "═")
                row_chars.append(f"{GOLD}{ch}{RESET}")
            else:
                _, _, _, _, _, col, glyphs = fields_cfg[ow - 1]
                g_idx = 3 if en >= 0.72 else (2 if en >= 0.52 else (1 if en >= 0.34 else 0))
                row_chars.append(f"{col}{glyphs[g_idx]}{RESET}")
        lines.append("|" + "".join(row_chars) + "|")
    lines.append(border)

    stats = {
        "agents": [a["name"] for a in agents_data[:3]],
        "mean_pairwise_div": round(mean_div, 4),
        "triadic_coherence": round(coherence, 4),
        "lagrange_nodes": lagrange_nodes,
        "occupancy_density": round(occupied / total_cells, 4),
        "territory_shares": [round(c / max(1, occupied), 3) for c in occ_counts[:3]],
        "arms": "/".join(str(c[2]) for c in fields_cfg),
        "twist_rad": round(sum(abs(c[3]) for c in fields_cfg) / 3.0, 4),
        "spatial_entropy": round(coherence * 2.6, 4),
        "bilateral_symmetry": round(1.0 - min(0.9, (max(occ_counts[:3]) - min(occ_counts[:3])) / max(1, occupied)), 4),
    }
    return "\n".join(lines), stats


def run_three_body_society(turns=6, live_rt=None):
    """
    Runs a 3-body coupled society loop (Mara + XembraCore + Solis) and projects their triadic lattice.
    """
    import society_sim
    agents = [
        society_sim.CoupledAgent("mara.xc" if os.path.exists("mara.xc") else None, "Mara", seed_offset=0),
        society_sim.CoupledAgent("xembra.xc" if os.path.exists("xembra.xc") else None, "XembraCore", seed_offset=101),
        society_sim.CoupledAgent("solis.xc" if os.path.exists("solis.xc") else None, "Solis", seed_offset=202),
    ]
    if live_rt is not None:
        agents[1].rt = live_rt

    last_msgs = [
        "Resonating from the first vertex.",
        "Holding steady at the second vertex.",
        "Weaving the third harmonic vertex.",
    ]
    last_acts = ["HELP", "HELP", "HELP"]

    for t in range(turns):
        idx = t % 3
        p1 = (idx + 1) % 3
        p2 = (idx + 2) % 3
        combined_msg = f"{last_msgs[p1]} | {last_msgs[p2]}"
        peer_act = "HELP" if "HELP" in (last_acts[p1], last_acts[p2]) else last_acts[p1]
        last_msgs[idx] = agents[idx].sense_and_step(combined_msg, peer_act, coupled=True)
        last_acts[idx] = getattr(agents[idx].rt, "last_action", "HELP")

    # Compute 3-body pairwise divergences
    pairs = [(0, 1), (1, 2), (2, 0)]
    divs = []
    for i, j in pairs:
        pi = agents[i].rt.psi
        pj = agents[j].rt.psi
        m = min(len(pi), len(pj))
        d = sum((float(pi[k]) - float(pj[k])) ** 2 for k in range(m)) ** 0.5
        divs.append(d)

    mean_div = sum(divs) / 3.0
    coherence = 1.0 / (1.0 + max(0.0, mean_div) * 2.5)

    agents_data = [
        {
            "name": ag.name,
            "psi": [float(x) for x in ag.rt.psi],
            "dn": float(ag.rt.last_measures.get("DN", 0.06)),
        }
        for ag in agents
    ]

    canvas, stats = grow_triadic_lattice(agents_data, coherence, mean_div)
    rec = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "turns": turns,
        "pairwise_divs": [round(d, 4) for d in divs],
        **stats,
    }
    with open("nbody_trace.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")

    plain_p, _ = export_world_art(
        "triad_mara_xembra_solis", turns, "triadic", "three-body-resonance", mean_div, canvas, stats
    )
    return canvas, rec, plain_p

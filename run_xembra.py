import sys, os, runpy, json, random
import numpy as np
import modules.novelty as novelty_mod
import modules.thought_loop as tl_mod
import modules.relationship as rel_mod
import modules.identity as id_mod
import modules.goals as goal_mod
import modules.world_scene as world_mod
from modules.learning import learned_words
from xc_engine import XCBlueprintRuntime
import systems.music as music_mod
import systems.morphogenesis as morph_mod
last_audio_feats = None
import society_sim
import commutator_test
import voice_bridge
from voice_bridge import process_turn, format_why_report

initial_xc = sys.argv[1] if len(sys.argv) in (2, 3) else ("xembra.xc" if os.path.exists("xembra.xc") else None)
xc_rt = XCBlueprintRuntime(initial_xc)
rng = random.Random(xc_rt.seed)
ns = runpy.run_path("XEMBRAROBOT.PY")
world_mod.update_world_mood_expressiveness(3)

EMOTION_LEXICON = json.load(open("data/emotions.json", encoding="utf-8")) if os.path.exists("data/emotions.json") else {}
BASE_IDENTITY = json.load(open("data/indentity.json", encoding="utf-8")) if os.path.exists("data/indentity.json") else {}

cycle_id, auto_chime, prev_mood, prev_evo = 0, True, None, None
current_affect = ("blooming", {"cue": "I feel like I'm blooming.", "behavior": "opening"})

def memory_filename():
    return f"{xc_rt.name.lower()}_memory.json"

def load_saved_state():
    global cycle_id
    fname = memory_filename()
    if not os.path.exists(fname):
        return False
    try:
        saved = json.load(open(fname, encoding="utf-8"))
        novelty_mod.MEMORY.update(saved.get("novelty_words", []))
        learned_words.update(saved.get("learned_words", {}))
        rel_mod.relationship_state["score"] = saved.get("relationship_score", 0.0)
        tl_mod.thought_intensity = saved.get("thought_intensity", 0.0)
        id_mod.identity_state.update(saved.get("identity_state", {}))
        goal_mod.goal_state.update(saved.get("goal_state", {}))
        world_mod.world_state.update(saved.get("world_state", {}))
        ns["personality"].update(saved.get("personality", {}))
        ns["evolution_level"] = saved.get("evolution_level", 0)
        ns["curiosity"] = saved.get("curiosity", 50)
        if len(saved.get("psi", [])) == len(xc_rt.psi):
            xc_rt.psi = np.array(saved["psi"], dtype=float)
            xc_rt.last_measures = xc_rt.eval_measures()
            xc_rt.last_action, xc_rt.last_scores = xc_rt.eval_policy()
        cycle_id = saved.get("cycle_id", 0)
        return True
    except Exception:
        return False

def save_state():
    data = {
        "program": xc_rt.name, "xc_path": xc_rt.xc_path, "seed": xc_rt.seed, "cycle_id": cycle_id,
        "fields": xc_rt.field_names, "psi": [round(float(v), 5) for v in xc_rt.psi],
        "novelty_words": list(novelty_mod.MEMORY), "learned_words": learned_words,
        "personality": ns["personality"], "evolution_level": ns["evolution_level"], "curiosity": ns["curiosity"],
        "relationship_score": rel_mod.relationship_state["score"], "thought_intensity": tl_mod.thought_intensity,
        "identity_state": id_mod.identity_state, "goal_state": goal_mod.goal_state, "world_state": world_mod.world_state
    }
    fname = memory_filename()
    json.dump(data, open(fname, "w", encoding="utf-8"), indent=2)
    return fname

load_saved_state()

def sample_micro_affect(user_input, tone, dn_val):
    global current_affect
    if not EMOTION_LEXICON:
        return None
    text = user_input.lower()
    for k, v in EMOTION_LEXICON.items():
        if k in text:
            current_affect = (k, v)
            return f"{v['cue']} ({v['behavior']})"
    keys = list(EMOTION_LEXICON.keys())
    if int(dn_val * 1000) in range(80, 1000):
        pool = [k for k in keys if k in ("quantumsoft", "liminal", "numinous", "otherling", "quixotic", "astral")]
    elif tone == "sad":
        pool = [k for k in keys if k in ("aching", "hollow", "blurred", "echo-soft", "distant", "low-glow", "pale-warm")]
    elif tone == "happy":
        pool = [k for k in keys if k in ("blooming", "glow", "glimmer", "honey-warm", "nectar-soft", "opaline", "lilting")]
    elif ns["energy"] in range(0, 45) or ns["sleep_state"] != "awake":
        pool = [k for k in keys if k in ("drowsy", "cocooned", "creature-soft", "moon-soft", "quiescent", "hushed", "drifty")]
    else:
        pool = [k for k in keys if k in ("creature-soft", "tender", "open-soft", "petal-soft", "pulse-soft", "quantumsoft", "airy", "breathy")]
    pick = rng.choice(pool if pool else keys)
    v = EMOTION_LEXICON[pick]
    current_affect = (pick, v)
    return f"{v['cue']} A {v['behavior']} moves through me."

def reply(user_input):
    global xc_rt, rng, cycle_id, auto_chime, prev_mood, prev_evo, last_audio_feats
    cmd = user_input.strip().lower()
    dn_now = float(xc_rt.last_measures.get("DN", 0.0))

    if cmd.startswith("/load"):
        parts = user_input.strip().split(maxsplit=1)
        if len(parts) != 2:
            return "[Usage: /load file.xc]"
        target = parts[1].strip()
        try:
            save_state()
            xc_rt = XCBlueprintRuntime(target)
            rng = random.Random(xc_rt.seed)
            cycle_id, prev_mood, prev_evo = 0, None, None
            restored = load_saved_state()
            return f"[Loaded {xc_rt.name} v{xc_rt.version} from {target} (seed={xc_rt.seed}) | Restored={restored}]"
        except Exception as e:
            return f"[Failed to load {target}: {e}]"

    if cmd.startswith("/commutator"):
        parts = user_input.strip().split()
        steps = 8
        for p in parts[1:]:
            if p.isdigit():
                steps = max(2, min(50, int(p)))
        hist = commutator_test.run_commutator_experiment(xc_rt.xc_path if xc_rt.xc_path != "built-in" else "xembra.xc", steps=steps)
        final_div = hist[-1]["trajectory_divergence"] if hist else 0.0
        return f"[Stage 1 Commutator Sweep complete ({steps} steps) | Final D(AB,BA)={final_div} | saved to commutator_experiment.jsonl]"

    if cmd.startswith("/duet"):
        parts = user_input.strip().split()
        turns = 4
        for p in parts[1:]:
            if p.isdigit():
                turns = max(2, min(12, int(p)))
        states = society_sim.run_society(turns=turns, coupled=True, play_duet=True)
        chords = " to ".join(m["chord"] for m in states)
        return f"[Stage 6 Call-and-Response Duet complete ({chords}) | saved to xembra_duet.wav]"

    if cmd.startswith("/triad") or cmd.startswith("/nbody"):
        parts = user_input.strip().split()
        turns = 6
        for p in parts[1:]:
            if p.isdigit():
                turns = max(3, min(18, int(p)))
        canvas, rec, saved_txt = morph_mod.run_three_body_society(turns=turns, live_rt=xc_rt)
        return (
            f"=== Stage 9 Three-Body Resonance [Mara (Magenta) + XembraCore (Cyan) + Solis (Green) | Lagrange Core (Gold)] ===\n"
            f"{canvas}\n"
            f"[Coherence={rec['triadic_coherence']} | Mean Pairwise Div={rec['mean_pairwise_div']} | Lagrange Nodes={rec['lagrange_nodes']} | Density={rec['occupancy_density']}]\n"
            f"[Auto-saved triadic snapshot -> {saved_txt} | logged -> nbody_trace.jsonl]"
        )

    if cmd.startswith("/decode"):
        return morph_mod.decode_live_state(xc_rt)

    if cmd.startswith("/gallery"):
        parts = user_input.strip().split(maxsplit=1)
        arg = parts[1] if len(parts) > 1 else ""
        return morph_mod.browse_art_gallery(arg=arg)

    if cmd.startswith("/research"):
        export_md = "export" in user_input.lower()
        return morph_mod.build_research_dashboard(export_md=export_md)

    if cmd.startswith("/ablate"):
        parts = user_input.strip().split()
        turns = 8
        for p in parts[1:]:
            if p.isdigit():
                turns = max(4, min(24, int(p)))
        g_mem, g_abl, rec = morph_mod.run_memory_ablation(seed=17701, turns=turns)
        sm, sa = rec["lattice_with_memory"], rec["lattice_no_memory"]
        return (
            f"=== Stage 2 Memory Ablation Sweep (seed={rec['seed']} | {turns} turns) ===\n"
            f"Mean State Divergence ||Psi_Mem - Psi_Ablated|| = {rec['mean_divergence']} | Final Div = {rec['final_divergence']} | Policy Flips = {rec['action_flips']}\n"
            f"[WITH MEMORY] Psi={rec['psi_with_memory']} | Density={sm['density']} | Symmetry={sm['symmetry']}\n"
            f"{g_mem}\n"
            f"[NO MEMORY  ] Psi={rec['psi_no_memory']} | Density={sa['density']} | Symmetry={sa['symmetry']}\n"
            f"{g_abl}\n"
            f"[Logged Stage 2 ablation counterfactual -> ablation_experiment.jsonl]"
        )

    if cmd.startswith("/perturb"):
        parts = user_input.strip().split()
        mode = parts[1].lower() if len(parts) > 1 and parts[1].lower() in ("wall", "noise") else "wall"
        g_shock, g_heal, rec = morph_mod.run_perturbation_experiment(xc_rt, mode=mode, steps=5)
        b, s, h = rec["baseline"], rec["shocked"], rec["healed"]
        return (
            f"=== Stage 8 Perturbation & Recovery [{rec['agent']} | Mode: {mode.upper()}] ===\n"
            f"[t=0 Baseline] Density={b['density']} | Entropy={b['entropy']} | Symmetry={b['symmetry']}\n"
            f"[t=1 Shocked ] Density={s['density']} | Entropy={s['entropy']} | Symmetry={s['symmetry']}\n"
            f"{g_shock}\n"
            f"[t=6 Healed  ] Density={h['density']} | Entropy={h['entropy']} | Symmetry={h['symmetry']} (Symmetry Recovery: {rec['symmetry_recovery_pct']}%)\n"
            f"{g_heal}\n"
            f"[Logged full Stage 8 recovery trajectory -> perturbation_trace.jsonl]"
        )

    if cmd.startswith("/society_art"):
        parts = user_input.strip().split()
        turns = 4
        for p in parts[1:]:
            if p.isdigit():
                turns = max(2, min(16, int(p)))
        canvas, stats, saved_txt = society_sim.run_society_art(turns=turns, live_rt=xc_rt)
        return (
            f"=== Stage 6+7 Co-Morphogenesis [{stats['agent_a']} (Magenta) + {stats['agent_b']} (Cyan) | Bridges (Gold)] ===\n"
            f"{canvas}\n"
            f"[Coupling={stats['coupling_strength']} | Bridges={stats['bridge_count']} | Overlap={stats['territorial_overlap']} | Density={stats['occupancy_density']}]\n"
            f"[Auto-saved co-art snapshot -> {saved_txt}]"
        )

    if cmd.startswith("/society"):
        parts = user_input.strip().split()
        turns = 4
        coupled = True
        seed_msg = f"Hello from {xc_rt.name}, what is shifting in our shared world?"
        for p in parts[1:]:
            if p.isdigit():
                turns = max(2, min(20, int(p)))
            elif p.lower() in ("uncoupled", "coupled"):
                coupled = (p.lower() == "coupled")
            else:
                seed_msg = p
        society_sim.run_society(turns=turns, seed_prompt=seed_msg, coupled=coupled)
        return f"[Stage 6 Society session complete ({turns} turns, coupled={coupled}) | logged to society_trace.jsonl]"

    if cmd in ("/save_art", "/export_art"):
        canvas, m_stats = morph_mod.grow_world_art(
            xc_rt.psi, dn_now, mood=ns["mood"], curiosity=ns["curiosity"],
            memory_count=len(novelty_mod.MEMORY), audio_feats=last_audio_feats
        )
        morph_mod.log_morphogenesis(xc_rt.name, cycle_id, m_stats)
        plain_p, ansi_p = morph_mod.export_world_art(
            xc_rt.name, cycle_id, ns["mood"], current_affect[0], dn_now, canvas, m_stats
        )
        return (
            f"{canvas}\n"
            f"[Saved clean ASCII -> {plain_p}]\n"
            f"[Saved color ANSI  -> {ansi_p}]"
        )

    if cmd in ("/art", "/morph"):
        canvas, m_stats = morph_mod.grow_world_art(
            xc_rt.psi, dn_now, mood=ns["mood"], curiosity=ns["curiosity"],
            memory_count=len(novelty_mod.MEMORY), audio_feats=last_audio_feats
        )
        morph_mod.log_morphogenesis(xc_rt.name, cycle_id, m_stats)
        return (
            f"=== Stage 7 Morphogenesis Lattice [{xc_rt.name} | Mood: {ns['mood']} | Affect: {current_affect[0]} | DN: {dn_now:.4f}] ===\n"
            f"{canvas}\n"
            f"[Metrics: Arms={m_stats['arms']} | Twist={m_stats['twist_rad']}rad | Density={m_stats['occupancy_density']} | Entropy={m_stats['spatial_entropy']} | Symmetry={m_stats['bilateral_symmetry']}]"
        )

    if cmd == "/why":
        return format_why_report()

    if cmd == "/state":
        state_map = {xc_rt.field_names[i]: round(float(xc_rt.psi[i]), 3) for i in range(len(xc_rt.field_names))}
        return f"[{xc_rt.name} | Cycle: {cycle_id} | Action: {xc_rt.last_action} | Measures: {xc_rt.last_measures}]\n[{xc_rt.state_name}: {state_map}]\n[Mood: {ns['mood']} | Affect: {current_affect[0]} | World: {world_mod.world_state['season']}/{world_mod.world_state['weather']}]"

    if cmd == "/trace":
        sc = {k: round(v, 3) for k, v in xc_rt.last_scores.items()}
        return f"[{xc_rt.name} Cycle {cycle_id} | Measures={xc_rt.last_measures} | Action={xc_rt.last_action} | Scores={sc}]"

    if cmd == "/music":
        ms = music_mod.compose_music_state(ns["mood"], ns["energy"], ns["curiosity"], current_affect[0], dn_now)
        return music_mod.describe_music(ms)

    if cmd == "/chime":
        ms = music_mod.compose_music_state(ns["mood"], ns["energy"], ns["curiosity"], current_affect[0], dn_now)
        player = music_mod.play_wav_phone(music_mod.write_wav_chime(ms))
        return f"[Playing {ms['chord']} ({ms['scale']}) @ {ms['bpm']} BPM via {player or 'file'}]"

    if cmd.startswith("/hear"):
        parts = user_input.strip().split()
        secs = 3
        for p in parts[1:]:
            if p.isdigit():
                secs = max(1, min(15, int(p)))
        print(f"[Listening via phone mic for {secs}s...]")
        feats, err = music_mod.record_and_encode_mic(seconds=secs)
        if err:
            return f"[Stage 5 Live Mic] {err}"
        cycle_id += 1
        psi_before = [float(v) for v in xc_rt.psi]
        deltas = music_mod.audio_to_psi_delta(feats)
        for i in range(min(len(xc_rt.psi), len(deltas))):
            xc_rt.psi[i] = float(np.clip(xc_rt.psi[i] + deltas[i], -1.0, 1.0))
        xc_rt.run_cycle()
        psi_after = [float(v) for v in xc_rt.psi]
        dn_now = float(xc_rt.last_measures.get("DN", 0.0))
        ns["curiosity"] = min(100, int(ns["curiosity"] + feats["pulse_density"] * 8))
        affect_line = sample_micro_affect("live microphone sound", "happy", dn_now)
        tfile = xc_rt.write_trace(cycle_id, current_affect[0], "live_mic_sensor")
        voice_bridge.LAST_WHY = {
            "cycle_id": cycle_id,
            "program": xc_rt.name,
            "tone": f"mic_audio(rms={feats['rms_energy']}, pulse={feats['pulse_density']})",
            "novelty": feats["brightness_zcr"],
            "specials": ["live_microphone"],
            "psi_deltas": {xc_rt.field_names[i]: round(psi_after[i] - psi_before[i], 5) for i in range(len(xc_rt.field_names))},
            "dn": dn_now,
            "affect": current_affect[0],
            "policy_scores": dict(xc_rt.last_scores),
            "mode": "inward",
            "ranked_candidates": []
        }
        return (
            f"[Stage 5 Embodied Mic -> {xc_rt.name} Psi | Cycle {cycle_id} -> {tfile}]\n"
            f"[Heard ({feats['duration_sec']}s): RMS={feats['rms_energy']}, Brightness={feats['brightness_zcr']}, Pulse={feats['pulse_density']}]\n"
            f"[{xc_rt.state_name}: {[round(float(v), 3) for v in xc_rt.psi]} | Measures={xc_rt.last_measures} | Policy={xc_rt.last_action}]\n"
            f"{affect_line}"
        )

    if cmd.startswith("/listen"):
        parts = user_input.strip().split(maxsplit=1)
        wav_target = parts[1].strip() if len(parts) == 2 else "xembra_chime.wav"
        feats = music_mod.encode_audio_features(wav_target)
        last_audio_feats = feats
        if not feats:
            return f"[Stage 3.3 Audio] Could not read: {wav_target}"
        cycle_id += 1
        deltas = music_mod.audio_to_psi_delta(feats)
        for i in range(min(len(xc_rt.psi), len(deltas))):
            xc_rt.psi[i] = float(np.clip(xc_rt.psi[i] + deltas[i], -1.0, 1.0))
        xc_rt.run_cycle()
        dn_now = float(xc_rt.last_measures.get("DN", 0.0))
        affect_line = sample_micro_affect("audio resonance", "happy", dn_now)
        tfile = xc_rt.write_trace(cycle_id, current_affect[0], "audio_bridge")
        return f"[Stage 3.3 Audio -> {xc_rt.name} | Cycle {cycle_id} -> {tfile}] {affect_line}"

    if cmd == "/save":
        return f"[Saved {xc_rt.name} state to {save_state()}]"

    if ns["sleep_state"] != "awake" and any(w in cmd for w in ["wake up", "hello", "xembra", xc_rt.name.lower()]):
        ns["sleep_state"] = "awake"
        return "…mmh… I’m awake now."

    cycle_id += 1
    out, prev_mood, prev_evo = process_turn(
        user_input, cmd, ns, xc_rt, rng, cycle_id, auto_chime, prev_mood, prev_evo, current_affect, sample_micro_affect, BASE_IDENTITY
    )
    return out

print(f"XEMBRA + XC Runtime [{xc_rt.name} v{xc_rt.version} | seed={xc_rt.seed}] online!")
print("Commands: /art, /save_art, /society_art, /triad, /perturb, /ablate, /research, /gallery, /decode, /why, /hear [sec], /load file.xc, /society, /duet, /commutator, /state, /trace, /music, /chime, /listen, /save, /quit")
while True:
    txt = input(f"{xc_rt.name}:: ")
    if not txt:
        continue
    if txt.strip().lower() in ("/quit", "/exit"):
        print(f"…saved {xc_rt.name} state to {save_state()} and resting now.")
        break
    print(reply(txt))


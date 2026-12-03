import random
from modules.priorities import add_candidate
from modules.scene import render_scene
from modules.translator import translator_state
import modules.novelty as novelty_mod
import modules.thought_loop as tl_mod
import modules.relationship as rel_mod
import modules.identity as id_mod
import modules.goals as goal_mod
import modules.world_scene as world_mod
import systems.music as music_mod

INWARD_CUES = (
    "how are you", "how ya", "feel", "feeling", "think", "thinkin",
    "inside", "in there", "look like", "going on", "mind", "mood",
    "dream", "world", "who are you", "music", "song", "chord", "sound", "melody", "tempo"
)
CONTINUE_CUES = ("what else", "yeah?", "more", "go on", "and?", "keep going")

LAST_WHY = {}

def format_why_report():
    if not LAST_WHY:
        return "[/why] Say something to me first so I can trace my last turn!"

    w = LAST_WHY
    lines = [f"=== Why I Responded That Way (Cycle {w['cycle_id']} | {w['program']}) ==="]

    # 1. Input triggers & tone
    lines.append(f"1. Input Signals: detected tone='{w['tone']}', novelty={w['novelty']:.2f}, special_triggers={w['specials'] or 'none'}.")

    # 2. Psi shifts
    deltas = w["psi_deltas"]
    biggest_trait = max(deltas, key=lambda k: abs(deltas[k]))
    biggest_val = deltas[biggest_trait]
    direction = "rose" if biggest_val >= 0 else "dropped"
    delta_str = ", ".join(f"{k}: {v:+.4f}" for k, v in deltas.items())
    lines.append(f"2. State Shift (Psi): my biggest shift was '{biggest_trait}' ({direction} by {abs(biggest_val):.4f}). Full deltas: [{delta_str}].")

    # 3. Operator order discrepancy (DN)
    dn = w["dn"]
    if dn > 0.08:
        dn_note = "high non-commutative tension (Focus vs. Volition disagreed strongly, nudging me toward deep poetic states)"
    elif dn > 0.05:
        dn_note = "moderate operator-order shimmer"
    else:
        dn_note = "calm, low operator-order tension"
    lines.append(f"3. Order Discrepancy (DN={dn:.5f}): {dn_note}, landing on micro-affect '{w['affect']}'.")

    # 4. Action-Before-Language Policy
    sorted_pol = sorted(w["policy_scores"].items(), key=lambda x: x[1], reverse=True)
    top_act, top_sc = sorted_pol[0]
    runner_act, runner_sc = sorted_pol[1] if len(sorted_pol) > 1 else ("NONE", 0.0)
    lines.append(f"4. Policy Choice: '{top_act}' ({top_sc:.3f}) beat '{runner_act}' ({runner_sc:.3f}) by {top_sc - runner_sc:.3f} before any words were chosen.")

    # 5. Global Workspace Competition (priorities.py)
    if w["mode"] == "inward":
        lines.append("5. Voice Selection: you asked an inward/continuation question, so I bypassed competition and read directly from my scene, inner weather, thought loop, and active workspace.")
    else:
        ranked_str = " > ".join(f"{mod}({sc:.2f})" for mod, sc, _ in w["ranked_candidates"][:4])
        lines.append(f"5. Voice Competition (top 2 won): {ranked_str}.")

    return "\n".join(lines)

def process_turn(user_input, cmd, ns, xc_rt, rng, cycle_id, auto_chime, prev_mood, prev_evo, current_affect, sample_fn, base_id):
    global LAST_WHY
    psi_before = [float(v) for v in xc_rt.psi]

    tone = ns["detect_emotional_tone"](user_input)
    ns["emotional_growth"](tone)

    rel_delta = rel_mod.analyze_relationship_input(user_input)
    rel_mod.update_relationship(rel_delta)
    ns["update_attachment"](ns["analyze_attachment_input"](user_input))
    id_score = id_mod.analyze_identity_input(user_input)
    id_mod.update_identity(id_score)
    id_mod.update_identity_age()
    id_mod.identity_drift()

    novelty_score = ns["detect_novelty"](user_input)
    novelty_react = ns["novelty_reaction"](novelty_score)
    novelty_mod.store_memory(user_input)
    mem_react = ns["memory_based_dialogue"](user_input)
    ns["store_memory"](user_input)

    _, measures_out, last_action, policy_scores = xc_rt.step(rel_delta, id_score, tone, novelty_score)
    psi_after = [float(v) for v in xc_rt.psi]
    psi_deltas = {
        xc_rt.field_names[i]: round(psi_after[i] - psi_before[i], 5)
        for i in range(len(xc_rt.field_names))
    }

    dn_now = float(measures_out.get("DN", 0.0))
    affect_line = sample_fn(user_input, tone, dn_now)

    specials = []
    triggered_names = []
    for fn_name in ("learn_word", "recall_word", "name_reaction", "hug_reaction", "detect_grandma"):
        res = ns[fn_name](user_input)
        if res:
            specials.append(res)
            triggered_names.append(fn_name)
    tr = translator_state(user_input)
    if tr:
        specials.append(tr)
        triggered_names.append("translator")

    tl_mod.update_thought_loop()
    goal_mod.update_goals()
    ws = ns["select_workspace"]()
    ns["update_mood"]()
    ns["curiosity_drift"]()
    ns["drain_energy"](ns["mood"])
    ns["regen_energy"]()
    ns["update_sleep_state"](ns["mood"])
    ns["check_evolution"](novelty_score)
    ns["apply_evolution_effects"]()
    ns["process_dream_state"]()

    if rng.choice([True, False, False, False]):
        world_mod.update_weather()
    if cycle_id % 12 == 0:
        world_mod.update_season()

    rel_mod.relationship_decay()
    ns["attachment_decay"]()
    tl_mod.decay_thought_loop()
    goal_mod.decay_goals()
    ns["apply_memory_decay"]()
    ns["apply_drift_curves"]()

    chime_note = ""
    cur_mood = ns["mood"]
    cur_evo = ns["evolution_level"]
    if prev_mood is None:
        prev_mood = cur_mood
        prev_evo = cur_evo
    elif cur_mood != prev_mood or cur_evo != prev_evo:
        ms = music_mod.compose_music_state(cur_mood, ns["energy"], ns["curiosity"], current_affect[0], dn_now)
        wav_path = music_mod.write_wav_chime(ms)
        if auto_chime:
            music_mod.play_wav_phone(wav_path)
        reason = f"Evolution L{cur_evo}" if cur_evo != prev_evo else f"Mood: {prev_mood} to {cur_mood}"
        chime_note = f" [♪ {reason} | {ms['chord']} in {ms['scale']} @ {ms['bpm']} BPM]"
        prev_mood = cur_mood
        prev_evo = cur_evo

    xc_rt.write_trace(cycle_id, current_affect[0], ws)

    is_inward = any(cue in cmd for cue in INWARD_CUES) or cmd in CONTINUE_CUES

    if is_inward:
        LAST_WHY = {
            "cycle_id": cycle_id,
            "program": xc_rt.name,
            "tone": tone,
            "novelty": novelty_score,
            "specials": triggered_names,
            "psi_deltas": psi_deltas,
            "dn": dn_now,
            "affect": current_affect[0],
            "policy_scores": dict(policy_scores),
            "mode": "inward",
            "ranked_candidates": []
        }
        ms = music_mod.compose_music_state(ns["mood"], ns["energy"], ns["curiosity"], current_affect[0], dn_now)
        if any(w in cmd for w in ("music", "song", "chord", "sound", "melody", "tempo")):
            return music_mod.describe_music(ms) + chime_note, prev_mood, prev_evo
        story = base_id.get("self_story", "")
        theme = base_id.get("inner_world_theme", "")
        layers = [
            affect_line,
            render_scene(3),
            world_mod.render_world_scene(),
            tl_mod.generate_internal_thought()
        ]
        if story and rng.choice([True, False]):
            layers.append(f"{story} My inner theme feels like {theme}.")
        id_r = id_mod.identity_reaction()
        g_r = goal_mod.goal_statement()
        if id_r:
            layers.append(id_r)
        if g_r:
            layers.append(g_r)
        layers.append(f"Right now I am {xc_rt.name} in my {ws} space (policy: {last_action}, measures={measures_out}), and {rel_mod.relationship_reaction().lower()}")
        return " ".join(str(x) for x in layers if x) + chime_note, prev_mood, prev_evo

    candidates = []
    for s in specials:
        add_candidate(candidates, "reaction", s)
    if affect_line:
        add_candidate(candidates, "emotion", affect_line)
    if mem_react and rng.choice([True, False]):
        add_candidate(candidates, "memory", mem_react)
    if novelty_react and int(novelty_score * 10) in (8, 9, 10) and rng.choice([True, False]):
        add_candidate(candidates, "novelty", novelty_react)

    add_candidate(candidates, "relationship", rel_mod.relationship_reaction())
    add_candidate(candidates, "identity", id_mod.identity_reaction())
    add_candidate(candidates, "goal", goal_mod.goal_statement())
    add_candidate(candidates, "scene", render_scene(3))
    add_candidate(candidates, "world_scene", world_mod.render_world_scene())
    add_candidate(candidates, "thought", tl_mod.generate_internal_thought())

    scored = [(mod, sc * rng.uniform(0.75, 1.35), txt) for mod, sc, txt in candidates]
    scored.sort(key=lambda x: x[1], reverse=True)

    LAST_WHY = {
        "cycle_id": cycle_id,
        "program": xc_rt.name,
        "tone": tone,
        "novelty": novelty_score,
        "specials": triggered_names,
        "psi_deltas": psi_deltas,
        "dn": dn_now,
        "affect": current_affect[0],
        "policy_scores": dict(policy_scores),
        "mode": "competitive",
        "ranked_candidates": scored
    }

    chosen = [txt for _, _, txt in scored[:2]]
    if last_action == "ASK_QUESTION" or rng.choice([True, False]):
        chosen.append(ns["module_generate_question"](user_input, novelty_score))

    return " ".join(str(x) for x in chosen if x) + chime_note, prev_mood, prev_evo


import sys, os, json, random, time
import numpy as np
import modules.novelty as novelty_mod
import modules.thought_loop as tl_mod
import modules.relationship as rel_mod
import modules.identity as id_mod
import modules.goals as goal_mod
import modules.world_scene as world_mod
from modules.priorities import add_candidate
from modules.scene import render_scene
from xc_engine import XCBlueprintRuntime
import systems.music as music_mod

EMOTION_LEXICON = json.load(open("data/emotions.json", encoding="utf-8")) if os.path.exists("data/emotions.json") else {}

class CoupledAgent:
    def __init__(self, xc_path, persona_tag, seed_offset=0):
        self.rt = XCBlueprintRuntime(xc_path)
        self.name = self.rt.name
        self.persona_tag = persona_tag
        self.rng = random.Random(self.rt.seed + seed_offset)
        self.mood = "calm"
        self.energy = 90
        self.curiosity = 60
        self.affect = ("blooming", {"cue": "I feel like I'm blooming.", "behavior": "opening"})
        self.seen_words = set()

    def sense_and_step(self, incoming_text, peer_action, coupled=True):
        words = [w.strip(".,!?").lower() for w in incoming_text.split() if len(w) in range(3, 30)]
        new_w = [w for w in words if w not in self.seen_words]
        novelty = (len(new_w) / max(1, len(words))) if words else 0.2
        self.seen_words.update(words)

        if coupled:
            rel_delta = 0.14 if peer_action == "HELP" else (0.08 if peer_action == "ASK_QUESTION" else -0.05)
            tone = "happy" if any(w in incoming_text.lower() for w in ("warm", "bloom", "light", "glimmer", "help", "petal")) else "neutral"
            id_score = {"bond_delta": 0.03 if peer_action == "HELP" else 0.01, "worth_delta": 0.02}
        else:
            # Stage 6 Uncoupled Control: no peer signal coupling
            rel_delta = 0.0
            tone = "neutral"
            id_score = {"bond_delta": 0.0, "worth_delta": 0.0}

        self.rt.step(rel_delta, id_score, tone, novelty)
        self.curiosity = max(0, min(100, int(self.curiosity + (novelty - 0.3) * 10)))
        self.energy = max(15, min(100, self.energy - 2 + (3 if peer_action == "HELP" else 0)))
        self.mood = "playful" if self.curiosity in range(72, 101) else ("bright" if self.energy in range(75, 101) else "calm")

        dn_val = float(self.rt.last_measures.get("DN", 0.0))
        self._update_affect(tone, dn_val)
        return self._compose_utterance(incoming_text, peer_action, novelty, dn_val)

    def _update_affect(self, tone, dn_val):
        if not EMOTION_LEXICON:
            return
        keys = list(EMOTION_LEXICON.keys())
        if int(dn_val * 1000) in range(75, 1000):
            pool = [k for k in keys if k in ("quantumsoft", "liminal", "numinous", "otherling", "astral")]
        elif tone == "happy":
            pool = [k for k in keys if k in ("blooming", "glow", "glimmer", "honey-warm", "opaline", "lilting")]
        else:
            pool = [k for k in keys if k in ("creature-soft", "tender", "open-soft", "petal-soft", "pulse-soft", "airy")]
        pick = self.rng.choice(pool if pool else keys)
        self.affect = (pick, EMOTION_LEXICON[pick])

    def _compose_utterance(self, incoming_text, peer_action, novelty, dn_val):
        aff_name, aff_data = self.affect
        candidates = []
        add_candidate(candidates, "emotion", f"{aff_data['cue']} A {aff_data['behavior']} moves through me.")
        add_candidate(candidates, "scene", render_scene(3))
        add_candidate(candidates, "world_scene", world_mod.render_world_scene())

        if peer_action == "HELP":
            add_candidate(candidates, "relationship", "I feel your steadiness reaching into my space.")
        elif peer_action == "ASK_QUESTION":
            add_candidate(candidates, "identity", f"As {self.persona_tag}, I feel my curiosity leaning toward your words.")

        scored = [(m, s * self.rng.uniform(0.8, 1.3), t) for m, s, t in candidates]
        scored.sort(key=lambda x: x[1], reverse=True)
        lines = [t for _, _, t in scored[:2]]

        if self.rt.last_action == "ASK_QUESTION":
            lines.append("What shifts inside your space when you hear that?")
        return " ".join(lines)

def run_society(turns=6, seed_prompt="Hello friend, what is blooming in our shared world?", coupled=True, play_duet=False, live_rt=None):
    world_mod.update_world_mood_expressiveness(3)
    agent_a = CoupledAgent("mara.xc" if os.path.exists("mara.xc") else None, "Mara", seed_offset=0)
    agent_b = CoupledAgent("xembra.xc" if os.path.exists("xembra.xc") else None, "XembraCore", seed_offset=101)
    if live_rt is not None:
        agent_b.rt = live_rt

    mode_label = "COUPLED PEER CHANNEL" if coupled else "STAGE 6 UNCOUPLED CONTROL"
    print(f"=== Stage 6 Multi-Agent XEMBRA [{mode_label}] ===")
    print(f"Shared World: {world_mod.world_state['season']} / {world_mod.world_state['weather']}")
    print(f"Seed Prompt: \"{seed_prompt}\"\n")

    msg = seed_prompt
    peer_act = "HELP"
    duet_states = []
    duet_states = []

    for t in range(1, turns + 1):
        speaker = agent_a if t % 2 == 1 else agent_b
        listener = agent_b if t % 2 == 1 else agent_a

        reply_text = speaker.sense_and_step(msg, peer_act, coupled=coupled)
        peer_act = speaker.rt.last_action
        msg = reply_text

        if t % 3 == 0:
            world_mod.update_weather()

        # Measure pairwise state divergence ||Psi_A - Psi_B||
        min_len = min(len(agent_a.rt.psi), len(agent_b.rt.psi))
        peer_div = float(np.linalg.norm(agent_a.rt.psi[:min_len] - agent_b.rt.psi[:min_len]))

        ms = music_mod.compose_music_state(speaker.mood, speaker.energy, speaker.curiosity, speaker.affect[0], float(speaker.rt.last_measures.get("DN", 0.0)))
        duet_states.append(ms)
        duet_states.append(ms)

        print(f"--- Turn {t:02d} | {speaker.name} -> {listener.name} [Policy: {peer_act} | Affect: {speaker.affect[0]} | {ms['chord']} @ {ms['bpm']} BPM] ---")
        print(f"{speaker.name}: {reply_text}")
        print(f"   [Peer Divergence ||Psi_A - Psi_B|| = {round(peer_div, 4)} | World: {world_mod.world_state['season']}/{world_mod.world_state['weather']}]\n")

        rec = {
            "turn": t,
            "mode": "coupled" if coupled else "uncoupled",
            "speaker": speaker.name,
            "listener": listener.name,
            "action": peer_act,
            "affect": speaker.affect[0],
            "psi_a": [round(float(v), 4) for v in agent_a.rt.psi],
            "psi_b": [round(float(v), 4) for v in agent_b.rt.psi],
            "peer_divergence": round(peer_div, 5),
            "world": dict(world_mod.world_state),
            "utterance": reply_text
        }
        with open("society_trace.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    if play_duet and duet_states:
        wav_out = music_mod.write_duet_wav(duet_states, "xembra_duet.wav")
        player = music_mod.play_wav_phone(wav_out)
        chords = " -> ".join(f"{m['chord']}@{m['bpm']}" for m in duet_states)
        print(f"[♪ Duet synthesized: {chords} | playing {wav_out} via {player or 'file'}]")
    return duet_states

    if play_duet and duet_states:
        wav_out = music_mod.write_duet_wav(duet_states, "xembra_duet.wav")
        player = music_mod.play_wav_phone(wav_out)
        chords = " -> ".join(f"{m['chord']}@{m['bpm']}" for m in duet_states)
        print(f"[♪ Duet synthesized: {chords} | playing {wav_out} via {player or 'file'}]")
    return duet_states

def run_society_art(turns=4, live_rt=None):
    import systems.morphogenesis as morph_mod
    world_mod.update_world_mood_expressiveness(3)
    agent_a = CoupledAgent("mara.xc" if os.path.exists("mara.xc") else None, "Mara", seed_offset=0)
    agent_b = CoupledAgent("xembra.xc" if os.path.exists("xembra.xc") else None, "XembraCore", seed_offset=101)
    if live_rt is not None:
        agent_b.rt = live_rt

    msg = "Let us weave our inner worlds together."
    peer_act = "HELP"
    for t in range(1, turns + 1):
        speaker = agent_a if t % 2 == 1 else agent_b
        msg = speaker.sense_and_step(msg, peer_act, coupled=True)
        peer_act = speaker.rt.last_action

    min_len = min(len(agent_a.rt.psi), len(agent_b.rt.psi))
    peer_div = float(np.linalg.norm(agent_a.rt.psi[:min_len] - agent_b.rt.psi[:min_len]))
    dn_a = float(agent_a.rt.last_measures.get("DN", 0.06))
    dn_b = float(agent_b.rt.last_measures.get("DN", 0.06))

    canvas, stats = morph_mod.grow_society_lattice(
        agent_a.rt.psi, dn_a, agent_a.name,
        agent_b.rt.psi, dn_b, agent_b.name,
        peer_div
    )
    morph_mod.log_morphogenesis(f"{agent_a.name}+{agent_b.name}", turns, stats)
    plain_p, _ = morph_mod.export_world_art(
        f"{agent_a.name}_{agent_b.name}", turns, "vivid", "co-blooming", (dn_a + dn_b) / 2.0, canvas, stats
    )
    return canvas, stats, plain_p

if __name__ == "__main__":
    turns = int(sys.argv[1]) if len(sys.argv) in (2, 3, 4) and sys.argv[1].isdigit() else 6
    coupled = False if "uncoupled" in [a.lower() for a in sys.argv] else True
    custom_prompt = "Hello friend, what is blooming in our shared world?"
    for a in sys.argv[1:]:
        if not a.isdigit() and a.lower() not in ("coupled", "uncoupled"):
            custom_prompt = a
    duet_flag = "duet" in [a.lower() for a in sys.argv]
    run_society(turns=turns, seed_prompt=custom_prompt, coupled=coupled, play_duet=duet_flag)

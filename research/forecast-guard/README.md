# XEMBRA: verified next-action forecasts with abstention

This experiment asks whether an advisory readout can forecast XEMBRA's next internal action **without making the decision**, and abstain when its evidence no longer applies. It tests the [pinned Termux text runtime](https://github.com/probablyapigeon/society_art_xembra_termux/tree/2264eb854605a797d9d358f426953f1708b7f431). It does not modify the main runtime.

## Method

An action is safe to forecast within a region if it has the highest policy score everywhere in that region and every allowed ordinary-text update maps the region back into itself. This was checked for the model's clipping, Focus, Volition, and scoring steps using an overapproximation of the allowed text effects. An exact-rational audit checked the region inclusions and score margins with an explicit numerical tolerance model. This is not a proof about all platform-specific floating-point implementations.

Two action regions passed: `HELP` and `WITHDRAW`. `/forecast` checks the live state and whether the runtime still matches the certified one. It returns a label or “I don't know.” It does not advance the turn, send text into the decision engine, or substitute a forecast for an action. `WITHDRAW` is a policy label, not a welfare measure.

## Results

| Check | Observed result |
| --- | --- |
| Entry before seeing future messages | The model enclosure verified entry within 11 turns for 24 of 48 fixed starts. This is a sufficient test, not a claim the other 24 could not enter. |
| Native trajectory check | 96 scripted text runs entered a certified region. No exit or action change was seen over 1,941 post-entry updates. |
| Readout non-interference on Linux | 81 forecast queries across 12 paired sessions left replies, actions, traces, and save bytes unchanged relative to stock. |
| User-run Android/Termux verification | 39 source files matched the pin. The offline runner passed 14 runtime comparison cases and 28 native replay scenarios. |
| User-run phone smoke test | A `HELP` forecast matched the next recorded action. Loading Mara caused an explicit “runtime is not certified” abstention. Restoring XEMBRA recovered the forecast. |

On the tested aarch64 Termux device (Python 3.13.13, NumPy 2.4.4), the structural guard took about 2.5–3.2 µs per check versus 10.9–12.7 µs for the serialized fingerprint guard across two CPU-timing passes. The paired median full-turn CPU savings were about 16 µs. These are single-device benchmark results, not a claim about all phones or user-perceptible latency. See [the recorded phone summary](termux-result.json).

## Reproduce

Python 3.12+ and NumPy are required. Download the ZIPs as files and run them directly; they do not install anything or overwrite a project.

```sh
python artifacts/xembra_forecast_preview.zip
python artifacts/xembra_forecast_preview.zip --self-test
python artifacts/xembra_termux_verify.zip --compare /path/to/XEMBRA
```

In the interactive preview, try `/forecast`, type a few ordinary messages, and ask again. A fresh state can legitimately produce “I don't know.” After a non-abstaining call, type one ordinary message and check the actual label with `/state`. For the runtime-switch control, query `/forecast` after `/load mara.xc`, then restore using `/load xembra.xc` and query again. `/quit` discards the temporary session.

To reproduce the region construction and audit, extract [the invariant-region lab](artifacts/xembra_invariant_action_regions.zip) and follow its README. The two executable ZIPs carry the pinned runtime source and required assets, not the phone's runtime data. They do not need Git or network access to run. The optional directory comparison reads source only. File integrity hashes are in [SHA256SUMS](SHA256SUMS).

## Scope

The guarantee is conditional on the pinned numerical policy, current state, and modeled ordinary-text effects. It does not cover audio updates, arbitrary commands, program edits, other models, or external actions. This readout forecasts the policy label, not the generated reply or what a person will say. It is not evidence of subjective experience or general self-awareness.

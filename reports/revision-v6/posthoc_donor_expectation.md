# Post-hoc Devanagari unrelated-subject donor — 2026-09-29

This experiment is post-hoc and motivated by the known revision-v4 donor gain.
No result for the new donor has been seen. Use the same 250 fresh facts, pinned
five models, original subject-swapped Roman and Urdu-script recipients,
last-subject-token residual patch and layers with index/(L-1) in [.10,.35].
The new donor is the Devanagari prompt for the same unrelated subject already
used by each fact. Retain identical answer options and prompt construction.

Expected context check: Devanagari-unrelated minus same-script-unrelated raw
margin is near zero. Expected subject check: Devanagari-correct-subject minus
Devanagari-unrelated raw margin is positive. Average each paired contrast over
the window per fact, then use 2,000 fact bootstrap resamples (seed 20261003),
two-sided 95% percentile intervals. Report both regardless of sign. A confidence
interval including zero does not establish equivalence or prove absence of a
context effect; no equivalence bound is assumed. The sum of these contrasts
must recover Devanagari-correct minus same-script-unrelated per fact.

Recompute recipient corrupt margins and a small deterministic sample of old
donor patches as parity checks against preserved revision-v4 logs. Retain all
new per-layer logits and explicit exclusions. If parity fails, investigate
before combining old and new measurements; never silently compare mismatched
model revisions, prompts or numerical settings.

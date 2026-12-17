# Pre-registration: full-panel Verma reproduction

Frozen 2026-09-29, before any revision-v5 model inference. This protocol does not
replace the earlier causal pre-registration. Existing revisions remain intact.

## Primary published target and decision

Source: Verma et al., arXiv:2604.05090v2, Figure 8, **Gemma-2-2B**, Hindi,
raw neurons, Romanized versus native-script language-associated unit sets,
Jaccard similarity, globally selected lowest-entropy **1%** of MLP units.
The figure gives bars, not a numeric table. The frozen figure-coordinate
digitization is **0.101512**. Reproduced means the reference point estimate is
within **0.03 absolute**, inclusive: **[0.071512, 0.131512]**. Bootstrap interval
intersection with that range is not sufficient. Digitization coordinates, axis
calibration, all bars and source crops are saved in
`reports/revision-v5/digitization/`; reading uncertainty is conservatively 0.002
and does not expand the 0.03 tolerance.

The frozen primary Roman variant is **ASCII-only**. This is an operational
assumption from the released Gemma `no_diacritics` pipeline; Figure 8 does not
explicitly identify the variant. Both ICU variants will be run and reported.
The diacritics variant cannot replace the primary after results are seen.
Matching one bar reproduces that headline number, not every claim in the paper.
All other digitized bars are reported, with per-bar absolute differences.

The second requested model is **Llama-3.2-1B**, not Gemma-2-9B (user clarified
before this commit). Its independently frozen secondary target is Figure 2,
Hindi, raw-neuron Romanized-versus-native Jaccard, same selection fraction,
**0.102941**, tolerance **0.03**, interval **[0.072941, 0.132941]**. This target
does not determine the Gemma verdict and cannot replace Gemma as the headline.

## Frozen sources, data and environment

- Upstream: `https://github.com/loadthecode0/multilingual-interpretability`,
  commit `f0a38142cc8281c5b72080d6ea3f374c9328cc3c`.
- FLORES+: `openlanguagedata/flores_plus`, revision
  `5fec6c13f9e5a4db2f745d4ec0d7c9721ddc4f06`, dev split.
- Gemma: `google/gemma-2-2b`, revision
  `c5ebcd40d208330abc697524c919956e692655cf`.
- Llama: `meta-llama/Llama-3.2-1B`, revision
  `4e20de362430cd3b72f300e6b0f18e50e7166e08`.
- Panel copied from `data/run_romanize_flores_plus.sh`:
  `hin_Deva,mar_Deva,ben_Beng,urd_Arab,rus_Cyrl,bul_Cyrl,jpn_Jpan,cmn_Hans,kor_Hang,eng_Latn,spa_Latn`.
  Aliases follow the released Gemma shell script, not recalled language lists.
- All eleven fresh files have 997 sentences and aligned IDs. SHA256 hashes and
  the nine cached-file comparisons are in `configs/revision-v5/setup.json`.
  All nine cached texts match the pinned fresh text in order; Marathi and
  Bulgarian are absent from that cache. This establishes text equality, not
  the unknown original cache download revision.
- Romanization uses the authors' unchanged shell and Python scripts, with and
  without `--ascii`: ICU 72.1, PyICU 2.16. Because the script lacks a revision
  option, dataset HEAD was checked before/after and its original texts compared
  against the pinned file hashes. All 22 language/variant files passed.
- A fresh detached clone and `/opt/verma-venv` in a clean Modal image contain
  no project package imports. Needed direct dependencies follow the authors'
  pins; the complete resolved environment is saved in
  `reports/revision-v5/setup/environment.log`. Unused optional packages from
  their broad requirements file are not installed in the raw-neuron environment.
  GPU: H100; at most five concurrent GPUs across the reproduction.

## Import repair and reference execution

The pristine isolated `activations_count.py --help` fails before loading a model:
`loader.py` imports `paths` from the local `scripts/utils.py`, which imports the
partially initialized loader. The failure log is preserved. Isolation alone did
not fix this intrinsic circular import.

Use the user's authorized unavoidable-change exception: in a copy of the pristine
checkout only, replace `from utils import paths` with an explicit import of the
same repository's `utils/paths.py`. Save the exact unified diff. Do not modify
counting, selection, thresholds, model forward code, or tokenization. The table
will label Row 2 **released code with import-only repair**; it must not claim a
byte-for-byte unmodified successful execution. The pristine failure is also
reported. Shell CLI arguments match the released Gemma/Llama pipelines, with
local pinned model paths and the output directory changed. Run native as well
as Romanized modes (the native call is commented out in the released shell).

Use all 997 rows, default BOS, default model dtype (record actual dtype), seed
42 from the released determinism helper, >0 activity, global 95th-percentile
activity filtering and assignment, global 1% lowest entropy. No peak-layer
selection or tuning is involved. Layer/unit identity is aggregated across the
whole model exactly as the released selector does.

## Sentence bootstrap and parity

The reference point estimates come from independent executions of the released
activation-count and identify programs. A separate auxiliary pass saves positive
activation counts per sentence at batch size one. It must reproduce every
reference layer/unit count and every token total **exactly**, separately for
each language and mode. Its bootstrap point must also reproduce the released
selected unit identities exactly. If either parity test fails, do not attach
its confidence interval to the reference point; retain and report the failure.
A read-only observer of the released computation may be added as a documented
implementation repair, without changing this metric or its frozen settings.

For every computed overlap, use 50 sentence-level bootstrap refits and two-sided
95% percentile intervals, seed **20260929**. For FLORES+, resample aligned source
sentence IDs jointly across all languages and script variants. Recompute token
denominators, activity thresholds, entropies and selected sets in every resample
using the released selector. Do not bootstrap fixed selected units. Report
undefined empty-union resamples and do not silently drop them. Published bars
have no available bootstrap intervals; mark those unavailable. Fifty refits
give coarse interval estimates, which will be stated.

## Stop rule

Run the three reference conditions (native, ASCII and diacritics) as a frozen
batch for each model. Evaluate each target once after a valid run. Do not search
other settings for a match. If the primary Gemma target is outside tolerance,
or no valid primary run is obtained within 24 hours of the first model launch,
write **"not reproduced in our environment"**, retain all logs and stop before
Rows 3–4, the romanizer test, ablations and factorial. A completed valid failure
can stop earlier. The secondary Llama result is reported regardless; Llama's
downstream analyses additionally require its own frozen target to pass. Access
failure is a missing run, never evidence of scientific non-replication.

## Conditional analyses, fixed before seeing model results

If the relevant gate passes:

1. Four-row table per model/language: digitized paper; released pipeline on full
   FLORES+ panel; released pipeline replacing Hindi/Urdu by our fixed Dakshina
   native/human-Roman sentence pairs (other nine backgrounds unchanged); our
   adaptation on exactly those same sentences and backgrounds. No newly
   generated text is called human-written. Use the existing 1,000-item natural
   corpus per language (200 calibration + 800 evaluation), with IDs/hashes
   frozen in `configs/revision-v5/dakshina_manifest.json`, and report the split.
   This unit-selection study uses all 1,000 predefined sentences; it is not a
   held-out behavior prediction claim.
2. Romanizer test: ICU ASCII, ICU with diacritics and attested human Roman for
   exactly the same Dakshina native sentences. Hindi and Urdu reported separately.
3. One-at-a-time ablations from the released full-panel reference: remove only
   Marathi/Bulgarian (11 to 9); change the romanizer; positive-activity cutoff
   0 to 0.01; global activity percentile .95 to .80; selection fractions
   .005/.01/.02/.05; remove only BOS; float32 versus BF16. Changing the global
   percentile is distinct from changing the positive-activation cutoff.
   Report every setting. Our old main adaptation uses BF16 and its existing
   selection definition; its settings will be spelled out in Row 4.
4. Full-panel target/background 2x2: all native, target-only Roman,
   background-only Roman, both Roman. Report English, Hindi, Urdu, Marathi,
   Japanese and Korean and Hindi-minus-English/Urdu-minus-English differences.
   In addition to the authors' actual ICU English rendering, use an explicit
   English identity control that copies native English in both target states;
   ICU ASCII can alter punctuation/diacritics and is not assumed to be identity.
5. Repeat the factorial with Dakshina human Roman replacing ICU for Hindi/Urdu.
   Bootstrap native/Roman pairs jointly within each Dakshina source language,
   independently between Hindi and Urdu, while keeping the nine FLORES+
   backgrounds paired. No artificial sentence alignment between Dakshina
   and FLORES+ is assumed.
6. SAE extension: use the released SAE-LAPE pipeline and declared settings,
   EleutherAI Llama SAEs and Gemma Scope MLP SAEs. Pinned repository revisions
   are in setup.json. Freeze resolved SAE release/hookpoint/width settings and
   compatible dependencies in a separate implementation manifest before that
   first SAE run; do not pick SAE configurations by overlap. Report comparison
   with the digitized SAE bars and any inability to execute this extension.

Any statistical analysis or experimental condition absent above is labeled
exploratory. Future corrections/deviations are dated in
`reports/revision-v5/DEVIATIONS.md`, with original results retained.

## Integrity and deliverables

Commit this protocol, source revisions, digitized values, setup hashes and the
reference/analysis runner code before inference. Record that commit in every
run manifest. Preserve every attempted run, including setup failures. New outputs
go only to revision-v5/verma-v5 locations; no earlier results are overwritten.
FLORES+ text is excluded from Git and is not publicly redistributed. Credentials
are passed privately and never printed, logged or committed.

Deliver the four-row comparison, ablations, romanizer comparison, factorial,
and a short outcome note identifying which single ablation explains most of
the gap if the gate permits those experiments. When the stop rule fires,
downstream table cells explicitly say **not run: pre-registered stop rule**.
The new paper version replaces the obsolete unavailable-eleven-language claim
with the actual access, replication and scope outcome.

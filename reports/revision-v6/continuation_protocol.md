# Authorized exploratory continuation — 2026-09-29

Preserve all prior files, original failed gates, model/data pins and cohorts.
Write new results only to revision-v6 locations. At most five project H100s
run concurrently. Commit implementation before each new experiment. Retain
failed attempts, exact execution commits and per-item results.

## Saved-count factorial

Use the exact released selector with import-only repair and saved float32
probabilities. Primary reference is ICU with diacritics; ASCII is sensitivity.
For Hindi, Urdu, English and Spanish, compare the all-native baseline with
target-only, background-only and both changed. Strict English identity copies
native English counts into the Roman target state. English/Spanish in the
diacritics condition are unchanged-text controls; ASCII is not assumed identical.
Use the existing 50 joint sentence bootstrap refits (seed 20260929), refitting
the selector for every panel/cell. Paired Hindi-minus-English and
Urdu-minus-English contrasts use both actual and strict English controls.
Evaluate 11 and 9 languages (remove Marathi/Bulgarian only), and selection
fractions .005/.01/.02/.05. Report undefined unions rather than imputing overlap.

## Matched Dakshina romanizer comparison

Use the previously frozen 1,000 native/human pairs per source (Hindi, Urdu),
including the existing 200 calibration and 800 evaluation items. Generate ICU
diacritics, ICU ASCII and uroman from exactly those native sentences; uroman is
a link to earlier behavioral rendering, not a new human condition. The other
nine FLORES+ languages retain their fixed native/ICU-diacritics backgrounds.
Report target-only and both-changed designs for each target/romanizer. Row 3
uses released counting/selection with the saved import repair. Row 4 applies
the existing NumPy selector adaptation to exactly the same float32 counts,
so this comparison does not introduce an unrequested BF16 experiment. State
explicitly that this isolates selector implementation, unlike older BF16 runs.
Sentence bootstrap: paired within each source, seeds 20260930/20260931,
independent of each other and the paired FLORES+ background seed 20260929.
If Row 2 versus Row 4 differs by >.03, report separate source-only,
romanizer-only and panel-only contrasts from Row 2, plus the ordered
source-then-romanizer-then-selector bridge. Do not imply that sequential
differences are independent effects. Include ten fixed first Urdu examples.

## Post-hoc donor and saved-data analyses

The donor expectation and statistics are frozen separately before inference.
Use existing per-fact window gains for rendering-quality regressions with
relation fixed effects. Roman quality is the fraction of attested words in the
clean Roman question; Urdu quality is the saved normalized character edit
distance between transliteration tools. These are automatic proxies. For each
model/target use ordinary least squares and 2,000 paired fact bootstrap refits.
Report rank-deficient replicates and all sample counts.

The ceiling share is the ratio of mean Devanagari-minus-same-script gain to
mean whole-span-same-script-minus-unrelated raw-margin effect on the same
target and common facts, consistent with the existing ceiling definition.
Use paired fact bootstraps; label unstable denominator intervals rather than
clipping ratios. No expected percentage is used as an acceptance criterion.

Prediction reanalysis uses only saved logits/geometry and the existing
entity-grouped 5 outer/3 inner folds, C grid, surface baseline and outcomes.
Restrict the native-confidence interpretation to pairs with an actual native
side. Native means Devanagari for Hindi-source and Urdu script for Urdu-source.
Rows: baseline; +native confidence; +native confidence+raw cosine;
+native confidence+corrected cosine; +both-side confidence (ceiling).
Report AUC, delta AUC and delta nats, with entity-bootstrap intervals conditional
on fitted out-of-fold predictions. Preserve all source/rendering subsets.

Paraphrase overlap uses Unicode word tokens (letters/numbers with combining
marks), multiset Dice after casefolding and NFC. Define the low-overlap half
within each source and the existing critic-accepted subset, breaking median
ties by item ID. Reanalyse saved cross-script retrieval at the previously
calibration-selected layer, with the same full candidate pool; no new model
inference or paraphrase generation. Report overlap quantiles and subset sizes.

Audit saved patch logits. If no all-fact clean-recipient intervention exists,
skip net accuracy and explicitly retain only conditional rescue. Do not infer
harm-free behavior from corrupted-recipient or rescue-subset results.

## Freeze

One regeneration entry point rebuilds all new tables/figures from immutable
saved inputs. Record table and figure hashes, code revision, run manifests,
audit and amendment commits; tag the frozen analytical commit. Write the next
paper/report version from these frozen outputs without changing old releases.

# Full-panel reference report

## 4a. Full eleven-language released-pipeline reproduction

We now have access to all eleven FLORES+ dev languages. The panel comes from the released shell script, with 997 aligned sentences per language. Marathi and Bulgarian fill the two gaps in the earlier cache. All nine cached text sequences match the fresh pinned download exactly. The original cache revision itself is unknown. FLORES+ text is not redistributed publicly.

Before revision-v5 inference, commit **31ba168** froze the repository, dataset and model revisions, figure digitization, Hindi headline targets, ±0.03 absolute tolerance and the ASCII primary variant. We used the authors' ICU romanizer in both ASCII and diacritics-preserving modes. Figure captions do not identify the variant; choosing ASCII from the released shell scripts is an explicit operational assumption, not a verified property of the published bars. The diacritics result cannot replace the primary after inspection.

An isolated fresh environment still encountered the repository's circular import. An exact saved diff changes only the path import; counting and selection bodies are unchanged. The table therefore says “released code with import-only repair.” Default model loading uses float32, batch size one, default BOS, >0 activation, global 95th-percentile activity assignment and global lowest-entropy 1% unit selection. No layer maximum is selected.

Independent per-sentence counts must equal every released aggregate and token total, and their point selected-unit identities must equal the released selector. Confidence intervals use 50 paired sentence-level refits across all languages and variants, including re-estimation of thresholds and unit sets. These are coarse percentile intervals, not uncertainty intervals for digitizing the published figure. Published bars have no available sampling intervals. The headline decision compares the point estimate to the frozen tolerance.

| Model | Source | Digitized | ASCII result [95% CI] | Difference | ±0.03 |
| --- | --- | --- | --- | --- | --- |
| Gemma 2 2B | Figure 8 | 0.101512 | 0.160858 [0.155, 0.168] | +0.059346 | Fail |
| Llama 3.2 1B | Figure 2 | 0.102941 | 0.168459 [0.161, 0.174] | +0.065518 | Fail |

**The pre-planned diacritics-preserving condition reproduces all 40 digitized raw-neuron bars across both models** (maximum absolute difference below 0.000001). The frozen ASCII-primary Hindi check fails in both models, so its recorded verdict remains **not reproduced in our environment, under the frozen ASCII-primary definition**. The numerical evidence strongly identifies diacritics-preserving ICU as the variant underlying Figures 2 and 8. We do not switch the frozen primary after seeing results. Its stop rule prevents Rows 3–4, matched human-versus-ICU tests, downstream ablations, factorial and SAE extension in this revision. Their absence is not a negative experimental finding.

| Model | Roman variant | Bars within ±0.03 | Maximum absolute difference |
| --- | --- | --- | --- |
| Gemma 2 2B | ascii | 16/20 | 0.05999417 |
| Gemma 2 2B | diacritics | 20/20 | 0.00000055 |
| Llama 3.2 1B | ascii | 17/20 | 0.08552886 |
| Llama 3.2 1B | diacritics | 20/20 | 0.00000060 |

![Frozen reference](figures/v5_01_frozen_reference.png)

Frozen Hindi targets and their acceptance bands. Points and intervals show our full-panel results. The diacritics-preserving result matches the published bars and is reported separately; it does not retroactively substitute for the ASCII primary.

### Four-row comparison

| Model | Row | Setup | Result |
| --- | --- | --- | --- |
| Gemma 2 2B | 1 | Published Hindi raw-neuron bar | 0.101512; CI unavailable |
| Gemma 2 2B | 2 | Released code + import-only repair; FLORES+ full 11 | ASCII: 0.160858 [0.155, 0.168]; diacritics: 0.101512 [0.096, 0.105] |
| Gemma 2 2B | 3 | Released code; Dakshina human Roman | Not run: pre-registered stop rule |
| Gemma 2 2B | 4 | Our adaptation; same Dakshina items | Not run: pre-registered stop rule |
| Llama 3.2 1B | 1 | Published Hindi raw-neuron bar | 0.102941; CI unavailable |
| Llama 3.2 1B | 2 | Released code + import-only repair; FLORES+ full 11 | ASCII: 0.168459 [0.161, 0.174]; diacritics: 0.102941 [0.101, 0.112] |
| Llama 3.2 1B | 3 | Released code; Dakshina human Roman | Not run: pre-registered stop rule |
| Llama 3.2 1B | 4 | Our adaptation; same Dakshina items | Not run: pre-registered stop rule |

### Gemma 2 2B: every language and both romanizers

![Full panel](figures/v5_02_panel_gemma-2-2b.png)

All eleven languages, with 95% sentence-bootstrap intervals. Published points are digitized from raw-neuron bars in Figures 2 or 8; English has no corresponding published bar. No language or variant is omitted for failing to match.


Roman versus same-language native.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.084 | 0.136 [0.127, 0.138] | 0.084 [0.081, 0.089] | +0.052 |
| Bulgarian | 0.096 | 0.096 [0.095, 0.100] | 0.096 [0.094, 0.101] | +0.001 |
| Chinese | 0.119 | 0.123 [0.120, 0.126] | 0.119 [0.114, 0.120] | +0.004 |
| English | Unavailable | 0.172 [0.150, 0.177] | 0.138 [0.125, 0.144] | — |
| Hindi | 0.102 | 0.161 [0.155, 0.168] | 0.102 [0.096, 0.105] | +0.059 |
| Japanese | 0.042 | 0.048 [0.046, 0.052] | 0.042 [0.039, 0.045] | +0.006 |
| Korean | 0.058 | 0.064 [0.060, 0.067] | 0.058 [0.055, 0.061] | +0.006 |
| Marathi | 0.065 | 0.086 [0.082, 0.089] | 0.065 [0.064, 0.068] | +0.021 |
| Russian | 0.155 | 0.154 [0.145, 0.159] | 0.155 [0.147, 0.161] | -0.001 |
| Spanish | 0.193 | 0.239 [0.236, 0.247] | 0.193 [0.186, 0.199] | +0.046 |
| Urdu | 0.072 | 0.132 [0.128, 0.135] | 0.072 [0.068, 0.074] | +0.060 |

Roman versus native English.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.000 | 0.000 [0.000, 0.004] | 0.000 [0.000, 0.002] | +0.000 |
| Bulgarian | 0.013 | 0.014 [0.014, 0.014] | 0.013 [0.010, 0.016] | +0.001 |
| Chinese | 0.001 | 0.002 [0.002, 0.002] | 0.001 [0.001, 0.001] | +0.001 |
| English | Unavailable | 0.172 [0.150, 0.177] | 0.138 [0.125, 0.144] | — |
| Hindi | 0.000 | 0.000 [0.000, 0.003] | 0.000 [0.000, 0.003] | +0.000 |
| Japanese | 0.002 | 0.003 [0.003, 0.003] | 0.002 [0.002, 0.002] | +0.001 |
| Korean | 0.002 | 0.001 [0.001, 0.001] | 0.002 [0.002, 0.002] | -0.000 |
| Marathi | 0.000 | 0.000 [0.000, 0.003] | 0.000 [0.000, 0.002] | +0.000 |
| Russian | 0.013 | 0.014 [0.011, 0.014] | 0.013 [0.009, 0.013] | +0.000 |
| Spanish | 0.021 | 0.024 [0.021, 0.026] | 0.021 [0.017, 0.022] | +0.002 |
| Urdu | 0.003 | 0.003 [0.003, 0.006] | 0.003 [0.003, 0.003] | -0.000 |

### Llama 3.2 1B: every language and both romanizers

![Full panel](figures/v5_02_panel_Llama-3.2-1B.png)

All eleven languages, with 95% sentence-bootstrap intervals. Published points are digitized from raw-neuron bars in Figures 2 or 8; English has no corresponding published bar. No language or variant is omitted for failing to match.


Roman versus same-language native.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.068 | 0.071 [0.066, 0.077] | 0.068 [0.063, 0.072] | +0.002 |
| Bulgarian | 0.107 | 0.126 [0.115, 0.127] | 0.107 [0.103, 0.111] | +0.019 |
| Chinese | 0.052 | 0.055 [0.052, 0.056] | 0.052 [0.049, 0.054] | +0.003 |
| English | Unavailable | 0.117 [0.105, 0.132] | 0.093 [0.088, 0.102] | — |
| Hindi | 0.103 | 0.168 [0.161, 0.174] | 0.103 [0.101, 0.112] | +0.066 |
| Japanese | 0.061 | 0.049 [0.048, 0.054] | 0.061 [0.058, 0.065] | -0.011 |
| Korean | 0.059 | 0.069 [0.068, 0.074] | 0.059 [0.059, 0.076] | +0.010 |
| Marathi | 0.075 | 0.105 [0.102, 0.111] | 0.075 [0.073, 0.081] | +0.030 |
| Russian | 0.168 | 0.158 [0.152, 0.163] | 0.168 [0.162, 0.174] | -0.010 |
| Spanish | 0.139 | 0.146 [0.146, 0.161] | 0.139 [0.137, 0.148] | +0.007 |
| Urdu | 0.055 | 0.141 [0.134, 0.148] | 0.055 [0.054, 0.059] | +0.086 |

Roman versus native English.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.005 | 0.008 [0.008, 0.008] | 0.005 [0.005, 0.005] | +0.003 |
| Bulgarian | 0.024 | 0.019 [0.015, 0.020] | 0.024 [0.019, 0.025] | -0.005 |
| Chinese | 0.006 | 0.009 [0.007, 0.009] | 0.006 [0.006, 0.006] | +0.003 |
| English | Unavailable | 0.117 [0.105, 0.132] | 0.093 [0.088, 0.102] | — |
| Hindi | 0.006 | 0.009 [0.009, 0.009] | 0.006 [0.006, 0.006] | +0.003 |
| Japanese | 0.012 | 0.013 [0.013, 0.014] | 0.012 [0.011, 0.012] | +0.002 |
| Korean | 0.005 | 0.006 [0.006, 0.006] | 0.005 [0.005, 0.007] | +0.001 |
| Marathi | 0.004 | 0.007 [0.007, 0.007] | 0.004 [0.004, 0.004] | +0.003 |
| Russian | 0.021 | 0.018 [0.014, 0.019] | 0.021 [0.017, 0.021] | -0.003 |
| Spanish | 0.030 | 0.026 [0.021, 0.030] | 0.030 [0.024, 0.035] | -0.004 |
| Urdu | 0.009 | 0.006 [0.006, 0.006] | 0.009 [0.009, 0.009] | -0.003 |

### Interpretation and execution record

A failed ASCII-primary gate is not evidence that the paper's raw-neuron figures cannot be reproduced. The already scheduled diacritics condition matches all 20 raw bars per model, including both Roman-versus-native and Roman-versus-English comparisons, to less than one millionth. Both variants used the same models, eleven-language data, counting and selection settings. Thus preserving versus removing diacritics explains this published-figure mismatch within the reference experiment. This is strong numerical evidence about the figures' variant, not a claim to have obtained the authors' run metadata. No new variant was chosen or run after inspecting results. The prepared but gated ablations cannot explain a Dakshina-versus-FLORES or adaptation gap because those runs were not performed. Earlier nine-language diagnostics are not relabeled as the full eleven-language factorial.

The pristine import failure and all runtime failures are retained. In the first GPU batch, reuse of a fixed temporary directory failed when a worker received its second task, and the driver cancelled four siblings. Llama ASCII completed successfully. Recovery used unique temporary directories and reused only complete 997-sentence language aggregates, recording source paths and hashes. An independent count audit still covered reused data. No selection settings or statistical definitions changed. The complete dated implementation log is in DEVIATIONS.md.

ASCII ICU leaves 960/997 English strings and 73/997 Spanish strings unchanged; the diacritics-preserving variant leaves all 997 unchanged in both languages. This is a text-identity audit, not a human-quality assessment. It explains why a future factorial needs an explicit copied-English identity control rather than assuming that an ASCII romanizer leaves English untouched.

The pre-planned reference runs also expose an identity effect without another model run. In the diacritics condition, English and Spanish sentence-count arrays and bootstrap-probability arrays have exactly the same SHA-256 hashes as their native counterparts. Nevertheless, English's selected-unit Jaccard is 0.1375 [0.1248, 0.1445] for Gemma and 0.0932 [0.0882, 0.1024] for Llama. The target text, tokens and activation counts are unchanged; the other languages in the selection panel change. This observed change in a contrastively selected unit set is therefore caused by the changed background panel. It does not establish that all target-script effects are artifacts, nor substitute for the stopped full factorial.

### Conditional experiments stopped

| Experiment | Status |
| --- | --- |
| Dakshina ICU ASCII versus human Roman | Not run: pre-registered stop rule |
| Dakshina ICU diacritics versus human Roman | Not run: pre-registered stop rule |
| 11 versus 9 languages | Not run: pre-registered stop rule |
| Activity cutoff >0 versus >0.01 | Not run: pre-registered stop rule |
| Activity percentile .95 versus .80 | Not run: pre-registered stop rule |
| Selection 0.5/1/2/5 percent | Not run: pre-registered stop rule |
| Default BOS versus no BOS | Not run: pre-registered stop rule |
| Float32 versus BF16 | Not run: pre-registered stop rule |
| Full-panel target/background factorial | Not run: pre-registered stop rule |
| Hindi/Urdu minus strict English identity | Not run: pre-registered stop rule |
| Dakshina human-Roman factorial | Not run: pre-registered stop rule |
| Released SAE-LAPE track | Not run: pre-registered stop rule |

No new human judgments were obtained, and no model-generated text is labeled human-written. The existing independently preregistered causal result has its own decision rule and is not invalidated or strengthened by this separate reproduction outcome.


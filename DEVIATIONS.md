# Completed scope and protocol deviations

The opening record below describes the original snapshot. Later dated entries
record the separately frozen v4 follow-up; the original scope statements are
retained as history, not as claims about the completed v4 experiment.

The protocol was written before GPU inference but is not a formally registered
preregistration. Follow-up choices are exploratory.

- Two thousand natural sentences were sampled; 200 per language calibrate units
  and 800 evaluate representations. Splits are item-disjoint, not article-disjoint.
- The common fact set is 461 facts over 448 subjects, below the proposed 500–1,000.
- Natural corpus language is not treated as register. A separate 145-concept lexical
  grid and 180-pair constructed arithmetic grid supply narrower register contrasts.
- Verma-style LAPE uses nine fixed background languages, not the exact full paper
  panel. Sentence-selective SAE entropy is not the original token/example SAE-LAPE.
- Three 16k Gemma 2 residual SAEs replace the Serbian study's Gemma 3/Scope 2 setup.
- Question-boundary patching failed its strong same-script positive-control purpose.
  An answer-readout intervention was added; the original result is retained.
- Word-attested Roman composition, option rotation, question omission, Qwen chat
  format and equal-SAE-layer predictors were added after the initial results.
- Causal recovery is analyzed separately from the main item-level predictive model.
  Using it on the same answer logits would complicate interpretation and sample size.
- Natural paraphrases, free generation, length-matched causal donors, alternative
  LAPE panels and completed native annotation are absent. Their planned status is
  not evidence that they were performed. SAE final-content/final-token differences
  are a position/punctuation sensitivity check rather than a pure punctuation test.
- Bootstrap intervals condition on fitted out-of-fold predictions. No multiplicity
  correction or claims of confirmatory significance are made.
- Four Sarvam background items exceed the token cap; no main evaluation item does.
- Repeated factual prompts show BF16 batch sensitivity. Complete diagnostics are
  retained, and identical-run pairs are used for the spelling comparison.

All launched GPU applications for this snapshot completed. No persistent serving
endpoint or automatic retry was enabled. Code and data remain a development release.

## 2026-09-29: final v4 protocol and frozen cohort

The final causal specification supersedes the earlier prospective versions before
selection. It uses index/(L-1), raw paired margins, a last-token control, and the
four-of-five rule including Sarvam. No v4 model outputs existed at finalization.

The committed selection rule found only four fresh P19 (place of birth) facts and
19 P159 (headquarters) facts after the recorded overlap exclusions. The prespecified
round-robin reallocation supplies 250 facts: P36=29, P19=4, P20=25, P17=29, P27=29,
P30=29, P37=29, P103=29, P140=28, P159=19. This is the planned availability rule,
not an outcome-based change. There is no exploratory-subject or prior-triple
overlap; five subjects appeared under other relations in the older 461-fact task.
The full-question attested Roman subset contains 82 facts.

## 2026-09-29: execution and data availability notes

All 250 causal facts had locatable spans in all five models; no facts were
replaced or excluded. The smoke and full runs had zero self-patch logit errors.
Modal fulfilled the H100-class requests for Qwen Base, Llama and Gemma with H200
devices; Qwen and Sarvam used H100 devices. Actual hardware is saved per run.
The frozen methods, seeds, cohort and decision thresholds were unchanged.

The user elected to use the already available data instead of waiting for
author materials. The email request was not sent. Identity experiments use
the preregistered nine-language FLORES panel, with its incomplete-panel
limitation; no alternative dataset was silently substituted after selection.

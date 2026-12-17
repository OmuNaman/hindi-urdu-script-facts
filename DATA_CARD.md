# Data card: development release

This is a research snapshot, not a validated public benchmark. No new native-speaker
validation has been completed. Human origin applies only to specified upstream fields.

| Component | Independent units | Provenance | License / restriction |
|---|---:|---|---|
| Dakshina | 1,000 Hindi + 1,000 Urdu sentences | Native Wikipedia and native-speaker Roman versions; missing script is generated | CC BY-SA 4.0 |
| mLAMA | 461 common facts across ten relations | Hindi, Urdu, English source templates and entity labels; cross-script and Roman variants generated | Upstream repository states CC BY-NC 4.0; HF card states CC BY-NC-SA 4.0. Keep research-only and preserve both notices pending resolution. |
| Arithmetic | 180 operand pairs | Constructed templates and exact numeric answers | Project-created text; no human language certification |
| Lexical register | 145 unique glosses from 171 released rows | CAWL 2023 linguist-derived Hindi/Urdu words and romanizations; missing script generated | Preserve source attribution; verify data-specific release terms before public redistribution |
| LAPE background | 803 sentences in nine languages | FLORES+ snapshot from Verma et al.'s released repository | Preserve upstream FLORES+ provenance; source alignment not used as a main semantic comparison |

Each natural item has five variants: Devanagari, Urdu, human Roman, uroman Roman,
and shuffled native words. Within each source language, 200 items calibrate unit
selection and 800 evaluate representation alignment. All variants stay in one split.
Natural-language origin is not itself a register label.

mLAMA prompts use a fixed English instruction and four English answer candidates.
All seven renderings of a fact share exactly the same candidates and candidate order.
This estimates recognition under a controlled output alphabet, not unrestricted
multilingual factual generation. The native Hindi and Urdu statements can differ
lexically; script effects are estimated within each of those source statements.
Rows with multiple observed objects per subject/relation were excluded. Incompleteness
of the source can still leave ambiguously correct alternatives. Facts are historical
benchmark labels and have not been refreshed against present-day world knowledge.

The arithmetic vocabulary manipulation changes one template expression (yog versus
majmua) and is therefore a narrow lexical manipulation. The published lexical pairs
provide a broader semantic match but include different parts of speech and polysemy.
No result from either resource alone establishes a general hierarchy of script and
linguistic structure.

Machine transliteration: adapted inference for `ltrc/python-hutrans` revision
`eeeee1c6984b5bdb38f3af17d19eeb921b5784ca`. Changes repair Python 2 byte/string handling
and substitute vectorized Viterbi decoding. The adapter uses modern wxconv; it is an
adaptation rather than a bit-for-bit reproduction of the old executable.
uroman 1.3.1.1 supplies deterministic Roman variants; these are not informal human
spellings. Compare them separately from Dakshina's human Roman text.

Source links:
- https://github.com/google-research-datasets/dakshina
- https://github.com/norakassner/mlama
- https://huggingface.co/datasets/cis-lmu/m_lama
- https://github.com/google-research/google-research/tree/master/distinguishing_romanized_hindi_urdu
- https://github.com/loadthecode0/multilingual-interpretability
- https://github.com/ltrc/python-hutrans

Release status: this card describes the development data. What the public repository
includes, what it leaves out, and the terms for each part are in DATA.md.

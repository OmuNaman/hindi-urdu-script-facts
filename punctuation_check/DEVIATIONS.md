# Follow-up implementation record

2026-09-30: Input preparation failed before writing any prepared data because an intermediate visual reading confused the two full-stop glyphs. Explicit code-point inspection confirmed the planned U+0964 Hindi and U+06D4 Urdu endings. Corrected the assertion and added a test before the execution commit. No model outcome was available.

2026-09-30: All five committed inference runs completed and all original-score parity checks had zero error. The first local analysis invocation stopped before reading any result or writing any summary due to an invalid Python encoding alias, `utf8-sig`. Replaced it with `utf-8-sig`. Allowed an existing empty output directory from that failure, while still refusing any populated directory. No estimand, seed, statistic, cohort or model code changed.

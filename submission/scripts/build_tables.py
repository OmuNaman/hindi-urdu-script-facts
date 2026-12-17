"""Format frozen estimates as LaTeX tables; never fit or recompute statistics.

Run from any directory. Percent conversion and decimal display rounding are the
only arithmetic applied to source cells. Every rendered source cell is traced.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "submission/latex/tables"
TRACE = ROOT / "submission/trace/tables_evidence.csv"
V5 = "reports/revision-v5/tables/"
V6 = "reports/revision-v6/tables/"
MODELS = ["Qwen--Qwen3-8B", "Qwen--Qwen3-8B-Base", "meta-llama--Llama-3.1-8B", "google--gemma-2-9b", "sarvamai--sarvam-1"]
MODEL_LABELS = dict(zip(MODELS, ["Qwen3", "Qwen3 Base", "Llama 3.1", "Gemma 2", "Sarvam 1"]))
MODEL_LABELS.update({"google/gemma-2-2b": "Gemma 2 2B", "meta-llama/Llama-3.2-1B": "Llama 3.2 1B"})
LANG = {"hi": "Hindi", "ur": "Urdu", "Hindi": "Hindi", "Urdu": "Urdu"}
TARGET = {"roman": "Roman", "urdu": "Urdu script", "deva": "Devanagari", "direction": "Direction"}
DONOR = {"deva": "Devanagari", "same_script": "Same", "unrelated": "Unrelated"}
VARIANT = {"human": "Human Roman", "diacritics": "ICU diacritics", "ascii": "ICU ASCII", "uroman": "uroman"}
TRANSFORM = {"raw": "Raw", "both6": "Corrected", "both6_transfer": "Intact-fitted"}
PRED = {"baseline": "B", "native_confidence": "N", "native_confidence_raw": "N+raw", "native_confidence_corrected": "N+corr.", "both_side_confidence": "Both"}
PRED_ORDER = list(PRED)
EXCLUDED = {(r["source_file"].replace("\\", "/"), int(r["source_csv_line"])) for r in csv.DictReader((ROOT / "submission/planning/excluded_cells.csv").open(encoding="utf-8-sig"))}
EVIDENCE: list[dict] = []
MANIFEST: list[dict] = []


def esc(value):
    return str(value).translate(str.maketrans({"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#", "$": r"\$", "{": r"\{", "}": r"\}"}))


def load(relative):
    p = ROOT / relative
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    rows = []
    with p.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r.update(_file=relative, _line=reader.line_num, _sha=digest)
            if (relative, reader.line_num) not in EXCLUDED:
                rows.append(r)
    return rows


def order(r):
    m = r.get("model", "")
    return (MODELS.index(m) if m in MODELS else 0, r.get("language", ""), r.get("target", ""))


def groups(rows, *fields):
    result = defaultdict(list)
    for r in rows:
        result[tuple(r[f] for f in fields)].append(r)
    return result


@dataclass
class Cell:
    text: str
    refs: list[dict]


def ref(r, column, formatted, conversion="identity"):
    return dict(source_file=r["_file"], source_csv_line=r["_line"], source_column=column,
                original_value=r.get(column, ""), formatted_value=formatted, conversion=conversion,
                source_sha256=r["_sha"], row_key=json.dumps({k: v for k, v in r.items() if not k.startswith("_")}, sort_keys=True))


def text(r, column, mapping=None):
    original = r.get(column, "")
    rendered = mapping.get(original, original) if mapping else original
    return Cell(esc(rendered), [ref(r, column, rendered, "label mapping" if mapping else "identity")])


def num(r, column, digits=3, percent=False):
    original = r.get(column, "")
    if original == "":
        return Cell("---", [ref(r, column, "missing")])
    value = Decimal(original) * (Decimal(100) if percent else Decimal(1))
    rendered = f"{value:.{digits}f}"
    if rendered.startswith("-") and Decimal(rendered) == 0:
        rendered = rendered[1:]
    return Cell("$" + rendered + "$", [ref(r, column, rendered, ("multiply by 100; " if percent else "") + f"round to {digits} decimals")])


def ci(r, value="mean", lo="lo", hi="hi", digits=3, percent=False):
    if r.get(value, "") == "":
        return num(r, value, digits, percent)
    a, b, c = [num(r, col, digits, percent) for col in [value, lo, hi]]
    return Cell("$" + a.text.strip("$") + r"\,[" + b.text.strip("$") + "," + c.text.strip("$") + "]$", a.refs + b.refs + c.refs)


def literal(value):
    return Cell(value, [])


def model(r):
    return text(r, "model", MODEL_LABELS)


def missing():
    return literal("---")


class Table:
    def __init__(self, name, headers, caption, alignment=None):
        self.name, self.headers, self.caption = name, headers, caption
        self.alignment = alignment or "l" + "c" * (len(headers) - 1)
        self.rows = []

    def header_ref(self, column, cell):
        for source in cell.refs:
            EVIDENCE.append(dict(table_file=f"latex/tables/{self.name}.tex", table_row=0, table_column=column,
                                 cell_description=f"{self.name}: header, {self.headers[column-1]}",
                                 rendered_cell=self.headers[column-1], **source))

    def add(self, *cells):
        assert len(cells) == len(self.headers), (self.name, len(cells), len(self.headers))
        self.rows.append([c.text for c in cells])
        for j, cell in enumerate(cells, 1):
            for source in cell.refs:
                EVIDENCE.append(dict(table_file=f"latex/tables/{self.name}.tex", table_row=len(self.rows), table_column=j,
                                     cell_description=f"{self.name}: row {len(self.rows)}, {self.headers[j-1]}",
                                     rendered_cell=cell.text, **source))

    def group(self, cell):
        rendered = r"\multicolumn{" + str(len(self.headers)) + r"}{@{}l}{\textbf{" + cell.text + "}}"
        self.rows.append([rendered])
        for source in cell.refs:
            EVIDENCE.append(dict(table_file=f"latex/tables/{self.name}.tex", table_row=len(self.rows), table_column=1,
                                 cell_description=f"{self.name}: model group header", rendered_cell=rendered, **source))

    def save(self):
        content = [r"\begin{tabular}{@{}" + self.alignment + r"@{}}", r"\toprule",
                   " & ".join(self.headers) + r" \\", r"\midrule"]
        content += [" & ".join(row) + r" \\" for row in self.rows]
        content += [r"\bottomrule", r"\end{tabular}"]
        (OUT / (self.name + ".tex")).write_text("\n".join(content) + "\n", encoding="utf-8")
        MANIFEST.append(dict(file=self.name + ".tex", rows=len(self.rows), columns=self.headers,
                             caption_draft=self.caption, preferred_font_size_pt=9,
                             sources=sorted({r["source_file"] for r in EVIDENCE if r["table_file"] == f"latex/tables/{self.name}.tex"})))


def main_prediction():
    rows = load(V6 + "native_confidence_prediction.csv")
    rows = [r for r in rows if r["dataset"] == "original_all" and r["outcome"] == "agreement"]
    by = {(r["model"], r["variant"]): r for r in rows}
    t = Table("prediction_main", ["Model", "Native AUC", r"$\Delta$ raw", r"$\Delta$ corrected", r"$\Delta$ both-side"],
              "Cosine adds predictive information beyond the surface-plus-native-confidence model. The three increments are paired AUC changes relative to that model, with entity-bootstrap intervals conditional on fitted out-of-fold predictions. Both-side confidence is a comparison, not a guaranteed upper bound. Original uroman cohort; mean-pooled cosines from all layers form each cosine feature block.")
    for m in MODELS:
        n = by[m, "native_confidence"]
        t.add(model(n), num(n, "auc"), *[ci(by[m, v], "delta_auc", "delta_auc_low", "delta_auc_high") for v in ["native_confidence_raw", "native_confidence_corrected", "both_side_confidence"]])
    t.save()


def causal():
    rows = sorted(load(V6 + "causal_primary_with_ceiling.csv"), key=order)
    t = Table("causal_controls", ["Model", "$n$", "Control margin [interval]", "One-sided lower", "Pass"],
              "All same-intervention positive controls pass on Devanagari recipients. Control is same-script minus unrelated donor, averaged within each fact over the registered layer window.")
    for r in rows:
        t.add(model(r), num(r, "control_n", 0), ci(r, "control_mean", "control_lo", "control_hi"), num(r, "control_lower_one_sided"), text(r, "control_pass", {"True": "Yes", "False": "No"}))
    t.save()
    for target in ["roman", "urdu"]:
        t = Table("causal_primary_" + target, ["Model", "Gain [interval]", "Holm $p$", "Confirmed", "Ceiling share (\\%)"],
                  f"Registered {TARGET[target]}-target margin gain from a Devanagari rather than same-script donor. Confirmation also requires the positive control. Ceiling ratios are descriptive; Sarvam Urdu is omitted because the whole-span effect denominator is small. Intervals are two-sided; decisions use the registered one-sided procedure.")
        for r in rows:
            ceiling = missing() if target == "urdu" and r["model"] == MODELS[-1] else ci(r, target + "_ceiling_gain_share_of_ceiling", target + "_ceiling_lo", target + "_ceiling_hi", 1, True)
            t.add(model(r), ci(r, target + "_mean", target + "_lo", target + "_hi"), num(r, target + "_holm_p", 4), text(r, target + "_confirmed", {"True": "Yes", "False": "No"}), ceiling)
        t.save()
    t = Table("causal_multiplicity", ["Model", "Roman: within", "Roman: all", "Urdu: within", "Urdu: all"],
              "Saved one-sided primary-test p-values under Holm correction within each model's two targets and, as a pre-specified sensitivity, across all ten model-target tests. The positive-control gate is unchanged. These are adjusted p-values rather than effect intervals.")
    for r in rows:
        t.add(model(r), *[num(r, col, 4) for col in ["roman_holm_p", "roman_holm10_p", "urdu_holm_p", "urdu_holm10_p"]])
    t.save()
    rows = load(V6 + "donor_context_subject.csv")
    for target in ["roman", "urdu"]:
        by = {(r["model"], r["check"]): r for r in rows if r["target"] == target}
        t = Table("donor_controls_" + target, ["Model", "$n$", "Context [interval]", "Subject [interval]"],
                  f"Exploratory subject and context contrasts for {TARGET[target]} targets use the same subject-swapped recipients and fixed layer window. Context compares unrelated Devanagari versus unrelated same-script donors. Subject compares correct-subject versus unrelated Devanagari donors.")
        for m in MODELS:
            r = by[m, "context"]
            t.add(model(r), num(r, "n", 0), ci(r), ci(by[m, "subject"]))
        t.save()
    rows = load(V6 + "net_accuracy_effect.csv")
    for target in ["roman", "urdu"]:
        selected = [r for r in rows if r["target"] == target]
        by = {(r["model"], r["donor"], r["metric"]): r for r in selected}
        t = Table("clean_accuracy_" + target, ["Model", "Donor", "$n$", "Before (\\%)", "After (\\%)", "Net pp [interval]"],
                  f"Clean-recipient {TARGET[target]} accuracy averages over the fixed layer window on all facts, including harm to already-correct answers. Paired fact-bootstrap intervals accompany the net percentage-point change.")
        h = Table("clean_harm_" + target, ["Model", "Donor", "$n$ wrong", "Rescued (\\%) [interval]", "$n$ right", "Harmed (\\%) [interval]"],
                  "Clean-recipient benefit and harm have different conditioning sets. Rescue here includes every initially wrong fact; it is distinct from the Devanagari-right conditional-rescue table. Layer-window averages and fact-bootstrap intervals are retained.")
        for m in MODELS:
            for donor in ["same_script", "deva", "unrelated"]:
                r = by[m, donor, "net_accuracy_change"]
                t.add(model(r), text(r, "donor", DONOR), num(r, "all_fact_n", 0), num(r, "baseline_accuracy", 1, True), num(r, "patched_accuracy_window_mean", 1, True), ci(r, digits=1, percent=True))
                a, b = by[m, donor, "rescue_all_wrong"], by[m, donor, "harm_already_correct"]
                h.add(model(a), text(a, "donor", DONOR), num(a, "n", 0), ci(a, digits=1, percent=True), num(b, "n", 0), ci(b, digits=1, percent=True))
        t.save(); h.save()
    rows = load(V5 + "causal_rescue.csv")
    for target in ["roman", "urdu"]:
        t = Table("conditional_rescue_" + target, ["Model", "Donor", "Eligible $n$", "Rescue (\\%) [interval]"],
                  f"Conditional clean-recipient rescue for {TARGET[target]} targets includes only facts initially wrong in the target and right in Devanagari. Donors are compared on the same eligible facts. Rates are averaged over the fixed layer window.")
        for r in sorted([r for r in rows if r["target"] == target and r["recipient"] == "clean" and r["metric"] == "rescue_rate"], key=lambda r: (order(r), list(DONOR).index(r["donor"]))):
            t.add(model(r), text(r, "donor", DONOR), num(r, "n", 0), ci(r, digits=1, percent=True))
        t.save()
    rows = load(V5 + "causal_secondary.csv")
    for metric, rr in groups(rows, "metric").items():
        name = metric[0]
        t = Table("causal_secondary_" + name, ["Model", "Target", "Threshold", "$n$", "Effect [interval]"],
                  "Registered secondary analysis, outside the confirmation rule. Threshold applies to the target-specific clean-minus-corrupt margin. All effects retain within-fact fixed-window averaging.")
        for r in sorted(rr, key=order):
            t.add(model(r), text(r, "target", TARGET), num(r, "threshold", 2), num(r, "n", 0), ci(r))
        t.save()
    rows = load(V5 + "causal_whole_span_ceiling.csv")
    for target in ["deva", "roman", "urdu"]:
        t = Table("whole_span_" + target, ["Model", "Subset", "Threshold", "$n$", "Effect [interval]"],
                  "Whole-subject-span same-script patching is a descriptive ceiling, not the last-token positive control. Raw-margin effects are relative to the unrelated donor; net recovery rows use the recorded denominator filter.")
        chosen = [r for r in rows if r["target"] == target and r["subset"] == "all"]
        for r in sorted(chosen, key=order):
            t.add(model(r), text(r, "metric", {"raw_margin_minus_unrelated": "Raw margin", "net_recovery": "Net recovery"}), num(r, "threshold", 2), num(r, "n", 0), ci(r))
        t.save()


def rendering():
    behavior = load(V5 + "retained_v3_behavior_accuracy.csv")
    b = Table("behavior_seven_conditions", ["Model", "Source", "Script", "$n$", "Accuracy (\\%)"],
              "All seven original factual-recognition conditions are shown as frozen point estimates. Absolute-accuracy confidence intervals are withheld because preserved analysis passes report different intervals for identical estimates; none was selected silently. The paired rendering improvements and gap-closure intervals are reported separately. English is the shared English condition, not a third source-language register.")
    for r in sorted([r for r in behavior if r["subset"] == "all" and r["variant"] != "roman_lexicon_v3"], key=order):
        b.add(model(r), text(r, "language", {**LANG, "en": "English"}), text(r, "variant", {"deva": "Devanagari", "urdu": "Urdu script", "roman": "uroman", "english": "English"}), num(r, "n", 0), num(r, "estimate", 1, True))
    b.save()
    rows = load(V5 + "rendering_gap_closure.csv")
    for lang in ["hi", "ur"]:
        by = {(r["model"], r["subset"], r["metric"]): r for r in rows if r["language"] == lang}
        t = Table("rendering_gaps_" + lang, ["Model", "Subset", "$n$", "Residual gap pp [interval]", "Share closed (\\%) [interval]"],
                  f"{LANG[lang]}-source recognition gaps use saved paired entity-bootstrap estimates. Residual gap is native minus word-composed accuracy; share closed is (word-composed minus uroman)/(native minus uroman). Absolute-accuracy intervals duplicated across different analysis passes are not shown. Sarvam Urdu ratios are omitted and intervals are not clipped.")
        for m in MODELS:
            for subset in ["all", "fully_attested"]:
                r = by[m, subset, "residual_gap"]
                share = missing() if lang == "ur" and m == MODELS[-1] else ci(by[m, subset, "share_closed"], digits=1, percent=True)
                t.add(model(r), text(r, "subset", {"all": "All", "fully_attested": "Attested"}), num(r, "n", 0), ci(r, digits=1, percent=True), share)
        t.save()


def donor_strength_and_denominators():
    rows = load(V5 + "causal_donor_strength.csv")
    selected = [r for r in rows if r["cohort"] == "fresh" and r["outcome"] == "raw_margin_gain"]
    t = Table("donor_strength", ["Model", "Target", "$n$", "Unadjusted slope [interval]", "Relation-adjusted [interval]"],
              "Pre-specified descriptive donor-strength regressions on the fresh cohort, outside the confirmatory decision. The response is the Devanagari-minus-same-script raw-margin gain; the predictor is clean Devanagari minus clean target margin. Both unadjusted and relation-adjusted slopes use the saved fact-bootstrap intervals. This is not the later post-hoc rendering-quality regression.")
    for key, rr in groups(selected, "model", "target").items():
        by = {r["relation_adjusted"]: r for r in rr}; r = by["False"]
        t.add(model(r), text(r, "target", TARGET), num(r, "n", 0), ci(r, "slope"), ci(by["True"], "slope"))
    t.save()
    rows = load(V5 + "causal_denominators.csv")
    t = Table("causal_denominator_diagnostics", ["Model", "Target", "$n_{D>0.5}$", "$n_{D>0.05}$", r"$D_{\min}$", r"$D_{\mathrm{median}}$", r"$D_{\max}$", r"$n_{D\leq0}$"],
              "Clean-minus-corrupt margin D before patching is shown for each model and target. Eligibility counts apply separately to each target in the secondary net-recovery analyses; every primary raw-margin test retains all selected facts. Minimum, median, maximum and nonpositive counts are copied from the saved diagnostic rows, not recomputed. These are denominator differences, not separate clean and corrupt margin estimates.")
    for key, rr in groups(rows, "model", "target").items():
        by = {r["threshold"]: r for r in rr}; r = by["0.5"]
        if not t.rows:
            t.header_ref(3, num(r, "threshold", 1)); t.header_ref(4, num(by["0.05"], "threshold", 2))
        t.add(model(r), text(r, "target", TARGET), num(r, "n_eligible", 0), num(by["0.05"], "n_eligible", 0), num(r, "minimum"), num(r, "median"), num(r, "maximum"), num(r, "negative_or_zero", 0))
    t.save()


def remaining_rendering_tables():
    rows = load(V5 + "retained_v3_rendering_comparison.csv")
    t = Table("rendering_paired_improvement", ["Model", "Source", "Subset", "$n$", "Gain pp [interval]"],
              "Word-composed Roman versus uroman questions improve recognition on the same facts. These unique paired improvements do not reuse disputed absolute-accuracy intervals. Attested means every question word is covered; questions are machine-composed.")
    for r in sorted([r for r in rows if r["metric"] == "difference" and r["variant"] == "word_minus_uroman"], key=order):
        t.add(model(r), text(r, "language", LANG), text(r, "subset", {"all": "All", "attested": "Attested"}), num(r, "n", 0), ci(r, "estimate", "low", "high", 1, True))
    t.save()
    rows = load(V6 + "rendering_quality_slopes.csv")
    t = Table("quality_slopes", ["Model", "Target", "$n$", "Slope [interval]"],
              "Exploratory relation-adjusted donor-gain slopes use Roman word-attestation share and Urdu inter-tool character error rate. Only the designated primary proxies are shown here. Intervals resample facts; proxy quality is not human validation.")
    for r in sorted([r for r in rows if r["primary_proxy"] == "True"], key=order):
        t.add(model(r), text(r, "target", TARGET), num(r, "n", 0), ci(r, "slope"))
    t.save()
    rows = load(V5 + "causal_rendering_strata.csv")
    for target in ["roman", "urdu"]:
        t = Table("causal_quality_strata_" + target, ["Model", "Quality stratum", "$n$", "Gain [interval]"],
                  f"Descriptive {TARGET[target]} strata use full-question word attestation (Roman) or automatic transliteration agreement (Urdu script). The yes-minus-no contrast is a different estimand from either subgroup mean.")
        for r in sorted([r for r in rows if r["target"] == target], key=order):
            t.add(model(r), text(r, "value", {"True": "Yes", "False": "No", "true_minus_false": "Yes minus no"}), num(r, "n", 0), ci(r))
        t.save()


def unit_tables():
    rows = load(V5 + "v5_reference_all_languages.csv")
    for i, (m, rr) in enumerate(groups([r for r in rows if r["variant"] == "diacritics" and r["published_digitized"] != ""], "model").items(), 1):
        assert len(rr) == 20
        t = Table(f"reproduction_bars_{i}", ["Language", "Comparison", "Published", "Reproduced [interval]", "Difference"],
                  f"Published raw-neuron bars and reproduced values for {MODEL_LABELS[m[0]]}. References were extracted from PDF vector coordinates before reference inference. Diacritics, full language panel, released selector. The failed original ASCII-primary gate is separately disclosed.")
        for r in rr:
            t.add(text(r, "language"), text(r, "comparison", {"native": "Native", "english": "English"}), num(r, "published_digitized", 6), ci(r, "jaccard", "lower", "upper", 6), num(r, "difference", 8))
        t.save()


def compact_unit_sensitivities():
    """Curated pivot views: all fractions, three contrasts, two reference models.

    Spanish and strict-copy repetitions remain in the complete snippets and
    source CSVs; primary paired tables retain the strict-copy comparison.
    """
    for family, filename in [("selection", "factorial_all_settings.csv"), ("panel", "panel9_minus11.csv")]:
        rows = load(V6 + filename)
        rows = [r for r in rows if r["identity"] == "actual_icu" and r["language"] in ["Hindi", "Urdu", "English"] and (family != "selection" or r["panel_size"] == "11")]
        for variant in ["diacritics", "ascii"]:
            headers = ["Fraction (\\%)", "Language", "Target-only", "Background", "Both"]
            if family != "panel": headers.insert(0, "Model")
            t = Table(f"unit_{family}_compact_{variant}", headers,
                      f"{'Full-panel selected-unit overlap across selection fractions' if family == 'selection' else 'Nine-minus-eleven-panel selected-unit overlap across selection fractions'}; ICU {variant}. Both reference models and the Hindi, Urdu and actual-English controls are shown. Excluded ASCII target-only descendants are dashes. Spanish and copied-English repetitions remain in the complete machine-readable tables; the primary paired tables retain copied-English controls. All contrasts and intervals are saved estimates.")
            last_model = None
            for key, rr in groups([r for r in rows if r["variant"] == variant], "model", "fraction", "language").items():
                r = rr[0]; by = {x["condition"]: x for x in rr}
                cells = [num(r, "fraction", 1, True), text(r, "language"), *[ci(by[c], "value", "lower", "upper") if c in by else missing() for c in ["target_only", "background_only", "both"]]]
                if family == "panel":
                    if r["model"] != last_model:
                        t.group(model(r)); last_model = r["model"]
                else: cells.insert(0, model(r))
                t.add(*cells)
            t.save()


def remaining_unit_tables():
    rows = load(V6 + "four_row_comparison.csv")
    t = Table("four_row_comparison", ["Model", "Source", "Row", "Overlap [interval]"],
              "Rows are published reference; released code on FLORES+; released code on Dakshina human Roman; adapted selector on the same Dakshina counts. The two matched selectors agree. Published vector-digitized points have no bootstrap interval.")
    for r in rows:
        value = num(r, "value") if r["row"] == "1" else ci(r, "value", "lower", "upper")
        t.add(model(r), text(r, "language"), num(r, "row", 0), value)
    t.save()
    rows = load(V6 + "romanizer_comparison.csv")
    for i, (m, rr) in enumerate(groups(rows, "model").items(), 1):
        by = {(r["language"], r["variant"], r["condition"]): r for r in rr}
        t = Table(f"romanizers_{i}", ["Source", "Roman version", "Target-only [interval]", "Both-changed [interval]"],
                  f"Matched native Dakshina sentences under alternative Roman renderings for {MODEL_LABELS[m[0]]}. Saved sentence-bootstrap intervals refit the selector. Human Roman is upstream sentence-level attestation, not newly written questions.")
        for lang in ["Hindi", "Urdu"]:
            for v in VARIANT:
                r = by[lang, v, "target_only"]
                t.add(text(r, "language"), text(r, "variant", VARIANT), ci(r, "value", "lower", "upper"), ci(by[lang, v, "both"], "value", "lower", "upper"))
        t.save()
    rows = load(V6 + "row2_to4_bridge.csv")
    cmap = {"source_only_from_row2": "Source only", "ascii_romanizer_only_from_row2": "ASCII only", "human_vs_diacritics_matched_source": "Human minus ICU, matched", "panel9_vs11_matched_human": "Panel: nine minus eleven", "adaptation_vs_released_matched_human": "Adapted minus released", "row4_minus_row2": "Total: row four minus two"}
    for i, (m, rr) in enumerate(groups(rows, "model").items(), 1):
        t = Table(f"unit_bridge_{i}", ["Source", "Contrast", "Difference [interval]"],
                  f"Saved paired both-changed pipeline contrasts for {MODEL_LABELS[m[0]]}. Human-versus-ICU intervals apply to both-changed, not target-only. Ordered bridge steps are not independent causal effects.")
        for r in rr:
            t.add(text(r, "language"), text(r, "contrast", cmap), ci(r, "value", "lower", "upper"))
        t.save()
    for paired, filename in [(False, "factorial_all_settings.csv"), (True, "factorial_minus_english_all_settings.csv")]:
        rows = load(V6 + filename)
        groupkeys = ["model", "variant", "panel_size"] + (["english_control"] if paired else [])
        for i, (key, rr) in enumerate(groups(rows, *groupkeys).items(), 1):
            suffix = "paired" if paired else "factorial"
            t = Table(f"unit_{suffix}_sensitivity_{i:02}", ["Fraction (\\%)", "Language", "Target-only [interval]", "Background [interval]", "Both [interval]"],
                      f"{'Paired differences from English' if paired else 'Selected-unit overlap'}; model={MODEL_LABELS[key[0]]}; romanizer={key[1]}; panel={key[2]}; control={key[3] if paired else 'actual and strict copied English'}. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.")
            rowgroups = groups(rr, "fraction", "language", *([] if paired else ["identity"]))
            for rk, cellrows in rowgroups.items():
                lookup = {r["condition"]: r for r in cellrows}; r = cellrows[0]
                lang = text(r, "language")
                if not paired and r["identity"] == "strict_copied_english":
                    lang = Cell("English (copy)", lang.refs + text(r, "identity").refs)
                t.add(num(r, "fraction", 1, True), lang, *[ci(lookup[c], "value", "lower", "upper") if c in lookup else missing() for c in ["target_only", "background_only", "both"]])
            t.save()
    rows = load(V6 + "factorial_primary.csv")
    t = Table("factorial_primary", ["Model", "Language", "Target-only [interval]", "Background [interval]", "Both [interval]"],
              "The full-panel diacritics factorial separates target and background changes. Main rows use actual ICU English, whose text is unchanged in this condition. Strict copied-English and all permitted selection/panel sensitivities are separate.")
    for key, rr in groups([r for r in rows if r["identity"] == "actual_icu"], "model", "language").items():
        by = {r["condition"]: r for r in rr}; r = rr[0]
        t.add(model(r), text(r, "language"), *[ci(by[c], "value", "lower", "upper") for c in ["target_only", "background_only", "both"]])
    t.save()
    rows = load(V6 + "factorial_minus_english_primary.csv")
    for i, (m, rr) in enumerate(groups(rows, "model").items(), 1):
        t = Table(f"factorial_primary_paired_{i}", ["Language", "English control", "Target-only [interval]", "Background [interval]", "Both [interval]"],
                  f"Paired language-minus-English differences for {MODEL_LABELS[m[0]]}, full-panel ICU diacritics and the primary selection fraction. Intervals preserve joint sentence resampling.")
        for key, sr in groups(rr, "language", "english_control").items():
            by = {r["condition"]: r for r in sr}; r = sr[0]
            t.add(text(r, "language"), text(r, "english_control", {"actual_icu": "Actual", "strict_copied_english": "Copied"}), *[ci(by[c], "value", "lower", "upper") for c in ["target_only", "background_only", "both"]])
        t.save()
    rows = load(V6 + "panel9_minus11.csv")
    for i, (key, rr) in enumerate(groups(rows, "model", "variant").items(), 1):
        t = Table(f"unit_panel_difference_{i}", ["Fraction (\\%)", "Language", "Target-only [interval]", "Background [interval]", "Both [interval]"],
                  f"Saved nine-minus-eleven-panel differences; model={MODEL_LABELS[key[0]]}; romanizer={key[1]}. Excluded actual-English ASCII descendants are dashes. Strict copied controls remain separate.")
        for rk, sr in groups(rr, "fraction", "language", "identity").items():
            by = {r["condition"]: r for r in sr}; r = sr[0]
            lang = text(r, "language")
            if r["identity"] == "strict_copied_english":
                lang = Cell("English (copy)", lang.refs + text(r, "identity").refs)
            t.add(num(r, "fraction", 1, True), lang, *[ci(by[c], "value", "lower", "upper") if c in by else missing() for c in ["target_only", "background_only", "both"]])
        t.save()


def retrieval():
    rows = load(V5 + "retained_v3_geometry_selected.csv")
    selected = [r for r in rows if r["metric"] == "r1" and r["direction"] == "symmetric" and r["transform"] in ["raw", "both6"] and r["selection"] == "calibration"]
    for i, m in enumerate(MODELS, 1):
        rr = [r for r in selected if r["model"] == m]
        t = Table(f"retrieval_grid_{i}", ["Source", "Script pair", "Raw layer", "Raw R@1 (\\%)", "Corr. layer", "Corr. R@1 (\\%)"],
                  f"Full three-pair symmetric retrieval grid for {MODEL_LABELS[m]}. Raw and corrected retrieval each use their own calibration-selected layer; they are not compared at a common fixed layer in this grid. This differs from the shared-intact-layer surface-control comparison. Saved article-cluster intervals are retained.")
        for key, sr in groups(rr, "language", "pair").items():
            by = {r["transform"]: r for r in sr}; a, b = by["raw"], by["both6"]
            t.add(text(a, "language", LANG), text(a, "pair", {"deva-urdu": "D--U", "deva-roman": "D--R", "urdu-roman": "U--R"}), num(a, "layer", 0), ci(a, "estimate", "low", "high", 1, True), num(b, "layer", 0), ci(b, "estimate", "low", "high", 1, True))
        t.save()
    rows = load(V5 + "retrieval_strong_controls.csv")
    conditions = {"intact": "Intact", "within_word": "Within-word", "sentence_shuffled": "Sentence-wide", "random_same_length": "Random same-length", "input_embeddings": "Input embeddings"}
    chosen = [r for r in rows if r["direction"] == "symmetric" and r["metric"] == "r1" and r["transform"] in TRANSFORM and r["condition"] in conditions]
    for i, m in enumerate(MODELS, 1):
        t = Table(f"retrieval_controls_{i}", ["Source", "Transform", "Condition", "Layer", "R@1 (\\%) [interval]"],
                  f"Surface controls for {MODEL_LABELS[m]} use symmetric recall and a shared intact-corrected-calibration layer, except input embeddings. Corrected refits calibration means and masks within each perturbation; intact-fitted transfers the original correction. Saved article-cluster intervals are retained.")
        for r in [r for r in chosen if r["model"] == m]:
            t.add(text(r, "language", LANG), text(r, "transform", TRANSFORM), text(r, "condition", conditions), num(r, "layer", 0), ci(r, "estimate", "low", "high", 1, True))
        t.save()
    for i, lang in enumerate(["hi", "ur"], 1):
        t = Table(f"retrieval_transfer_compact_{i}", ["Model", "Source", "Condition", "Condition-fitted", "Intact-fitted"],
                  f"{LANG[lang]} symmetric recall at rank one, in percent, compares correction fitted to each perturbation's calibration inputs with the intact calibration correction transferred unchanged. Both use the same layer selected once on intact corrected calibration retrieval. Brackets contain the saved article-bootstrap intervals; these are separate intervals for each estimate, not a paired difference test.")
        subset = [r for r in chosen if r["language"] == lang and r["condition"] in ["within_word", "sentence_shuffled", "random_same_length"] and r["transform"] in ["both6", "both6_transfer"]]
        for key, rr in sorted(groups(subset, "model", "language", "condition").items(), key=lambda item: (MODELS.index(item[0][0]), ["within_word", "sentence_shuffled", "random_same_length"].index(item[0][2]))):
            by = {r["transform"]: r for r in rr}
            a, b = by["both6"], by["both6_transfer"]
            assert a["layer"] == b["layer"], (key, a["layer"], b["layer"])
            t.add(model(a), text(a, "language", LANG), text(a, "condition", conditions), ci(a, "estimate", "low", "high", 1, True), ci(b, "estimate", "low", "high", 1, True))
        t.save()
    rows = load(V5 + "cross_script_paraphrase_retrieval.csv")
    chosen = [r for r in rows if r["metric"] == "r1" and r["subset"] == "critic_accepted" and r["selection"] == "shared_corrected_layer" and r["transform"] in ["raw", "both6"]]
    for lang in ["hi", "ur"]:
        t = Table("paraphrase_retrieval_" + lang, ["Model", "Transform", "Condition", "Layer", "$n$", "Pool", "R@1 (\\%) [interval]"],
                  f"{LANG[lang]} generated and automatically filtered paraphrases. Both changes means a native-script paraphrase query retrieving its Roman original from the candidate pool; script-only and rewording-only controls are retained. Raw and corrected retrieval both use the layer selected by symmetric recall on intact corrected calibration data, shown explicitly. These raw scores therefore differ from the transform-specific layer comparison in the lower-overlap table. No human validation was performed.")
        for r in sorted([r for r in chosen if r["language"] == lang], key=order):
            t.add(model(r), text(r, "transform", TRANSFORM), text(r, "condition", {"both": "Both", "script_only": "Script", "rewording_only": "Rewording"}), num(r, "layer", 0), num(r, "n", 0), num(r, "candidates", 0), ci(r, digits=1, percent=True))
        t.save()
    rows = load(V6 + "low_overlap_paraphrase_retrieval.csv")
    for lang in ["hi", "ur"]:
        t = Table("paraphrase_lower_overlap_" + lang, ["Model", "Transform", "Layer", "Subset", "$n$", "R@1 (\\%) [interval]"],
                  f"{LANG[lang]} native-script paraphrase queries retrieve their Roman originals, comparing the lower-overlap half with all accepted generated paraphrases. Each transform uses its own layer selected by symmetric recall on intact calibration data; that layer is held fixed across the two subsets. This differs from the common corrected-calibration layer used for raw and corrected scores in the preceding paraphrase table. Saved candidate pools are preserved. Lower overlap is relative to this generated set, not a claim of little lexical overlap.")
        for r in sorted([r for r in rows if r["language"] == lang and r["metric"] == "r1" and r["condition"] == "both"], key=order):
            t.add(model(r), text(r, "transform", TRANSFORM), num(r, "layer", 0), text(r, "subset", {"all_accepted": "All accepted", "low_overlap_half": "Lower half"}), num(r, "n", 0), ci(r, digits=1, percent=True))
        t.save()
    rows = load(V6 + "paraphrase_overlap_distribution.csv")
    t = Table("paraphrase_word_overlap", ["Source", "$n$", "Lower-half $n$", "Minimum", "Q1", "Median", "Q3", "Maximum"],
              "Generated paraphrases retain substantial word overlap. These are saved multiset-Dice distribution summaries; the lower half is selected within source with fixed tie breaking.")
    for r in rows:
        t.add(text(r, "language", LANG), num(r, "n", 0), num(r, "low_overlap_n", 0), *[num(r, col) for col in ["min", "q25", "median", "q75", "max"]])
    t.save()


def prediction():
    rows = load(V6 + "native_confidence_prediction.csv")
    for key, rr in groups(rows, "dataset", "outcome").items():
        name = "prediction_" + "_".join(key)
        t = Table(name, ["Model", "Features", "AUC [interval]", r"$\Delta$ AUC [interval]", r"$\Delta$ nats [interval]"],
                  f"Dataset={key[0]}, outcome={key[1]}. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.")
        for r in sorted(rr, key=lambda r: (order(r), PRED_ORDER.index(r["variant"]))):
            t.add(model(r), text(r, "variant", PRED), ci(r, "auc", "auc_low", "auc_high"), ci(r, "delta_auc", "delta_auc_low", "delta_auc_high"), ci(r, "delta_nats", "delta_nats_low", "delta_nats_high"))
        t.save()


def compact_revision_tables():
    """Re-layout saved estimates for the short appendix; no new statistics."""
    primary=load(V6+'causal_primary_with_ceiling.csv')
    t=Table('compact_primary',['Model','Control [interval]','Roman gain [interval]','Urdu gain [interval]','Urdu Holm $p$'],'All controls and Roman hypotheses pass; Urdu Llama is not confirmed.')
    for r in primary:
        t.add(model(r),ci(r,'control_mean','control_lo','control_hi'),ci(r,'roman_mean','roman_lo','roman_hi'),ci(r,'urdu_mean','urdu_lo','urdu_hi'),num(r,'urdu_holm_p',4))
    t.save()
    accuracy=load(V6+'net_accuracy_effect.csv');rescue=load(V5+'causal_rescue.csv')
    def one(rr,**kw):
        x=[r for r in rr if all(r[k]==v for k,v in kw.items())];assert len(x)==1,(kw,len(x));return x[0]
    t=Table('compact_accuracy',['Model / target','Before','After','Net pp [interval]',r'Rescue \% [interval]','$n$'],'Clean-recipient accuracy and conditional Devanagari-right rescue, all fixed-window averages.')
    for target in ['roman','urdu']:
        t.group(literal(TARGET[target]+' targets'))
        for m in MODELS:
            r=one(accuracy,model=m,target=target,donor='deva',metric='net_accuracy_change')
            q=one(rescue,model=m,target=target,donor='deva',recipient='clean',metric='rescue_rate')
            t.add(model(r),num(r,'baseline_accuracy',1,True),num(r,'patched_accuracy_window_mean',1,True),ci(r,digits=1,percent=True),ci(q,digits=1,percent=True),num(q,'n',0))
    t.save()
    donors=load(V6+'donor_context_subject.csv')
    t=Table('compact_donors',['Model / target','Subject [interval]','Context [interval]',r'Ceiling share \% [interval]'],'Subject/context contrasts and descriptive share of same-script whole-span effect.')
    for target in ['roman','urdu']:
        t.group(literal(TARGET[target]+' targets'))
        for m in MODELS:
            r=one(donors,model=m,target=target,check='subject');q=one(donors,model=m,target=target,check='context');pr=one(primary,model=m)
            ceiling=missing() if m==MODELS[-1] and target=='urdu' else ci(pr,target+'_ceiling_gain_share_of_ceiling',target+'_ceiling_lo',target+'_ceiling_hi',1,True)
            t.add(model(r),ci(r),ci(q),ceiling)
    t.save()
    rr=load(V6+'romanizer_comparison.csv')
    t=Table('compact_romanizers',['Model / source','Human [interval]','ICU diacritics [interval]','ICU ASCII [interval]'],'Target-only selected-unit overlaps on matched Dakshina sentences.')
    for m in ['google/gemma-2-2b','meta-llama/Llama-3.2-1B']:
        for l in ['Hindi','Urdu']:
            rs=[one(rr,model=m,language=l,condition='target_only',variant=v) for v in ['human','diacritics','ascii']]
            label=Cell(MODEL_LABELS[m]+' / '+l,text(rs[0],'model').refs+text(rs[0],'language').refs)
            t.add(label,*[ci(r,'value','lower','upper') for r in rs])
    t.save()
    # Preserve the original four-row display: its schema is handled by unit_tables.

    rr=load(V6+'four_row_comparison.csv')
    t=Table('compact_fourrows',['Model / source','Reported','FLORES+','Dakshina','Adapted'],'Published / released reference / released matched / adaptation.')
    for m in ['google/gemma-2-2b','meta-llama/Llama-3.2-1B']:
        for l in ['Hindi','Urdu']:
            rs=[one(rr,model=m,language=l,row=str(k)) for k in [1,2,3,4]]
            label=Cell(MODEL_LABELS[m]+' / '+l,text(rs[0],'model').refs+text(rs[0],'language').refs)
            t.add(label,num(rs[0],'value'),*[ci(r,'value','lower','upper') for r in rs[1:]])
    t.save()

    para=load(V5+'cross_script_paraphrase_retrieval.csv');low=load(V6+'low_overlap_paraphrase_retrieval.csv')
    t=Table('compact_paraphrases',['Model','Hindi full','Hindi lower half','Urdu full','Urdu lower half'],'Cross-script paraphrase recall@1 with article-bootstrap intervals; percent.')
    for m in MODELS:
        cells=[]
        for l in ['hi','ur']:
            r=one(para,model=m,language=l,transform='both6',condition='both',subset='critic_accepted',selection='shared_corrected_layer',metric='r1')
            q=one(low,model=m,language=l,transform='both6',condition='both',subset='low_overlap_half',metric='r1')
            cells.extend([ci(r,digits=1,percent=True),ci(q,digits=1,percent=True)])
        t.add(model(r),*cells)
    t.save()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TRACE.parent.mkdir(parents=True, exist_ok=True)
    main_prediction(); causal(); rendering(); remaining_rendering_tables(); donor_strength_and_denominators(); unit_tables(); compact_unit_sensitivities(); remaining_unit_tables(); retrieval(); prediction(); compact_revision_tables()
    assert not any((r["source_file"], r["source_csv_line"]) in EXCLUDED for r in EVIDENCE)
    assert not any(r["source_file"].endswith("rendering_gap_closure.csv") and '"metric": "share_closed"' in r["row_key"] and '"language": "ur"' in r["row_key"] and '"model": "sarvamai--sarvam-1"' in r["row_key"] for r in EVIDENCE)
    with TRACE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(EVIDENCE[0]))
        writer.writeheader(); writer.writerows(EVIDENCE)
    (OUT / "manifest.json").write_text(json.dumps(MANIFEST, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    overview = ["# Generated frozen-result table snippets", "", "Run `submission/scripts/build_tables.py` to format the saved cells. No statistics are fitted or recomputed. Percent conversion and display rounding are recorded in `submission/trace/tables_evidence.csv`.", "", "Snippets contain tabular environments only. The manuscript supplies floats, captions, labels, and font size. They require booktabs; use nine-point type for full-width appendix tables. Source cell lineage includes physical CSV line numbers (header is line one). Captions below are drafts for placement, not manuscript sections.", "", "Excluded ASCII entries are omitted before formatting; affected pivot cells are dashes. No absolute rendering-accuracy intervals are included. Sarvam Urdu rendering and ceiling ratios are omitted.", ""]
    for entry in MANIFEST:
        overview += ["## " + entry["file"], entry["caption_draft"], ""]
    (OUT / "README.md").write_text("\n".join(overview), encoding="utf-8")
    print(json.dumps({"tables": len(MANIFEST), "traced_source_cells": len(EVIDENCE), "excluded_source_rows": len(EXCLUDED)}))


if __name__ == "__main__":
    main()

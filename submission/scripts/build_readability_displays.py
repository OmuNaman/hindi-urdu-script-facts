"""Typeset saved estimates and replot frozen causal curves, without analysis.

The only numeric transformation is multiplication by 100 for percentage display.
No marginal intervals are subtracted, no harm denominator is changed, and the
disputed duplicate absolute rendering intervals are omitted rather than selected.
"""
from __future__ import annotations

import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.text import Text

ROOT = Path(__file__).resolve().parents[2]
TABLE_DIR = ROOT / "submission/latex/tables"
FIG_DIR = ROOT / "submission/latex/figures"
TRACE_DIR = ROOT / "submission/trace"
QA = ROOT / "submission/readability_revision/displays"
MODELS = ["Qwen--Qwen3-8B", "Qwen--Qwen3-8B-Base",
          "meta-llama--Llama-3.1-8B", "google--gemma-2-9b", "sarvamai--sarvam-1"]
LABELS = ["Qwen3", "Qwen3 Base", "Llama 3.1", "Gemma 2", "Sarvam 1"]
KEYS = ["Qwen", "Base", "Llama", "Gemma", "Sarvam"]
V5 = "reports/revision-v5/tables/"
V6 = "reports/revision-v6/tables/"
TABLE_FIELDS = ["table_file", "table_row", "table_column", "cell_description",
                "rendered_cell", "source_file", "source_csv_line", "source_column",
                "original_value", "formatted_value", "conversion", "source_sha256", "row_key"]
FIG_FIELDS = ["figure", "panel", "element", "source_file", "source_sha256",
              "source_line", "source_column", "row_key", "original_value",
              "unit_multiplier", "plotted_value", "formatted_value"]
TABLE_EVIDENCE = []
FIG_EVIDENCE = []
MACROS = []
ROWEND = " " + chr(92) * 2


def read(relative):
    path = ROOT / relative
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [dict(r, _source=relative, _line=str(i), _sha=digest)
                for i, r in enumerate(csv.DictReader(handle), 2)]


def one(rows, **conditions):
    found = [r for r in rows if all(r[k] == str(v) for k, v in conditions.items())]
    assert len(found) == 1, (conditions, len(found))
    return found[0]


def key(row):
    return json.dumps({k: v for k, v in row.items() if not k.startswith("_")}, sort_keys=True)


def value(row, column, decimals=1, scale=1):
    return f"{Decimal(row[column]) * Decimal(str(scale)):.{decimals}f}"


def trace_cell(row, column, formatted, *, file, ri, ci, rendered, conversion="none"):
    TABLE_EVIDENCE.append({
        "table_file": file, "table_row": str(ri), "table_column": str(ci),
        "cell_description": f"{Path(file).stem}: row {ri}, column {ci}",
        "rendered_cell": rendered, "source_file": row["_source"],
        "source_csv_line": row["_line"], "source_column": column,
        "original_value": row[column], "formatted_value": formatted,
        "conversion": conversion, "source_sha256": row["_sha"], "row_key": key(row)})


def number(row, column, *, file, ri, ci, decimals=1, scale=1):
    formatted = value(row, column, decimals, scale)
    rendered = "$" + formatted + "$"
    trace_cell(row, column, formatted, file=file, ri=ri, ci=ci, rendered=rendered,
               conversion="multiply by 100; display rounding" if scale == 100 else "display rounding")
    return rendered


def interval(row, columns, *, file, ri, ci, decimals=1, scale=1):
    vals = [value(row, c, decimals, scale) for c in columns]
    rendered = "$" + vals[0] + r"\,[" + vals[1] + ", " + vals[2] + "]$"
    for col, val in zip(columns, vals):
        trace_cell(row, col, val, file=file, ri=ri, ci=ci, rendered=rendered,
                   conversion="multiply by 100; display rounding" if scale == 100 else "display rounding")
    return rendered


def label(row, column, formatted, *, file, ri, ci):
    trace_cell(row, column, formatted, file=file, ri=ri, ci=ci,
               rendered=formatted, conversion="label mapping")
    return formatted


def write_table(name, alignment, header, lines):
    text = "\n".join([r"\begin{tabular}{@{}" + alignment + r"@{}}", r"\toprule",
                       header + ROWEND, r"\midrule", *lines, r"\bottomrule", r"\end{tabular}", ""])
    (TABLE_DIR / (name + ".tex")).write_text(text, encoding="utf-8")


def primary(rows):
    name = "readability_primary"
    file = "latex/tables/" + name + ".tex"
    lines = []
    for i, (model, lab) in enumerate(zip(MODELS, LABELS), 1):
        r = one(rows, model=model)
        assert r["control_pass"] == "True" and r["n"] == "250"
        cells = [label(r, "model", lab, file=file, ri=i, ci=1)]
        for j, target in enumerate(["roman", "urdu"]):
            cells.append(interval(r, [target + s for s in ["_mean", "_lo", "_hi"]],
                                  file=file, ri=i, ci=2 + j * 2, decimals=3))
            cells.append(label(r, target + "_confirmed", "Yes" if r[target + "_confirmed"] == "True" else "No",
                               file=file, ri=i, ci=3 + j * 2))
        lines.append(" & ".join(cells) + ROWEND)
    write_table(name, "lcccc", "Model & Roman gain [95\\% CI] & Confirmed & Urdu gain [95\\% CI] & Confirmed", lines)


def clean_accuracy(rows):
    name = "readability_clean_accuracy"
    file = "latex/tables/" + name + ".tex"
    lines = []
    ri = 0
    for target, title in [("roman", "Roman targets"), ("urdu", "Urdu-script targets")]:
        lines.append(r"\multicolumn{6}{@{}l}{\textit{" + title + r"}}" + ROWEND)
        for model, lab in zip(MODELS, LABELS):
            ri += 1
            r = one(rows, model=model, target=target, donor="deva", metric="net_accuracy_change")
            h = one(rows, model=model, target=target, donor="deva", metric="harm_already_correct")
            assert r["all_fact_n"] == r["n"] == h["all_fact_n"] == "250"
            cells = [label(r, "model", lab, file=file, ri=ri, ci=1),
                     number(r, "baseline_accuracy", file=file, ri=ri, ci=2, scale=100),
                     number(r, "patched_accuracy_window_mean", file=file, ri=ri, ci=3, scale=100),
                     interval(r, ["mean", "lo", "hi"], file=file, ri=ri, ci=4, scale=100),
                     interval(h, ["mean", "lo", "hi"], file=file, ri=ri, ci=5, scale=100),
                     number(h, "n", file=file, ri=ri, ci=6, decimals=0)]
            lines.append(" & ".join(cells) + ROWEND)
        if target == "roman": lines.append(r"\addlinespace")
    write_table(name, "lccccc", "Model & Before & Patched & Net pp [95\\% CI] & Harm/right \\% [95\\% CI] & $n_{\\rm right}$", lines)


def raw_accuracy(rows):
    name = "readability_raw_accuracy"
    file = "latex/tables/" + name + ".tex"
    lines = [r"& \multicolumn{3}{c}{Hindi source} & \multicolumn{3}{c}{Urdu source} \\",
             r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
             r"Model & Native & uroman & Composed & Native & uroman & Composed \\", r"\midrule"]
    for i, (model, lab) in enumerate(zip(MODELS, LABELS), 1):
        base = one(rows, model=model, language="hi", subset="all", variant="deva", metric="accuracy")
        cells = [label(base, "model", lab, file=file, ri=i, ci=1)]
        ci = 2
        for lang in ["hi", "ur"]:
            for variant in (["deva", "roman", "roman_lexicon_v3"] if lang == "hi" else ["urdu", "roman", "roman_lexicon_v3"]):
                r = one(rows, model=model, language=lang, subset="all", variant=variant, metric="accuracy")
                assert r["n"] == "461"
                cells.append(number(r, "estimate", file=file, ri=i, ci=ci, scale=100))
                ci += 1
        lines.append(" & ".join(cells) + ROWEND)
    (TABLE_DIR / (name + ".tex")).write_text("\n".join([r"\begin{tabular}{@{}lcccccc@{}}",r"\toprule",*lines,r"\bottomrule",r"\end{tabular}",""]),encoding="utf8")


def macro(row, column, name, *, decimals=1, scale=1):
    formatted = value(row, column, decimals, scale)
    MACROS.append(r"\expandafter\def\csname num@readability:" + name + r"\endcsname{" + formatted + "}")
    trace_cell(row, column, formatted, file="latex/readability_numbers.tex", ri=len(MACROS), ci=name,
               rendered=formatted, conversion="multiply by 100; display rounding" if scale == 100 else "display rounding")


def extra_macros(rescue, accuracy, raw):
    for model, name in zip(MODELS, KEYS):
        for target in ["roman", "urdu"]:
            for donor in ["deva", "unrelated", "same_script"]:
                r = one(rescue, model=model, target=target, donor=donor, recipient="clean", metric="rescue_rate")
                for col in ["mean", "lo", "hi"]:
                    macro(r,col,f"rescue:{name}:{target}:{donor}:{col}",scale=100)
                macro(r,"n",f"rescue:{name}:{target}:{donor}:n",decimals=0)
            r = one(accuracy, model=model, target=target, donor="deva", metric="net_accuracy_change")
            for col in ["baseline_accuracy", "patched_accuracy_window_mean", "mean", "lo", "hi"]:
                macro(r,col,f"accuracy:{name}:{target}:{col}",scale=100)
        for lang in ["hi", "ur"]:
            for label_, variant in [("native", "deva" if lang == "hi" else "urdu"), ("uroman", "roman"), ("composed", "roman_lexicon_v3")]:
                r = one(raw, model=model, language=lang, subset="all", variant=variant, metric="accuracy")
                macro(r,"estimate",f"render:{name}:{lang}:{label_}",scale=100)
    (ROOT / "submission/latex/readability_numbers.tex").write_text("\n".join(MACROS)+"\n",encoding="utf8")


def fig_value(r, col, *, panel, element):
    v = float(r[col])
    FIG_EVIDENCE.append({"figure":"readability_layer_curves","panel":panel,"element":element,
                         "source_file":r["_source"],"source_sha256":r["_sha"],"source_line":r["_line"],
                         "source_column":col,"row_key":key(r),"original_value":r[col],"unit_multiplier":1,
                         "plotted_value":repr(v),"formatted_value":value(r,col,3)})
    return v


def window():
    # Both paths contain already frozen protocol parameters. The second is used
    # in the anonymous package; no access to private Git history is required.
    candidates=[ROOT/"configs/causal_v4.json",ROOT/"protocol/selection_config.json",ROOT/"submission/anonymous_protocol/selection_config.json"]
    p=next((p for p in candidates if p.exists()),None)
    if p is None: raise FileNotFoundError("Frozen causal selection_config.json is required")
    data=json.loads(p.read_text(encoding="utf8")); vals=data["window"]
    line=next(i for i,s in enumerate(p.read_text(encoding="utf8").splitlines(),1) if '"window"' in s)
    for col,v in zip(["window[0]","window[1]"],vals):
        FIG_EVIDENCE.append({"figure":"readability_layer_curves","panel":"both targets","element":"pre-registered window",
                             "source_file":p.relative_to(ROOT).as_posix(),"source_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
                             "source_line":str(line),"source_column":col,"row_key":"window",
                             "original_value":str(v),"unit_multiplier":1,"plotted_value":repr(v),"formatted_value":f"{v:.2f}"})
    return vals


def layer_curves(rows):
    plt.rcParams.update({"font.family":"DejaVu Serif","font.size":9,"axes.labelsize":9,
                         "xtick.labelsize":9,"ytick.labelsize":9,"legend.fontsize":9,
                         "pdf.fonttype":42,"ps.fonttype":42,"axes.linewidth":.65})
    colors=["#0072B2","#0072B2","#D55E00","#009E73","#7B3294"]
    markers=["o","s","^","D","v"]
    styles=["-","--","-.",":",(0,(5,2,1,2))]
    fig,axes=plt.subplots(1,2,figsize=(6.3,3.0),sharey=True)
    fig.subplots_adjust(left=.095,right=.96,bottom=.28,top=.86,wspace=.15)
    lo,hi=window()
    for ax,target in zip(axes,["roman","urdu"]):
        ax.axvspan(lo,hi,color=".88",zorder=0)
        for model,label_,color,marker,style in zip(MODELS,LABELS,colors,markers,styles):
            group=sorted([r for r in rows if r["model"]==model and r["target"]==target and r["donor"]=="deva" and r["metric"]=="raw_change" and r["threshold"]==""],key=lambda r:int(r["layer"]))
            assert group and [int(r["layer"]) for r in group]==list(range(len(group)))
            assert {r["n"] for r in group}=={"250"}
            x=[fig_value(r,"depth",panel=target,element=label_+" depth") for r in group]
            y=[fig_value(r,"mean",panel=target,element=label_+" mean") for r in group]
            low=[fig_value(r,"lo",panel=target,element=label_+" lower interval") for r in group]
            high=[fig_value(r,"hi",panel=target,element=label_+" upper interval") for r in group]
            ax.fill_between(x,low,high,color=color,alpha=.09,linewidth=0,zorder=1)
            ax.plot(x,y,color=color,marker=marker,linestyle=style,linewidth=1.05,markersize=3,
                    markevery=5,markerfacecolor="white" if label_=="Qwen3 Base" else color,markeredgewidth=.7,zorder=3)
        ax.text(.5,1.06,"Roman target" if target=="roman" else "Urdu-script target",ha="center",transform=ax.transAxes)
        ax.axhline(0,color=".5",linestyle="--",linewidth=.6,zorder=2)
        ax.set_xlim(0,1);ax.set_xticks([0,.25,.5,.75,1]);ax.set_xlabel("Relative block depth")
        ax.spines[["top","right"]].set_visible(False);ax.grid(axis="y",color=".91",linewidth=.4)
    axes[0].set_ylabel("Margin change from\ncorrupted recipient")
    handles=[Line2D([],[],label=l,color=c,linestyle=s,marker=m,markersize=3.5,
                    markerfacecolor="white" if l=="Qwen3 Base" else c) for l,c,s,m in zip(LABELS,colors,styles,markers)]
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(.54,.015),ncol=5,frameon=False,
               handlelength=2.2,columnspacing=1.1,handletextpad=.45)
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    clipped=[]
    for text in fig.findobj(Text):
        if not text.get_visible() or not text.get_text():continue
        box=text.get_window_extent(renderer)
        if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.x1+1 or box.y1 > fig.bbox.y1+1:
            clipped.append(text.get_text())
    assert not clipped,clipped
    fig.savefig(FIG_DIR/"readability_layer_curves.pdf",metadata={"Title":"Frozen Devanagari-donor raw margin-change curves","Author":None,"Creator":"Matplotlib"})
    fig.savefig(QA/"readability_layer_curves.png",dpi=220)
    plt.close(fig)


def write_csv(path, fields, rows):
    with path.open("w",encoding="utf8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=fields);w.writeheader();w.writerows(rows)


def main():
    for p in [TABLE_DIR,FIG_DIR,TRACE_DIR,QA]:p.mkdir(parents=True,exist_ok=True)
    prim=read(V6+"causal_primary_with_ceiling.csv")
    acc=read(V6+"net_accuracy_effect.csv")
    raw=read(V5+"retained_v3_rendering_comparison.csv")
    rescue=read(V5+"causal_rescue.csv")
    primary(prim);clean_accuracy(acc);raw_accuracy(raw);extra_macros(rescue,acc,raw)
    layer_curves(read(V5+"causal_curves.csv"))
    write_csv(TRACE_DIR/"readability_tables_evidence.csv",TABLE_FIELDS,TABLE_EVIDENCE)
    write_csv(TRACE_DIR/"readability_figures_evidence.csv",FIG_FIELDS,FIG_EVIDENCE)
    notes={
        "no_new_statistics":True,
        "primary_table":"Devanagari-minus-same-script raw margin, window averaged within fact; saved paired 95% intervals and confirmed flags. All saved positive controls pass.",
        "accuracy_table":"All 250 facts contribute to baseline/patched/net effect. Harm/right is CONDITIONAL on the n_right originally correct facts. It is not unconditional harm and no denominator conversion was applied. Intervals are available only for net change and conditional harm, not baseline/patched levels.",
        "raw_accuracy_table":"461 facts per source. Uses unchanged point estimates from retained_v3_rendering_comparison. Duplicate absolute intervals disagree with rendering_gap_closure, per submission/notes.md, and remain unresolved and omitted. No bootstrap/interval choice was made.",
        "layer_curve":"Frozen raw_change for Devanagari donor: patched original-minus-swapped answer margin minus unpatched corrupted-recipient margin, by layer. This is NOT the primary Devanagari-minus-same-script donor contrast. Bands are the original saved pointwise fact-bootstrap 95% intervals, n=250 per curve. Shading uses the frozen window. No contrast intervals are inferred.",
        "macro_prefix":"Use the existing N macro with keys starting readability:. Rescue macros use clean recipients, metric rescue_rate, conditional on target-wrong AND Devanagari-right facts; these differ from rescue_all_wrong.",
        "table_trace_rows":len(TABLE_EVIDENCE),"figure_trace_rows":len(FIG_EVIDENCE),
        "caption_suggestions":{
            "primary":"Devanagari-to-Roman transfer is confirmed in every model; Llama Urdu is the exception. Gains compare Devanagari with same-script donors in subject-swapped recipients, averaged within fact over the fixed window. Brackets: two-sided 95% fact-bootstrap intervals; confirmation uses the registered control and Holm-adjusted test.",
            "accuracy":"Devanagari donors improve clean-target accuracy after both rescues and harms are counted. Before and Patched are percentages over all 250 facts; Net is their paired percentage-point change. Harm/right is the percentage of n_right initially correct facts made wrong, not a percentage of all facts. Effects average over the fixed window; brackets are saved 95% fact-bootstrap intervals.",
            "raw_accuracy":"Attested word composition narrows the native-versus-uroman accuracy gap. Accuracy percentages use all 461 facts per source. Native means Devanagari for Hindi and Urdu script for Urdu; Composed is machine composition from attested words. These are descriptive point estimates; paired rendering-effect uncertainty appears in the separate rendering comparison.",
            "layers":"Devanagari subject states improve corrupted-recipient margins early in the network. Each line plots the saved Devanagari-donor patched-minus-unpatched margin on all 250 facts, with pointwise 95% fact-bootstrap bands. Shading marks the fixed 0.10–0.35 window. These curves show transfer relative to corruption; the primary paired donor contrast is reported in the primary table."
        }
    }
    (QA/"readability_display_notes.json").write_text(json.dumps(notes,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(json.dumps({"tables":3,"figures":1,"macros":len(MACROS),"table_trace_rows":len(TABLE_EVIDENCE),"figure_trace_rows":len(FIG_EVIDENCE)}))


if __name__=="__main__":main()

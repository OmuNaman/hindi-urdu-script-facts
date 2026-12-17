"""Re-layout frozen evidence; no estimates, intervals, or contrasts are recomputed.

Run from any directory. CSV line numbers include the header (first data line=2).
The only numeric transformation of evidence is multiplication by 100 for percent.
Figure 4 uses distinct zero-based x ranges for the two comparisons, consistently
across model facets: [0,1.05] for the factorial and [0,.4] for matched romanizers.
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
from matplotlib.ticker import FixedLocator, FormatStrFormatter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "submission/latex/figures"
QA = ROOT / "submission/qa/figures"
TRACE = ROOT / "submission/trace/figures_evidence.csv"
MODELS = ["Qwen--Qwen3-8B", "Qwen--Qwen3-8B-Base",
          "meta-llama--Llama-3.1-8B", "google--gemma-2-9b", "sarvamai--sarvam-1"]
LABELS = ["Qwen3 8B", "Qwen3 8B\nBase", "Llama 3.1 8B", "Gemma 2 9B", "Sarvam 1"]
SHORT = ["Qwen3\n8B", "Qwen3\n8B Base", "Llama 3.1\n8B", "Gemma 2\n9B", "Sarvam 1"]
REFERENCE_MODELS = ["google/gemma-2-2b", "meta-llama/Llama-3.2-1B"]
REFERENCE_LABELS = ["Gemma 2 2B", "Llama 3.2 1B"]
SCRIPT = {"roman": ("#D55E00", "o", "Roman"), "urdu": ("#0072B2", "s", "Urdu script")}
EVIDENCE: list[dict] = []

plt.rcParams.update({
    "font.family": "DejaVu Serif", "font.size": 9,
    "axes.labelsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "legend.fontsize": 9, "axes.linewidth": .65,
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.transparent": False, "figure.facecolor": "white",
})


def read(relative):
    path = ROOT / relative
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [dict(row, _source=relative, _line=str(line), _sha=digest)
                for line, row in enumerate(csv.DictReader(handle), 2)]


def unique(rows, **conditions):
    found = [r for r in rows if all(r[k] == str(v) for k, v in conditions.items())]
    assert len(found) == 1, (conditions, len(found))
    return found[0]


def record(row, column, figure, panel, label, *, scale=1, decimals=3):
    original = row[column]
    value = float(original) * scale
    identity = {k: row[k] for k in ["model", "target", "language", "subset", "metric",
                  "variant", "identity", "condition", "transform", "direction", "check", "donor"]
                if k in row}
    EVIDENCE.append({"figure": figure, "panel": panel, "element": label,
        "source_file": row["_source"], "source_sha256": row["_sha"],
        "source_line": row["_line"], "source_column": column,
        "row_key": json.dumps(identity, sort_keys=True), "original_value": original,
        "unit_multiplier": scale, "plotted_value": repr(value),
        "formatted_value": f"{Decimal(original)*Decimal(str(scale)):.{decimals}f}"})
    return value


def triple(row, columns, figure, panel, label, scale=1):
    return [record(row, c, figure, panel, label+" "+kind, scale=scale,
                   decimals=1 if scale==100 else 3)
            for c, kind in zip(columns, ["estimate", "lower", "upper"])]


def interval(ax, y, values, color, marker, *, filled=True, size=4.1):
    estimate, lower, upper = values
    # Draw absolute endpoints directly, including any non-centred intervals.
    ax.hlines(y, lower, upper, color=color, linewidth=1.05, zorder=2)
    ax.plot([lower, upper], [y,y], linestyle="none", marker="|", markersize=4,
            color=color, markeredgewidth=.8, zorder=2)
    ax.plot(estimate, y, marker=marker, markersize=size, linestyle="none",
            markerfacecolor=color if filled else "white", markeredgecolor=color,
            markeredgewidth=.95, zorder=3)


def clean(ax, *, xgrid=True):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="both", width=.6, length=2.5, pad=2)
    ax.set_axisbelow(True)
    if xgrid: ax.grid(axis="x", color=".87", linewidth=.45)


def zero(ax):
    ax.axvline(0, color=".35", linewidth=.7, linestyle=(0,(3,2)), zorder=1)


def scripts_legend(fig, y=.98):
    handles = [Line2D([], [], color=c, marker=m, linestyle="none", markersize=4.2,
                       label=label) for c,m,label in SCRIPT.values()]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.60,y),
               ncol=2, frameon=False, handletextpad=.35, columnspacing=1.2,
               borderaxespad=0)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    outside=[]
    canvas=fig.bbox
    for artist in fig.findobj(matplotlib.text.Text):
        if not artist.get_visible() or not artist.get_text(): continue
        box=artist.get_window_extent(renderer)
        if box.x0 < -1 or box.y0 < -1 or box.x1 > canvas.x1+1 or box.y1 > canvas.y1+1:
            outside.append(artist.get_text())
    assert not outside, (name, outside)
    fig.savefig(OUT/(name+".pdf"), metadata={"Title":"", "Author":"", "Subject":"",
                   "Keywords":"", "Creator":"", "Producer":"", "CreationDate":None,
                   "ModDate":None})
    fig.savefig(QA/(name+".png"), dpi=220)
    plt.close(fig)


def fig1():
    rows=read("reports/revision-v6/tables/causal_primary_with_ceiling.csv")
    fig,ax=plt.subplots(figsize=(3.03,2.68))
    fig.subplots_adjust(left=.36,right=.98,bottom=.20,top=.88)
    for i,model in enumerate(MODELS):
        row=unique(rows,model=model)
        for script,offset in [("roman",-.13),("urdu",.13)]:
            vals=triple(row,[script+"_mean",script+"_lo",script+"_hi"],
                        "fig1_primary",script,model)
            c,m,_=SCRIPT[script]
            confirmed=row[script+"_confirmed"]=="True"
            interval(ax,i+offset,vals,c,m,filled=confirmed)
            if not confirmed:
                ax.annotate("not confirmed",xy=(vals[0],i+offset),
                    xytext=(.29,i+.33),fontsize=9,ha="left",va="center",
                    arrowprops={"arrowstyle":"-","color":".4","lw":.55,
                                "shrinkA":1,"shrinkB":3})
    ax.set_yticks(range(5),LABELS)
    ax.set_ylim(4.6,-.6)
    ax.set_xlim(-.08,1.25)
    ax.set_xticks([0,.4,.8,1.2])
    ax.set_xlabel("Devanagari-donor advantage\n(raw logit margin)",labelpad=4)
    clean(ax); zero(ax); scripts_legend(fig,.99)
    save(fig,"fig1_primary")


def fig2():
    rows=read("reports/revision-v6/tables/donor_context_subject.csv")
    accuracy=read("reports/revision-v6/tables/net_accuracy_effect.csv")
    fig,axes=plt.subplots(1,3,figsize=(6.3,2.65),sharey=True)
    fig.subplots_adjust(left=.17,right=.985,bottom=.20,top=.79,wspace=.32)
    for k,ax in enumerate(axes):
        panel=["subject","context","accuracy"][k]
        for i,model in enumerate(MODELS):
            for script,offset in [("roman",-.13),("urdu",.13)]:
                row=unique(rows,model=model,target=script,check=panel) if k<2 else unique(
                    accuracy,model=model,target=script,donor="deva",metric="net_accuracy_change")
                vals=triple(row,["mean","lo","hi"],"fig2_controls",panel,
                            model+" "+script,scale=100 if k==2 else 1)
                c,m,_=SCRIPT[script]; interval(ax,i+offset,vals,c,m)
        ax.set_ylim(4.6,-.6); clean(ax); zero(ax)
        ax.text(.5,1.075,["(a) Subject","(b) Context","(c) Clean accuracy"][k],
                transform=ax.transAxes,ha="center",va="bottom",fontsize=9)
        ax.set_xlabel("Raw margin" if k<2 else "Change (points)",labelpad=5)
    axes[0].set_yticks(range(5),LABELS)
    axes[0].set_xlim(-.1,2.8); axes[0].set_xticks([0,1,2])
    axes[1].set_xlim(-.20,.13); axes[1].set_xticks([-.2,-.1,0,.1])
    axes[1].xaxis.set_major_formatter(FormatStrFormatter("%.1f"))
    axes[2].set_xlim(-1,23); axes[2].set_xticks([0,10,20])
    scripts_legend(fig,.99)
    save(fig,"fig2_controls")


def fig3():
    rows=read("reports/revision-v5/tables/rendering_gap_closure.csv")
    fig,axes=plt.subplots(1,2,figsize=(6.3,2.65),sharey=True)
    fig.subplots_adjust(left=.17,right=.98,bottom=.20,top=.78,wspace=.17)
    for k,(ax,language) in enumerate(zip(axes,["hi","ur"])):
        for i,model in enumerate(MODELS):
            for subset,offset,filled in [("all",-.14,True),("fully_attested",.14,False)]:
                row=unique(rows,model=model,language=language,subset=subset,metric="share_closed")
                if model==MODELS[-1] and language=="ur":
                    assert row["stable"]=="False"
                    continue
                assert row["stable"]=="True"
                vals=triple(row,["mean","lo","hi"],"fig3_rendering",language,
                            model+" "+subset,scale=100)
                interval(ax,i+offset,vals,SCRIPT["roman"][0],"o",filled=filled)
        ax.text(.5,1.10,["Hindi source","Urdu source"][k],transform=ax.transAxes,
                ha="center",va="bottom",fontsize=10)
        ax.set_ylim(4.6,-.6); ax.set_xlim(0,135); ax.set_xticks([0,50,100])
        ax.set_xlabel("Recognition gap closed (%)",labelpad=5)
        clean(ax)
        ax.axvline(100,color=".55",linewidth=.7,linestyle=(0,(3,2)))
    axes[0].set_yticks(range(5),LABELS)
    axes[1].text(12,4,"unstable denominator",fontsize=9,ha="left",va="center",color=".35")
    c=SCRIPT["roman"][0]
    handles=[Line2D([],[],color=c,marker="o",linestyle="none",markerfacecolor=c if fill else "white",
                    markersize=4.2,label=label) for fill,label in [(True,"All facts"),(False,"Fully attested")]]
    fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(.59,.995),
               ncol=2,frameon=False,handletextpad=.35,columnspacing=1.5,borderaxespad=0)
    save(fig,"fig3_rendering")


def fig4():
    factorial=read("reports/revision-v6/tables/factorial_primary.csv")
    matched=read("reports/revision-v6/tables/romanizer_comparison.csv")
    fig,axes=plt.subplots(2,2,figsize=(6.3,3.55))
    fig.subplots_adjust(left=.115,right=.98,bottom=.13,top=.76,wspace=.32,hspace=.61)
    leftspec=[("target_only","o",".05","Target"),
              ("background_only","^",".4","Background"),("both","D",".15","Both")]
    rightspec=[("human","o",".05","Human"),("diacritics","s",".4","ICU diac."),
               ("ascii","^",".15","ICU ASCII")]
    for j,model in enumerate(REFERENCE_MODELS):
        for k,ax in enumerate(axes[j]):
            langs=["Hindi","Urdu","English"] if k==0 else ["Hindi","Urdu"]
            specs=leftspec if k==0 else rightspec
            for i,lang in enumerate(langs):
                for s,(condition,marker,color,_) in enumerate(specs):
                    if k==0:
                        row=unique(factorial,model=model,language=lang,identity="actual_icu",
                                   variant="diacritics",panel_size=11,fraction=.01,condition=condition)
                    else:
                        row=unique(matched,model=model,language=lang,variant=condition,condition="target_only")
                    vals=triple(row,["value","lower","upper"],"fig4_overlap",
                                "factorial" if k==0 else "romanizer",model+" "+lang+" "+condition)
                    interval(ax,i+(s-1)*.20,vals,color,marker,filled=s!=2,size=3.8)
            ax.set_yticks(range(len(langs)),langs)
            ax.set_ylim(len(langs)-.45,-.55)
            ax.text(0,1.105,REFERENCE_LABELS[j],transform=ax.transAxes,ha="left",va="bottom",fontsize=9)
            clean(ax)
            if k==0: ax.set_xlim(-.025,1.05); ax.set_xticks([0,.5,1.0])
            else: ax.set_xlim(0,.4); ax.set_xticks([0,.2,.4])
            if j==1: ax.set_xlabel("Selected-unit overlap (Jaccard)",labelpad=4)
    for x,label,specs in [(.325,"FLORES+ factorial",leftspec),(.787,"Matched Roman variants",rightspec)]:
        fig.text(x,.97,label,ha="center",va="top",fontsize=10)
        handles=[Line2D([],[],color=c,marker=m,linestyle="none",markersize=3.8,
                        markerfacecolor="white" if i==2 else c,label=l)
                 for i,(_,m,c,l) in enumerate(specs)]
        fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(x,.912),ncol=3,
                   frameon=False,handletextpad=.15,columnspacing=.42,handlelength=.6,borderaxespad=0)
    save(fig,"fig4_overlap")


def fig5():
    rows=read("reports/revision-v5/tables/retrieval_strong_controls.csv")
    conditions=["intact","within_word","sentence_shuffled","random_same_length","input_embeddings"]
    fig,axes=plt.subplots(2,5,figsize=(6.3,3.35),sharex=True,sharey=True)
    fig.subplots_adjust(left=.105,right=.99,bottom=.24,top=.80,wspace=.14,hspace=.37)
    for j,language in enumerate(["hi","ur"]):
        for k,model in enumerate(MODELS):
            ax=axes[j,k]
            for i,condition in enumerate(conditions):
                row=unique(rows,model=model,language=language,condition=condition,
                           direction="symmetric",metric="r1",transform="both6")
                assert row["n"]=="800" and row["pool_size"]=="800"
                assert row["layer"]=="-1" if condition=="input_embeddings" else int(row["layer"])>=0
                point,lo,hi=triple(row,["estimate","low","high"],"fig5_retrieval",language,
                                   model+" "+condition,scale=100)
                ax.bar(i,point,width=.64,facecolor="white" if i else ".30",
                       edgecolor=".20",linewidth=.6,hatch=["","//","xx","..","++"][i],zorder=2)
                ax.vlines(i,lo,hi,color="black",linewidth=.8,zorder=3)
                ax.plot([i,i],[lo,hi],color="black",marker="_",markersize=3,
                        linestyle="none",markeredgewidth=.8,zorder=3)
            chance=record(row,"chance","fig5_retrieval",language,model+" chance line",scale=100,decimals=3)
            ax.axhline(chance,color=".25",linestyle=(0,(2,1.5)),linewidth=.65,zorder=4)
            ax.set_xticks(range(5),["I","W","S","L","E"])
            ax.set_yticks([0,50,100]); ax.set_ylim(-3,105); ax.set_xlim(-.6,4.6)
            clean(ax,xgrid=False); ax.grid(axis="y",color=".87",linewidth=.4)
            if j==0: ax.text(.5,1.15,SHORT[k],transform=ax.transAxes,ha="center",va="bottom",fontsize=9)
            if k==0: ax.set_ylabel("Hindi\nRecall@1 (%)" if j==0 else "Urdu\nRecall@1 (%)",labelpad=5)
    fig.text(.5,.14,"I: intact   W: within-word   S: sentence-wide",ha="center",va="center",fontsize=9)
    fig.text(.5,.077,"L: same-length words   E: embeddings   Dashed: chance (0.125%)",
             ha="center",va="center",fontsize=9)
    save(fig,"fig5_retrieval")


if __name__=="__main__":
    for build in [fig1,fig2,fig3,fig4,fig5]: build()
    TRACE.parent.mkdir(parents=True,exist_ok=True)
    with TRACE.open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(EVIDENCE[0]))
        writer.writeheader(); writer.writerows(EVIDENCE)
    print(json.dumps({"figures":5,"traced_numeric_elements":len(EVIDENCE),
                      "trace":str(TRACE.relative_to(ROOT)),"new_analysis":False}))

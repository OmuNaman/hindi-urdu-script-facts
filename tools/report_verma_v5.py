"""Present every frozen reference result without selecting a favorable variant."""
from pathlib import Path
import csv,json,shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=(ROOT/'../../outputs/revision-v5').resolve()
PUB=ROOT/'reports/revision-v5'
MODELS={'google/gemma-2-2b':'Gemma 2 2B','meta-llama/Llama-3.2-1B':'Llama 3.2 1B'}
LANGUAGES=['Bengali','Bulgarian','Chinese','English','Hindi','Japanese','Korean','Marathi','Russian','Spanish','Urdu']
COLORS={'published':'#66758C','ascii':'#008A91','diacritics':'#CF762A'}

def load(path):return json.loads(path.read_text(encoding='utf-8'))
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])+'\n'
def interval(r):return f"{r['jaccard']:.3f} [{r['lower']:.3f}, {r['upper']:.3f}]" if r['lower'] is not None else f"{r['jaccard']:.3f} [undefined]"
def csvfile(name,rows):
    with (OUT/'tables'/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def save(fig,name):
    for ext in ['png','svg','pdf']:fig.savefig(OUT/'figures'/f'{name}.{ext}',dpi=210,bbox_inches='tight',facecolor='white')
    plt.close(fig)

def main():
    gate=load(ROOT/'results/verma-v5/gate.json')
    for sub in ['tables','figures','reproducibility']:(OUT/sub).mkdir(parents=True,exist_ok=True)
    published=load(PUB/'digitization/digitized_bars.json')
    rows=[]
    for model,label in MODELS.items():
        source=ROOT/'results/verma-v5'/model.replace('/','--')/'reference_analysis'
        audit=load(source/'analysis_audit.json');assert all(x['selector_point_exactly_equal'] for x in audit['selector_parity'])
        for row in load(source/'overlaps.json'):
            assert row['valid_resamples']==50
            p=next((r for r in published if r['model']==model and r['language']==row['language'] and r['comparison']==row['comparison'] and r['track']=='raw'),None)
            value=p['jaccard_digitized'] if p else None
            rows.append({'model':model,'label':label,**row,'published_digitized':value,'difference':None if value is None else row['jaccard']-value,'within_0.03':None if value is None else abs(row['jaccard']-value)<=.03})
        shutil.copy2(source/'analysis_audit.json',OUT/'reproducibility'/(model.replace('/','--')+'_analysis_audit.json'))
    csvfile('v5_reference_all_languages.csv',rows)
    csvfile('v5_digitized_published_bars.csv',published)
    variant_matches=[]
    for model,label in MODELS.items():
        for variant in ['ascii','diacritics']:
            relevant=[r for r in rows if r['model']==model and r['variant']==variant and r['difference'] is not None]
            variant_matches.append({'model':label,'variant':variant,'published_raw_bars':len(relevant),'within_0.03':sum(abs(r['difference'])<=.03 for r in relevant),'within_digitization_uncertainty_0.002':sum(abs(r['difference'])<=.002 for r in relevant),'max_absolute_difference':max(abs(r['difference']) for r in relevant),'mean_absolute_difference':float(np.mean([abs(r['difference']) for r in relevant]))})
    csvfile('v5_variant_match_summary.csv',variant_matches)
    (OUT/'reproducibility/reference_gate.json').write_text(json.dumps(gate,indent=2))
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.labelcolor':'#20334B','text.color':'#20334B','svg.fonttype':'none'})
    # The tolerance band belongs to the published target, not its unavailable CI.
    fig,axs=plt.subplots(1,2,figsize=(10,3.5))
    for ax,(model,label) in zip(axs,MODELS.items()):
        g=gate['models'][model];ax.axhspan(g['reported_digitized']-.03,g['reported_digitized']+.03,color='#DDE9F0',label='Frozen tolerance ±0.03')
        ax.axhline(g['reported_digitized'],color=COLORS['published'],ls='--',lw=1.3,label='Digitized published bar')
        rr=[r for r in rows if r['model']==model and r['language']=='Hindi' and r['comparison']=='native']
        for i,r in enumerate(rr):
            ax.vlines(i,r['lower'],r['upper'],color=COLORS[r['variant']],lw=2.2)
            ax.scatter(i,r['jaccard'],color=COLORS[r['variant']],s=65,zorder=4)
            ax.annotate(f"{r['jaccard']:.3f}",(i,r['jaccard']),xytext=(8,5),textcoords='offset points',fontsize=10)
        ax.set_xticks(range(len(rr)),['ASCII (primary)','Diacritics']);ax.set_xlim(-.55,1.6);ax.set_ylim(bottom=0)
        ax.set_title(label+'\n'+('ASCII primary within tolerance' if g['headline_reproduced'] else 'ASCII primary outside tolerance'),fontsize=11)
        ax.set_ylabel('Hindi Roman–native Jaccard');ax.grid(axis='y',alpha=.15)
    axs[0].legend(loc='best',fontsize=8);fig.suptitle('Frozen ASCII check and pre-planned diacritics condition',fontsize=14);fig.tight_layout();save(fig,'v5_01_frozen_reference')
    for model,label in MODELS.items():
        fig,axs=plt.subplots(2,1,figsize=(12,7),sharex=True)
        for ax,comparison,title in zip(axs,['native','english'],['Roman versus same-language native units','Roman versus native English units']):
            for variant,offset in [('ascii',-.13),('diacritics',.13)]:
                rr=[next(r for r in rows if r['model']==model and r['variant']==variant and r['language']==lang and r['comparison']==comparison) for lang in LANGUAGES]
                xs=np.arange(len(rr))+offset
                ax.vlines(xs,[r['lower'] for r in rr],[r['upper'] for r in rr],color=COLORS[variant],lw=1.8)
                ax.scatter(xs,[r['jaccard'] for r in rr],color=COLORS[variant],s=27,label='ICU '+variant,zorder=3)
            pp=[next((r for r in published if r['model']==model and r['track']=='raw' and r['comparison']==comparison and r['language']==lang),None) for lang in LANGUAGES]
            ax.scatter([i for i,r in enumerate(pp) if r],[r['jaccard_digitized'] for r in pp if r],marker='x',color=COLORS['published'],s=40,label='Published bar (variant unspecified)',zorder=4)
            ax.set_ylim(-.009,.30 if comparison=='native' else .20);ax.set_ylabel('Jaccard');ax.set_title(title,loc='left',fontsize=11);ax.grid(axis='y',alpha=.2)
        axs[0].legend(loc='upper left',ncol=3,fontsize=8);axs[1].set_xticks(range(len(LANGUAGES)),LANGUAGES,rotation=30,ha='right')
        fig.suptitle(label+' · full eleven-language panel',fontsize=15);fig.tight_layout();save(fig,'v5_02_panel_'+model.split('/')[-1])
    headline=[]
    for model,label in MODELS.items():
        g=gate['models'][model]
        headline.append([label,f"Figure {g['figure']}",f"{g['reported_digitized']:.6f}",f"{g['observed']:.6f} [{g['lower']:.3f}, {g['upper']:.3f}]",f"{g['difference']:+.6f}",'Pass' if g['headline_reproduced'] else 'Fail'])
    frozen_table=table(['Model','Source','Digitized','ASCII result [95% CI]','Difference','±0.03'],headline)
    four_rows=[]
    for model,label in MODELS.items():
        g=gate['models'][model]
        diac=next(r for r in rows if r['model']==model and r['variant']=='diacritics' and r['language']=='Hindi' and r['comparison']=='native')
        for number,method,value in [(1,'Published Hindi raw-neuron bar',f"{g['reported_digitized']:.6f}; CI unavailable"),(2,'Released code + import-only repair; FLORES+ full 11',f"ASCII: {g['observed']:.6f} [{g['lower']:.3f}, {g['upper']:.3f}]; diacritics: {diac['jaccard']:.6f} [{diac['lower']:.3f}, {diac['upper']:.3f}]"),(3,'Released code; Dakshina human Roman','Pending conditional stage' if g['continue'] else 'Not run: pre-registered stop rule'),(4,'Our adaptation; same Dakshina items','Pending conditional stage' if g['continue'] else 'Not run: pre-registered stop rule')]:
            four_rows.append({'model':label,'row':number,'method':method,'result':value})
    csvfile('v5_four_row_comparison.csv',four_rows)
    pending=[]
    for model,label in MODELS.items():
        for condition in ['Dakshina ICU ASCII versus human Roman','Dakshina ICU diacritics versus human Roman','11 versus 9 languages','Activity cutoff >0 versus >0.01','Activity percentile .95 versus .80','Selection 0.5/1/2/5 percent','Default BOS versus no BOS','Float32 versus BF16','Full-panel target/background factorial','Hindi/Urdu minus strict English identity','Dakshina human-Roman factorial','Released SAE-LAPE track']:
            pending.append({'model':label,'condition':condition,'status':'Pending conditional stage' if gate['models'][model]['continue'] else 'Not run: pre-registered stop rule'})
    csvfile('v5_conditional_status.csv',pending)
    csvfile('v5_romanizer_table.csv',[r for r in pending if 'versus human Roman' in r['condition']])
    csvfile('v5_factorial_table.csv',[r for r in pending if 'factorial' in r['condition'] or 'minus strict' in r['condition']])
    csvfile('v5_ablation_table.csv',[r for r in pending if r['condition'] in ['11 versus 9 languages','Activity cutoff >0 versus >0.01','Activity percentile .95 versus .80','Selection 0.5/1/2/5 percent','Default BOS versus no BOS','Float32 versus BF16']])
    match_table=table(['Model','Roman variant','Bars within ±0.03','Maximum absolute difference'],[[r['model'],r['variant'],f"{r['within_0.03']}/{r['published_raw_bars']}",f"{r['max_absolute_difference']:.8f}"] for r in variant_matches])
    decision=('The frozen primary Gemma target passes; conditional analyses are required before this revision is complete.' if gate['primary_continuation_gate'] else '**The pre-planned diacritics-preserving condition reproduces all 40 digitized raw-neuron bars across both models** (maximum absolute difference below 0.000001). The frozen ASCII-primary Hindi check fails in both models, so its recorded verdict remains **not reproduced in our environment, under the frozen ASCII-primary definition**. The numerical evidence strongly identifies diacritics-preserving ICU as the variant underlying Figures 2 and 8. We do not switch the frozen primary after seeing results. Its stop rule prevents Rows 3–4, matched human-versus-ICU tests, downstream ablations, factorial and SAE extension in this revision. Their absence is not a negative experimental finding.')
    section='''## 4a. Full eleven-language released-pipeline reproduction

We now have access to all eleven FLORES+ dev languages. The panel comes from the released shell script, with 997 aligned sentences per language. Marathi and Bulgarian fill the two gaps in the earlier cache. All nine cached text sequences match the fresh pinned download exactly. The original cache revision itself is unknown. FLORES+ text is not redistributed publicly.

Before revision-v5 inference, commit **31ba168** froze the repository, dataset and model revisions, figure digitization, Hindi headline targets, ±0.03 absolute tolerance and the ASCII primary variant. We used the authors' ICU romanizer in both ASCII and diacritics-preserving modes. Figure captions do not identify the variant; choosing ASCII from the released shell scripts is an explicit operational assumption, not a verified property of the published bars. The diacritics result cannot replace the primary after inspection.

An isolated fresh environment still encountered the repository's circular import. An exact saved diff changes only the path import; counting and selection bodies are unchanged. The table therefore says “released code with import-only repair.” Default model loading uses float32, batch size one, default BOS, >0 activation, global 95th-percentile activity assignment and global lowest-entropy 1% unit selection. No layer maximum is selected.

Independent per-sentence counts must equal every released aggregate and token total, and their point selected-unit identities must equal the released selector. Confidence intervals use 50 paired sentence-level refits across all languages and variants, including re-estimation of thresholds and unit sets. These are coarse percentile intervals, not uncertainty intervals for digitizing the published figure. Published bars have no available sampling intervals. The headline decision compares the point estimate to the frozen tolerance.

'''+frozen_table+'\n'+decision+'\n\n'+match_table+'\n![Frozen reference](figures/v5_01_frozen_reference.png)\n\nFrozen Hindi targets and their acceptance bands. Points and intervals show our full-panel results. The diacritics-preserving result matches the published bars and is reported separately; it does not retroactively substitute for the ASCII primary.\n\n### Four-row comparison\n\n'+table(['Model','Row','Setup','Result'],[[r['model'],r['row'],r['method'],r['result']] for r in four_rows])
    for model,label in MODELS.items():
        section+='\n### '+label+': every language and both romanizers\n\n'
        section+='![Full panel](figures/v5_02_panel_'+model.split('/')[-1]+'.png)\n\nAll eleven languages, with 95% sentence-bootstrap intervals. Published points are digitized from raw-neuron bars in Figures 2 or 8; English has no corresponding published bar. No language or variant is omitted for failing to match.\n\n'
        for comparison,title in [('native','Roman versus same-language native'),('english','Roman versus native English')]:
            rr=[]
            for lang in LANGUAGES:
                a=next(r for r in rows if r['model']==model and r['language']==lang and r['comparison']==comparison and r['variant']=='ascii')
                d=next(r for r in rows if r['model']==model and r['language']==lang and r['comparison']==comparison and r['variant']=='diacritics')
                rr.append([lang,'Unavailable' if a['published_digitized'] is None else f"{a['published_digitized']:.3f}",interval(a),interval(d),'—' if a['difference'] is None else f"{a['difference']:+.3f}"])
            section+='\n'+title+'.\n\n'+table(['Language','Published','ASCII [95% CI]','Diacritics [95% CI]','ASCII − paper'],rr)
    section+='''
### Interpretation and execution record

A failed ASCII-primary gate is not evidence that the paper's raw-neuron figures cannot be reproduced. The already scheduled diacritics condition matches all 20 raw bars per model, including both Roman-versus-native and Roman-versus-English comparisons, to less than one millionth. Both variants used the same models, eleven-language data, counting and selection settings. Thus preserving versus removing diacritics explains this published-figure mismatch within the reference experiment. This is strong numerical evidence about the figures' variant, not a claim to have obtained the authors' run metadata. No new variant was chosen or run after inspecting results. The prepared but gated ablations cannot explain a Dakshina-versus-FLORES or adaptation gap because those runs were not performed. Earlier nine-language diagnostics are not relabeled as the full eleven-language factorial.

The pristine import failure and all runtime failures are retained. In the first GPU batch, reuse of a fixed temporary directory failed when a worker received its second task, and the driver cancelled four siblings. Llama ASCII completed successfully. Recovery used unique temporary directories and reused only complete 997-sentence language aggregates, recording source paths and hashes. An independent count audit still covered reused data. No selection settings or statistical definitions changed. The complete dated implementation log is in DEVIATIONS.md.

ASCII ICU leaves 960/997 English strings and 73/997 Spanish strings unchanged; the diacritics-preserving variant leaves all 997 unchanged in both languages. This is a text-identity audit, not a human-quality assessment. It explains why a future factorial needs an explicit copied-English identity control rather than assuming that an ASCII romanizer leaves English untouched.

The pre-planned reference runs also expose an identity effect without another model run. In the diacritics condition, English and Spanish sentence-count arrays and bootstrap-probability arrays have exactly the same SHA-256 hashes as their native counterparts. Nevertheless, English's selected-unit Jaccard is 0.1375 [0.1248, 0.1445] for Gemma and 0.0932 [0.0882, 0.1024] for Llama. The target text, tokens and activation counts are unchanged; the other languages in the selection panel change. This observed change in a contrastively selected unit set is therefore caused by the changed background panel. It does not establish that all target-script effects are artifacts, nor substitute for the stopped full factorial.

'''
    if not gate['primary_continuation_gate']:
        section+='### Conditional experiments stopped\n\n'+table(['Experiment','Status'],[[r['condition'],r['status']] for r in pending if r['model']==list(MODELS.values())[0]])+'\nNo new human judgments were obtained, and no model-generated text is labeled human-written. The existing independently preregistered causal result has its own decision rule and is not invalidated or strengthened by this separate reproduction outcome.\n\n'
    (PUB/'reference_report.md').write_text('# Full-panel reference report\n\n'+section,encoding='utf-8')
    # A new complete manuscript retains all prior evidence; prior files are never edited.
    old=ROOT/'reports/revision-v4';paper=(old/'paper_draft.md').read_text(encoding='utf-8')
    paper=paper.replace('revision 4.','revision 5.').replace('The language panel is nine rather than eleven languages;','The earlier diagnostic panel has nine languages; this revision adds a separately frozen full eleven-language released-pipeline reproduction.').replace('The exact eleven-language released panel remains unavailable. The user elected to proceed with existing data; the author email was not sent.','The exact eleven-language FLORES+ dev panel is now accessible and was run in revision 5. Its scoped outcome appears in Section 4a. No author email was sent.').replace('Previous v1-v3 artifacts remain unchanged.','Previous v1-v4 artifacts remain unchanged.')
    paper=paper.replace('reproduction. the SAE architecture','reproduction; the SAE architecture')
    paper=paper.replace('## 4. Unit-selection identity controls','## 4. Unit-selection identity controls (retained nine-language diagnostic)')
    paper=paper.replace('## 5. Retrieval after stronger surface destruction',section+'\n## 5. Retrieval after stronger surface destruction')
    paper=paper.replace('Gemma 2 2B is an additional released-pipeline comparison model.','Gemma 2 2B and Llama 3.2 1B are additional released-pipeline comparison models.')
    if not gate['primary_continuation_gate']:
        paper=paper.replace('These results support a task-specific causal transfer effect','A separately frozen eleven-language reference experiment reproduces all 40 digitized raw-neuron bars when ICU preserves diacritics. Its ASCII-primary gate fails and the declared downstream stop rule is retained. Unchanged English activation counts nevertheless receive different selected-unit identities when the background panel changes. These results support a task-specific causal transfer effect')
    for name in ['figures','tables']:shutil.copytree(old/name,OUT/name,dirs_exist_ok=True)
    (OUT/'paper_draft.md').write_text(paper,encoding='utf-8')
    report='# Research report — revision 5\n\n'+decision+'\n\n'+frozen_table+'\nThe full manuscript and retained evidence follow. All new reference values, source digitizations and conditional experiment statuses are also exported as CSV. Earlier versions remain unchanged.\n\n'+paper
    (OUT/'research_report.md').write_text(report,encoding='utf-8')
    (OUT/'START_HERE.md').write_text('# Revision 5\n\n'+decision+'\n\nRead research_report.pdf for the complete evidence and paper_draft.pdf for the extended manuscript. Reference source values and all bootstrap replicates are retained.\n',encoding='utf-8')
    for name in ['paper_draft.md','research_report.md','START_HERE.md']:shutil.copy2(OUT/name,PUB/name)
    for name in ['figures','tables']:shutil.copytree(OUT/name,PUB/name,dirs_exist_ok=True)
    print(json.dumps({'output':str(OUT),'reference_rows':len(rows),'primary_gate':gate['primary_continuation_gate'],'new_human_validation':False}))

if __name__=='__main__':main()

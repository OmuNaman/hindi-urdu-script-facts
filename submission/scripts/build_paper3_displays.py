"""Typeset committed punctuation outputs and preserved result cells only."""
import csv, hashlib, json
from decimal import Decimal
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import build_readability_displays as b

SUB=b.ROOT/'submission';RUN='punctuation_check/analysis/ca82a8211a743f848671cafa44445fa103821b32/'
MACROS=[];REG=[]
def macro(r,c,k,scale=1,decimals=3):
    shown=b.value(r,c,decimals,scale);name='paper3:'+k
    MACROS.append(r'\expandafter\def\csname num@'+name+r'\endcsname{'+shown+'}')
    REG.append(dict(id=name,value=r[c],display=shown,source_file=r['_source'],row=r['_line'],column=c,scale=str(scale),source_sha256=r['_sha']))
def literal(k,display,path,line,col,value,scale='1'):
    MACROS.append(r'\expandafter\def\csname num@paper3:'+k+r'\endcsname{'+display+'}')
    REG.append(dict(id='paper3:'+k,value=value,display=display,source_file=path,row=str(line),column=col,scale=scale,source_sha256=hashlib.sha256((b.ROOT/path).read_bytes()).hexdigest()))
def paired_curves():
    rows=b.read(b.V5+'causal_curves.csv');figure='paper3_paired_layers'
    lo,hi=b.window()
    for record in b.FIG_EVIDENCE[-2:]:record['figure']=figure
    plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.labelsize':9,'legend.fontsize':9,'pdf.fonttype':42,'ps.fonttype':42})
    fig,axs=plt.subplots(1,2,figsize=(6.3,2.6),sharey=True);fig.subplots_adjust(left=.14,right=.955,bottom=.32,top=.88,wspace=.23)
    colors=['#0072B2','#0072B2','#D55E00','#009E73','#7B3294'];styles=['-','--','-.',':',(0,(5,2,1,2))];markers=['o','s','^','D','v']
    for ax,target in zip(axs,['roman','urdu']):
        ax.axvspan(lo,hi,color='.88',zorder=0)
        for model,label,color,style,marker in zip(b.MODELS,b.LABELS,colors,styles,markers):
            aa=sorted([r for r in rows if r['model']==model and r['target']==target and r['donor']=='deva' and r['metric']=='raw_margin'],key=lambda r:int(r['layer']))
            bb=sorted([r for r in rows if r['model']==model and r['target']==target and r['donor']=='same_script' and r['metric']=='raw_margin'],key=lambda r:int(r['layer']))
            assert len(aa)==len(bb)>0;x=[];y=[]
            for a,c in zip(aa,bb):
                assert a['layer']==c['layer'] and a['n']==c['n']=='250'
                difference=Decimal(a['mean'])-Decimal(c['mean']);x.append(float(a['depth']));y.append(float(difference))
                for row,col,element in [(a,'depth','layer depth'),(a,'mean','Devanagari mean operand'),(c,'mean','same-script mean operand')]:
                    b.FIG_EVIDENCE.append({'figure':figure,'panel':target,'element':label+' '+element+'; paired point = Devanagari mean minus same-script mean',
                        'source_file':row['_source'],'source_sha256':row['_sha'],'source_line':row['_line'],'source_column':col,'row_key':b.key(row),'original_value':row[col],
                        'unit_multiplier':1,'plotted_value':repr(float(row[col]) if col=='depth' else float(difference)),'formatted_value':row[col]})
            ax.plot(x,y,label=label,color=color,linestyle=style,marker=marker,markevery=5,markersize=3,linewidth=1.05,markerfacecolor='white' if label=='Qwen3 Base' else color)
        ax.axhline(0,color='.5',linestyle='--',linewidth=.6);ax.set_xlim(0,1);ax.set_xticks([0,.25,.5,.75,1]);ax.set_xlabel('Relative block depth')
        ax.set_ylim(-.35,1.2);ax.set_yticks([-.25,0,.5,1])
        ax.text(.5,1.05,'Roman target' if target=='roman' else 'Urdu-script target',ha='center',transform=ax.transAxes)
        ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',color='.9',linewidth=.4)
    axs[0].set_ylabel('Devanagari minus\nsame-script margin')
    handles=[Line2D([],[],color=c,linestyle=s,marker=m,markersize=3,label=l) for l,c,s,m in zip(b.LABELS,colors,styles,markers)]
    fig.legend(handles=handles,ncol=5,loc='lower center',bbox_to_anchor=(.53,.02),frameon=False,handlelength=2.2,columnspacing=1.0)
    from matplotlib.text import Text
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    for t in fig.findobj(Text):
        if t.get_visible() and t.get_text():
            box=t.get_window_extent(renderer)
            assert box.x0>=-1 and box.y0>=-1 and box.x1<=fig.bbox.x1+1 and box.y1<=fig.bbox.y1+1,(t.get_text(),list(box.bounds),list(fig.bbox.bounds))
    fig.savefig(b.FIG_DIR/(figure+'.pdf'),metadata={'Author':'','Title':'Paired donor mean difference by layer'})
    plt.close(fig)

def main():
    raw=b.read(b.V5+'retained_v3_rendering_comparison.csv')
    for label,variant in [('Native','deva'),('Roman','roman')]:
        group=[r for r in raw if r['language']=='hi' and r['variant']==variant and r['subset']=='all' and r['metric']=='accuracy']
        assert len(group)==5
        for ending,func in [('Min',min),('Max',max)]:macro(func(group,key=lambda r:Decimal(r['estimate'])),'estimate','Hindi'+label+ending,100,0)
    # Parameter endpoints are model descriptors from the frozen manuscript.
    metadata='submission/paper3_revision/model_size_provenance.csv'
    for r in b.read(metadata):macro(r,'billions',r['key'],decimals=0)
    factpath='data/processed/facts.jsonl'
    if (b.ROOT/factpath).exists():first=json.loads((b.ROOT/factpath).read_text(encoding='utf8').splitlines()[0])
    else:
        # Public release: data/ is not redistributed, so read the option count from the frozen example item.
        factpath='submission/revision_checks/illustrative_example.json'
        first={'options':json.loads((b.ROOT/factpath).read_text(encoding='utf8'))['renderings']['deva']['options']}
    assert len(first['options'])==4
    literal('OptionChance','25',factpath,1,'options',json.dumps(first['options'],ensure_ascii=False),'100 / number of frozen answer options')
    primary=b.read(b.V6+'causal_primary_with_ceiling.csv');lines=[];file='latex/tables/paper3_controls.tex'
    for i,(model,label) in enumerate(zip(b.MODELS,b.LABELS),1):
        r=b.one(primary,model=model)
        cells=[label,b.interval(r,['control_mean','control_lo','control_hi'],file=file,ri=i,ci=2,decimals=3)]
        cells.append(b.number(r,'control_lower_one_sided',file=file,ri=i,ci=3,decimals=3))
        for j,col in enumerate(['control_p','roman_holm_p','urdu_holm_p'],4):cells.append(b.number(r,col,file=file,ri=i,ci=j,decimals=4))
        lines.append(' & '.join(cells)+b.ROWEND)
    b.write_table('paper3_controls','lccccc',r'Model & Control mean [95\% CI] & One-sided lower & Control $p$ & Roman Holm $p$ & Urdu Holm $p$',lines)
    rescue=b.read(b.V5+'causal_rescue.csv');lines=[];file='latex/tables/paper3_rescue.tex'
    for i,(model,label) in enumerate(zip(b.MODELS,b.LABELS),1):
        cells=[label]
        for target in ['roman','urdu']:
            r=b.one(rescue,model=model,target=target,donor='deva',recipient='clean',metric='rescue_rate')
            cells.append(b.interval(r,['mean','lo','hi'],file=file,ri=i,ci=len(cells)+1,scale=100))
            cells.append(b.number(r,'n',file=file,ri=i,ci=len(cells)+1,decimals=0))
        lines.append(' & '.join(cells)+b.ROWEND)
    b.write_table('paper3_rescue','lcccc',r'Model & Roman rescue \% [95\% CI] & $n$ & Urdu rescue \% [95\% CI] & $n$',lines)
    acc=b.read(RUN+'accuracy.csv');lines=[];file='latex/tables/paper3_punctuation.tex';i=0
    for lang,title in [('hi','Hindi source'),('ur','Urdu source')]:
        lines.append(r'\multicolumn{7}{@{}l}{\textit{'+title+'}}'+b.ROWEND)
        for model,label,key in zip(b.MODELS,b.LABELS,b.KEYS):
            i+=1;r=b.one(acc,model=model,source=lang,metric='corrected_minus_original');u=b.one(acc,model=model,source=lang,metric='corrected_minus_uroman')
            o=b.one(raw,model=model,language=lang,subset='all',variant='roman_lexicon_v3',metric='accuracy')
            original_u=b.one(raw,model=model,language=lang,subset='all',variant='roman',metric='accuracy')
            native=b.one(raw,model=model,language=lang,subset='all',variant='deva' if lang=='hi' else 'urdu',metric='accuracy')
            cells=[label,b.number(native,'estimate',file=file,ri=i,ci=2,scale=100),b.number(original_u,'estimate',file=file,ri=i,ci=3,scale=100),b.number(o,'estimate',file=file,ri=i,ci=4,scale=100),b.number(r,'corrected_composed_accuracy',file=file,ri=i,ci=5,scale=100),b.interval(r,['mean','lo','hi'],file=file,ri=i,ci=6,scale=100),b.interval(u,['mean','lo','hi'],file=file,ri=i,ci=7,scale=100)]
            lines.append(' & '.join(cells)+b.ROWEND)
            for col in ['mean','lo','hi']:macro(r,col,f'punct:{key}:{lang}:{col}',100,1)
        if lang=='hi':lines.append(r'\addlinespace')
    b.write_table('paper3_punctuation','lcccccc',r'& \multicolumn{4}{c}{Accuracy (\%)} & \multicolumn{2}{c}{Corrected minus comparator (pp)} \\ Model & Native & uroman & Original & Corrected & Original [95\% CI] & uroman [95\% CI]',lines)
    for lang in ['hi','ur']:
        for metric,label in [('corrected_minus_original','change'),('corrected_minus_uroman','advantage')]:
            group=[r for r in acc if r['source']==lang and r['metric']==metric]
            for ending,fn in [('Min',min),('Max',max)]:macro(fn(group,key=lambda r:Decimal(r['mean'])),'mean','punct:'+lang+':'+label+ending,100,1)
    ds=b.read(RUN+'state_summary.csv');lines=[];file='latex/tables/paper3_states.tex'
    for i,(model,label,key) in enumerate([(b.MODELS[3],'Gemma 2','Gemma'),(b.MODELS[2],'Llama 3.1','Llama')],1):
        r=b.one(ds,model=model,condition='natural_bf16');paired=b.one(ds,model=model,condition='matched_shape_bf16');fp=b.one(ds,model=model,condition='natural_float32')
        cells=[label]
        for col,deci,scale in [('max_abs_difference',5,1),('state_l2_at_absolute_max',3,1),('max_abs_over_state_l2_at_absolute_max',3,100),('max_relative_l2',3,100)]:cells.append(b.number(r,col,file=file,ri=i,ci=len(cells)+1,decimals=deci,scale=scale))
        cells.append(b.number(paired,'max_relative_l2',file=file,ri=i,ci=6,decimals=0));cells.append(b.number(fp,'max_relative_l2',file=file,ri=i,ci=7,decimals=6,scale=100))
        lines.append(' & '.join(cells)+b.ROWEND)
        macro(r,'max_relative_l2','state:'+key+':relative',100,2)
        macro(fp,'n_facts','state:'+key+':floatN',decimals=0)
        macro(fp,'max_relative_l2','state:'+key+':floatrelative',100,6)
    b.write_table('paper3_states','lcccccc',r'& \multicolumn{3}{c}{State at largest coordinate difference} & \multicolumn{3}{c}{Maximum relative vector difference} \\ Model & $\max_j |\Delta h_j|$ & $\|h\|_2$ & Ratio (\%) & BF16 (\%) & Matched shape & Float32 (\%)',lines)
    paired_curves()
    (SUB/'latex/paper3_numbers.tex').write_text('\n'.join(MACROS)+'\n',encoding='utf8')
    b.write_csv(SUB/'trace/paper3_tables_evidence.csv',b.TABLE_FIELDS,b.TABLE_EVIDENCE)
    b.write_csv(SUB/'trace/paper3_figures_evidence.csv',b.FIG_FIELDS,b.FIG_EVIDENCE)
    b.write_csv(SUB/'trace/paper3_prose_evidence.csv',list(REG[0]),REG)
    registry=SUB/'trace/number_registry.csv'
    with registry.open(encoding='utf8',newline='') as f:
        reader=csv.DictReader(f);fields=reader.fieldnames;allrows=[r for r in reader if not r['id'].startswith('paper3:')]
    b.write_csv(registry,fields,allrows+REG)
    print('Added preserved control cells, paired layer plot, and committed follow-up results.')
if __name__=='__main__':main()

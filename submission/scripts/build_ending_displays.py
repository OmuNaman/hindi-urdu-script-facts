"""Display completed ending-check cells. No inference, fitting or resampling."""
import csv
from pathlib import Path
import build_readability_displays as b

RUN = 'ending_check/analysis/5f9d24b02b25c005f4f3ee582417b20477df1fbd/'
SUB = b.ROOT/'submission'
MACROS=[]
REG=[]

def macro(row,col,key,scale=1,decimals=3):
    shown=b.value(row,col,decimals,scale)
    name='ending:'+key
    MACROS.append(r'\expandafter\def\csname num@'+name+r'\endcsname{'+shown+'}')
    REG.append(dict(id=name,value=row[col],display=shown,source_file=row['_source'],
                    row=row['_line'],column=col,scale=str(scale),source_sha256=row['_sha']))

def main():
    p=b.read(RUN+'primary.csv');a=b.read(RUN+'accuracy.csv');s=b.read(RUN+'rendering.csv')
    d=b.read(RUN+'paired_changes.csv')
    op=b.read(b.V6+'causal_primary_with_ceiling.csv');oa=b.read(b.V6+'net_accuracy_effect.csv')
    # Original columns always come from their frozen canonical records.
    name='ending_primary';file='latex/tables/'+name+'.tex';lines=[]
    for i,(model,label,key) in enumerate(zip(b.MODELS,b.LABELS,b.KEYS),1):
        old=b.one(op,model=model);cells=[label]
        for j,target in enumerate(['roman','urdu']):
            new=b.one(p,model=model,target=target,condition='corrected')
            cells.append(b.interval(old,[target+x for x in ['_mean','_lo','_hi']],file=file,ri=i,ci=2+j*2,decimals=3))
            cells.append(b.interval(new,['mean','lo','hi'],file=file,ri=i,ci=3+j*2,decimals=3))
            for col in ['mean','lo','hi','holm_p_within_model']:
                macro(new,col,f'primary:{key}:{target}:{col}',decimals=4 if col=='holm_p_within_model' else 3)
        lines.append(' & '.join(cells)+b.ROWEND)
    b.write_table(name,'lcccc',r'Model & Roman original & Roman corrected & Urdu original & Urdu corrected',lines)

    name='ending_accuracy';file='latex/tables/'+name+'.tex';lines=[];i=0
    for target,title in [('roman','Roman'),('urdu','Urdu script')]:
        lines.append(r'\multicolumn{7}{@{}l}{\textit{'+title+'}}'+b.ROWEND)
        for model,label,key in zip(b.MODELS,b.LABELS,b.KEYS):
            i+=1
            old=b.one(oa,model=model,target=target,donor='deva',metric='net_accuracy_change')
            new=b.one(a,model=model,target=target,condition='corrected',donor='deva',metric='net')
            cells=[label]
            for col in ['baseline_accuracy','patched_accuracy_window_mean']:
                cells.append(b.number(old,col,file=file,ri=i,ci=len(cells)+1,scale=100))
            cells.append(b.interval(old,['mean','lo','hi'],file=file,ri=i,ci=4,scale=100))
            for col in ['baseline_accuracy','patched_accuracy']:
                cells.append(b.number(new,col,file=file,ri=i,ci=len(cells)+1,scale=100))
            cells.append(b.interval(new,['mean','lo','hi'],file=file,ri=i,ci=7,scale=100))
            lines.append(' & '.join(cells)+b.ROWEND)
            for col in ['baseline_accuracy','patched_accuracy','mean','lo','hi']:
                macro(new,col,f'accuracy:{key}:{target}:{col}',scale=100,decimals=1)
        if target=='roman':lines.append(r'\addlinespace')
    b.write_table(name,'lcccccc',r'& \multicolumn{3}{c}{Original ending} & \multicolumn{3}{c}{Corrected ending} \\ Model & Before & Patched & Net pp [95\% CI] & Before & Patched & Net pp [95\% CI]',lines)

    name='ending_spelling';file='latex/tables/'+name+'.tex';lines=[]
    for i,(model,label,key) in enumerate(zip(b.MODELS,b.LABELS,b.KEYS),1):
        cells=[label]
        for cond in ['native','uroman','word_composed_original','word_composed_corrected']:
            row=b.one(s,model=model,condition=cond,metric='accuracy')
            cells.append(b.number(row,'mean',file=file,ri=i,ci=len(cells)+1,scale=100))
        for cond,short in [('word_composed_original','original'),('word_composed_corrected','corrected')]:
            row=b.one(s,model=model,condition=cond,metric='accuracy_minus_uroman')
            cells.append(b.interval(row,['mean','lo','hi'],file=file,ri=i,ci=len(cells)+1,scale=100))
            for col in ['mean','lo','hi']:macro(row,col,f'spelling:{key}:{short}:{col}',scale=100,decimals=1)
        lines.append(' & '.join(cells)+b.ROWEND)
    b.write_table(name,'lcccccc',r'& \multicolumn{4}{c}{Accuracy (\%)} & \multicolumn{2}{c}{Composed minus uroman (pp)} \\ Model & Native & uroman & Original & Corrected & Original & Corrected',lines)

    name='ending_paired_changes';file='latex/tables/'+name+'.tex';lines=[]
    for i,(model,label) in enumerate(zip(b.MODELS,b.LABELS),1):
        cells=[label]
        for target in ['roman','urdu']:
            row=b.one(d,model=model,target=target,metric='corrected_minus_original_primary_margin_gain')
            cells.append(b.interval(row,['mean','lo','hi'],file=file,ri=i,ci=len(cells)+1,decimals=3))
        lines.append(' & '.join(cells)+b.ROWEND)
    b.write_table(name,'lcc',r'Model & Roman & Urdu script',lines)

    (SUB/'latex/ending_numbers.tex').write_text('\n'.join(MACROS)+'\n',encoding='utf8')
    b.write_csv(SUB/'trace/ending_tables_evidence.csv',b.TABLE_FIELDS,b.TABLE_EVIDENCE)
    fields=list(REG[0])
    b.write_csv(SUB/'trace/ending_prose_evidence.csv',fields,REG)
    registry=SUB/'trace/number_registry.csv'
    with registry.open(encoding='utf8',newline='') as f:
        reader=csv.DictReader(f);fields=reader.fieldnames;rows=[r for r in reader if not r['id'].startswith('ending:')]
    rows+=REG
    assert len(rows)==len({r['id'] for r in rows})
    b.write_csv(registry,fields,rows)
    print(f'Ending displays: {len(b.TABLE_EVIDENCE)} source cells; {len(REG)} macros.')

if __name__=='__main__':main()

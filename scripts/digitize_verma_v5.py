"""Plot digitizer using the published PDF's vector bar coordinates (no inference)."""
from pathlib import Path
import csv, hashlib, json
import pymupdf
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/revision-v5/digitization'
LANGS=['Bengali','Bulgarian','Chinese','Hindi','Japanese','Korean','Marathi','Russian','Spanish','Urdu']
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    pdf=ROOT/'references/verma_paper.pdf';doc=pymupdf.open(pdf);rows=[];cal=[]
    for page_index,figure,model,xmin,xmax in [(17,8,'google/gemma-2-2b',70,290),(3,2,'meta-llama/Llama-3.2-1B',305,525)]:
        page=doc[page_index];drawings=page.get_drawings(extended=True)
        bars=sorted([d for d in drawings if d['type']=='fs' and d.get('fill') and abs(d['fill'][0]-.89411765)<.001 and xmin<d['rect'].x0<xmax and abs(d['rect'].width-3.7357)<.005],key=lambda d:d['rect'].x0)
        assert len(bars)==10
        y0=bars[0]['rect'].y1
        # Exact tick-stroke coordinates, calibrated to the printed tick labels.
        ticks=[d['rect'] for d in drawings if d['type']=='fs' and d.get('fill')==(0.,0.,0.) and xmin<d['rect'].x0<xmin+20 and d['rect'].height<.001 and .7<d['rect'].width<.9 and d['rect'].y0<=y0+.01]
        ticks=sorted(ticks,key=lambda r:r.y0,reverse=True)
        assert len(ticks)>=2 and abs(ticks[0].y0-y0)<.001
        ytick=ticks[1].y0
        labels=[w for w in page.get_text('words') if xmin<w[0]<ticks[0].x0 and w[4].replace('.','',1).isdigit()]
        tick_label=min(labels,key=lambda w:abs((w[1]+w[3])/2-ytick))
        tick_value=float(tick_label[4]);assert tick_value>0 and abs((tick_label[1]+tick_label[3])/2-ytick)<1
        scale=(y0-ytick)/tick_value
        solid=[d for d in drawings if d['type']=='fs' and d.get('fill') and xmin<d['rect'].x0<xmax and abs(d['rect'].width-3.7357)<.005 and abs(d['rect'].y1-y0)<.001]
        hatched=[d for d in drawings if d['type']=='clip' and d.get('scissor') and xmin<d['scissor'].x0<xmax and abs(d['scissor'].width-3.7357)<.005 and abs(d['scissor'].y1-y0)<.001]
        if len(hatched)!=20:
            hatched=[d for d in drawings if d['type']=='s' and xmin<d['rect'].x0<xmax and abs(d['rect'].width-3.7357)<.005 and abs(d['rect'].y1-y0)<.001]
        allbars=sorted([(d['rect'],'native','raw' if d['fill'][0]>.8 else 'sae') for d in solid]+[(d.get('scissor',d.get('rect')),'english',None) for d in hatched],key=lambda x:x[0].x0)
        assert len(allbars)==40,len(allbars)
        for i,(r,comparison,track) in enumerate(allbars):
            if track is None:track='sae' if i%4==1 else 'raw'
            value=(y0-r.y0)/scale
            rows.append({'figure':figure,'model':model,'language':LANGS[i//4],'track':track,'comparison':comparison,'jaccard_digitized':round(value,6),'bar_bbox_pdf_points':list(r),'selection_fraction':.01 if track=='raw' else None,'digitization_method':'PDF vector coordinates calibrated on printed axis ticks'})
        clip=pymupdf.Rect(xmin,70,xmax,y0+25)
        page.get_pixmap(matrix=pymupdf.Matrix(5,5),clip=clip).save(OUT/f'figure_{figure}_source.png')
        cal.append({'figure':figure,'page_1based':page_index+1,'zero_y':y0,'calibration_tick_y':ytick,'calibration_tick_value':tick_value,'points_per_unit':scale,'value_rounding':.000001,'conservative_reading_uncertainty':.002,'note':'Figure does not explicitly label the romanization variant. ASCII is the frozen primary operational choice from the released no_diacritics shell pipeline, not inferred from model results.'})
    (OUT/'digitized_bars.json').write_text(json.dumps(rows,indent=2)+'\n')
    (OUT/'calibration.json').write_text(json.dumps({'paper_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'paper':'arXiv:2604.05090v2','calibration':cal},indent=2)+'\n')
    with (OUT/'digitized_bars.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps([r for r in rows if r['language']=='Hindi' and r['track']=='raw' and r['comparison']=='native'],indent=2))
if __name__=='__main__':main()

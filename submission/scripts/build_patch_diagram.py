"""Compact vector explanation of the intervention; no empirical estimates."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
out=Path(__file__).resolve().parents[1]/'latex/figures'
plt.rcParams.update({'font.family':'DejaVu Serif','font.size':8.5,'pdf.fonttype':42,'ps.fonttype':42})
fig,ax=plt.subplots(figsize=(3.15,1.72))
ax.set(xlim=(0,6.3),ylim=(0,3.44));ax.axis('off')
def box(x,y,w,h,text,color):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.03,rounding_size=0.04',lw=.7,facecolor=color,edgecolor='.3'))
 ax.text(x+w/2,y+h/2,text,ha='center',va='center')
def arrow(a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=9,lw=.85,color='.2'))
box(.12,2.48,2.65,.72,'Donor: original subject\nDevanagari or control','#eef6f1')
box(3.66,2.48,2.45,.72,'Subject state\nat one layer','#eef6f1')
box(.12,1.32,2.65,.72,'Recipient question\nRoman or Urdu script','#eef2f8')
box(3.66,1.32,2.45,.72,'Subject state\nat the same layer','#fff5e9')
arrow((2.85,2.84),(3.60,2.84));arrow((2.85,1.68),(3.60,1.68))
arrow((4.88,2.42),(4.88,2.12));ax.text(3.91,2.23,'copy',ha='center',va='center')
arrow((4.88,1.26),(4.88,.97))
box(.12,.15,5.99,.72,'Continue the recipient through later layers\nChoose among the same English options','white')
fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
fig.savefig(out/'patch_schematic.pdf',metadata={'Author':'','Title':'Subject state transfer'})
plt.close(fig)

"""Participant figures: Figure 3 (output/fig_participant_accuracy.png) and
Figure 4 (output/fig_display_paired.png)."""
import os

from load_data import OUT, load
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
d=load()
C={'2D':'#2a78d6','3D':'#eb6834'}; INK='#0b0b0b'; MUTED='#52514e'; GRID='#e4e3df'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':MUTED,'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':MUTED,'axes.spines.top':False,'axes.spines.right':False})
WFS=['Programmer only','Programmer + Reviewer','Planner + Prog. + Reviewer']
LBL=['Programmer\nonly','Programmer\n+ Reviewer','Planner + Prog.\n+ Reviewer']
def panel(ax,frame,ok,title):
    x=np.arange(3); w=0.36
    for j,disp in enumerate(['2D','3D']):
        vals=[];ns=[]
        for wf in WFS:
            g=frame[(frame.wf==wf)&(frame.display==disp)]
            vals.append(ok(g).mean()*100 if len(g) else 0); ns.append((ok(g).sum(),len(g)))
        xs=x+(j-0.5)*(w+0.04)
        ax.bar(xs,vals,w,color=C[disp],label=disp,edgecolor='white',linewidth=1)
        for xi,v,(k,n) in zip(xs,vals,ns):
            ax.text(xi,v+2,f'{v:.0f}%\n({k}/{n})',ha='center',va='bottom',fontsize=7.5,color=INK)
    ax.set_xticks(x); ax.set_xticklabels(LBL); ax.set_ylim(0,119); ax.set_yticks([0,25,50,75,100])
    ax.set_yticklabels([f'{t}%' for t in [0,25,50,75,100]]); ax.yaxis.grid(True,color=GRID,lw=0.8); ax.set_axisbelow(True)
    ax.set_title(title,fontsize=10,color=INK,loc='left')
fig,axs=plt.subplots(1,2,figsize=(7.2,2.9))
panel(axs[0],d,lambda g:g.correct,'(a) Decision accuracy')
panel(axs[1],d[d.expected=='reject'],lambda g:g.decision=='reject','(b) Incorrect changes rejected')
axs[0].legend(frameon=False,loc='upper left',ncol=2,fontsize=8,bbox_to_anchor=(0,1.0))
fig.tight_layout(); fig.savefig(os.path.join(OUT,'fig_participant_accuracy.png'),dpi=300)

# per-participant paired 2D vs 3D
fig,axs=plt.subplots(1,3,figsize=(7.2,2.6))
specs=[('correct','mean',100,'(a) Accuracy (%)'),('first_after','median',1,'(b) Time to first view\nof changed code (s)'),('tlx','mean',1,'(c) Raw NASA-TLX (0–100)')]
for ax,(col,agg,scale,title) in zip(axs,specs):
    p=d.pivot_table(index='pid',columns='display',values=col,aggfunc=agg)*scale
    for _,r in p.iterrows():
        ax.plot([0,1],[r['2D'],r['3D']],color='#b9b8b2',lw=0.9,zorder=1)
    for i,disp in enumerate(['2D','3D']):
        ax.scatter(np.full(len(p),i),p[disp],s=22,color=C[disp],edgecolor='white',linewidth=0.6,zorder=2)
        m=p[disp].median()
        ax.plot([i-0.18,i+0.18],[m,m],color=INK,lw=2,zorder=3)
    ax.set_xticks([0,1]); ax.set_xticklabels(['2D','3D']); ax.set_xlim(-0.5,1.5)
    ax.set_title(title,fontsize=9.5,color=INK,loc='left'); ax.yaxis.grid(True,color=GRID,lw=0.8); ax.set_axisbelow(True)
axs[0].set_ylim(-5,105)
fig.tight_layout(); fig.savefig(os.path.join(OUT,'fig_display_paired.png'),dpi=300)
print('Saved figures to', OUT)

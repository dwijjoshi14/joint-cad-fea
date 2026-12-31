#!/usr/bin/env python3
"""Regenerate the animated simulation figure from the committed run data."""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
ROOT=pathlib.Path(__file__).resolve().parent.parent
plt.rcParams.update({"figure.facecolor":"#111318","axes.facecolor":"#111318","text.color":"#f2f2f2","axes.edgecolor":"#555","axes.labelcolor":"#f2f2f2","xtick.color":"#bbb","ytick.color":"#bbb","font.size":10})
RED="#e63946"; TEAL="#2ec4b6"; AMBER="#f4a261"; SKY="#6cb4ee"
def save(fig,update,frames,out,fps=12):
    anim=FuncAnimation(fig,update,frames=frames,interval=1000//fps)
    out.parent.mkdir(parents=True,exist_ok=True)
    anim.save(out,writer=PillowWriter(fps=fps)); print("wrote",out)
def idx(n,frames): return max(2,int(n*(frames+1)/FRAMES))
FRAMES=44

import csv
rows=[r for r in csv.DictReader(open(ROOT/"docs/modal.csv")) if r["mesh_mm"]=="2.0" or float(r["mesh_mm"])==min(float(x["mesh_mm"]) for x in csv.DictReader(open(ROOT/"docs/modal.csv")))]
rows=sorted(rows,key=lambda r:int(r["mode"]))[:6]
freq=[float(r["frequency_hz"]) for r in rows]; kinds=[r["kind"] for r in rows]
fig,ax=plt.subplots(figsize=(8,3.6))
fig.suptitle("Haptic joint CalculiX modal analysis: first modes, finest mesh")
ax.grid(alpha=.25,axis="x"); ax.set(xlabel="frequency (Hz)",xlim=(0,max(freq)*1.15))
bars=ax.barh(range(len(freq)),[0]*len(freq),color=[RED,TEAL,AMBER,SKY,TEAL,AMBER][:len(freq)])
ax.set_yticks(range(len(freq)),[f"mode {i+1} {k}" for i,k in enumerate(kinds)]); ax.invert_yaxis()
labels=[ax.text(8,i,"",va="center") for i in range(len(freq))]
def update(f):
    k=f/(FRAMES-1)
    for b,v,lab in zip(bars,freq,labels):
        b.set_width(v*k); lab.set_text(f"{v:.2f} Hz" if k>0.55 else ""); lab.set_x(v*k+8)
    return list(bars)+labels
save(fig,update,FRAMES,ROOT/"docs/simulation.gif")

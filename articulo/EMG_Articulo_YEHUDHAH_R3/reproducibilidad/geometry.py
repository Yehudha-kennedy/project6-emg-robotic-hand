"""Image-plane bend angle, not a 3-D joint ROM. Manual landmarks in original pixel coordinates."""
from pathlib import Path
import csv, math
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Arc
ROOT=Path(__file__).resolve().parent
P=ROOT/'photos'
rows=[('A','flexion_1.jpg',[(116,514),(226,510),(306,565)]),('B','flexion_2.jpg',[(283,505),(448,524),(554,582)]),('C','flexion_2.jpg',[(342,458),(492,482),(594,523)]),('D','flexion_3.jpg',[(490,495),(255,469),(80,460)])]
def angle(p):
 a,b,c=np.array(p,dtype=float); u=b-a; v=c-b
 return math.degrees(math.atan2(abs(u[0]*v[1]-u[1]*v[0]),float(u@v)))
with open(ROOT/'geometry.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['chain','image','Ax_px','Ay_px','Bx_px','By_px','Cx_px','Cy_px','projected_bend_deg'])
 for name,file,p in rows:w.writerow([name,file,*np.array(p).flatten(),round(angle(p),2)])
fig,axs=plt.subplots(1,4,figsize=(10.2,4.4),layout='constrained')
for ax,file,label,crop in zip(axs,['extension.png','flexion_1.jpg','flexion_2.jpg','flexion_3.jpg'],'abcd',[(0,185,900,1160),(0,350,760,950),(0,350,750,950),(0,350,850,1000)]):
 im=Image.open(P/file); ax.imshow(im); ax.set_xlim(crop[0],crop[2]);ax.set_ylim(crop[3],crop[1]); ax.axis('off');ax.set_title(f'({label})',loc='left',fontsize=11,fontweight='bold')
 for name,f,p in rows:
  if f!=file:continue
  pp=np.array(p); col='#00e5ff' if name!='C' else '#ffd55a'; ax.plot(pp[:,0],pp[:,1],'-o',color=col,lw=1.7,ms=3,markeredgecolor='black',markeredgewidth=.4); b=pp[1]; ax.annotate(f'{name}: {angle(p):.0f}°',b,xytext=(4,13 if name!='C' else -17),textcoords='offset points',fontsize=8,color='white',fontweight='bold',bbox=dict(boxstyle='round,pad=.18',fc='#17222e',ec='none',alpha=.9))
fig.savefig(ROOT.parent/'manuscrito/figures/posture_geometry.pdf',bbox_inches='tight');plt.close(fig)
for n,f,p in rows:print(n,round(angle(p),2))

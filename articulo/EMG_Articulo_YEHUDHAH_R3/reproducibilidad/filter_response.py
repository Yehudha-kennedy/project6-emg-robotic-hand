"""Reconstruct the DIGITAL M3 controller from its published SOS; no measured EMG is used."""
from pathlib import Path
import csv
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
FS=1000.0
SOS=np.array([[0.051199793,0.102399586,0.051199793,1,-1.061389644,0.619519613],[1,-2,1,1,-1.581030677,0.759694979],[0.963653884,-1.791965444,0.963653884,1,-1.791965444,0.927307768],[0.963653884,-1.404946898,0.963653884,1,-1.404946898,0.927307768]])
expected=signal.butter(2,[65,150],btype='bandpass',fs=FS,output='sos')
assert np.allclose(SOS[:2],expected,atol=1e-8,rtol=0)
for i,(f,q) in enumerate([(60,5),(120,10)],2):
    b,a=signal.iirnotch(f,q,fs=FS)
    assert np.allclose(SOS[i],np.r_[b,a],atol=1e-8,rtol=0)
assert all(np.max(np.abs(np.roots(s[3:])))<1 for s in SOS)
with (ROOT/'filter_coefficients.csv').open('w',newline='') as file:
    w=csv.writer(file);w.writerow(['section','b0','b1','b2','a0','a1','a2']);w.writerows([[i+1,*s] for i,s in enumerate(SOS)])
f=np.linspace(0,250,10001); _,h=signal.sosfreqz(SOS,worN=f,fs=FS);_,bp=signal.sosfreqz(SOS[:2],worN=f,fs=FS)
plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(6.8,2.4));ax.plot(f,20*np.log10(np.maximum(abs(bp),1e-6)),color='#677483',linestyle='--',label='Butterworth only');ax.plot(f,20*np.log10(np.maximum(abs(h),1e-6)),color='#163f67',label='Full cascade');ax.axvspan(65,150,color='#9ec4dc',alpha=.16);ax.axvline(60,color='#999999',lw=.7,ls=':');ax.axvline(120,color='#999999',lw=.7,ls=':');ax.set(xlabel='Frequency (Hz)',ylabel='Magnitude (dB)',xlim=(0,250),ylim=(-65,3));ax.grid(alpha=.18);ax.legend(loc='lower right',frameon=False,fontsize=8);fig.tight_layout();fig.savefig(ROOT.parent/'manuscrito/figures/filter_response.pdf',bbox_inches='tight');plt.close(fig)
a=.01; tau=-1/(FS*np.log(1-a));fc=FS/(2*np.pi)*np.arccos(1-a*a/(2*(1-a)))
print(f'Coefficient match and stability: PASS; EMA tau={tau:.6f} s; fc={fc:.6f} Hz')

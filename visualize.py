"""Generate figures from the real simulation outputs."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

COLORS = ['#b45309','#475569','#2563eb','#0891b2','#15803d','#7c3aed']


def plot_results(summary, traces, output):
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'figure.dpi': 160})
    fig, ax = plt.subplots(figsize=(9,4.1), layout='constrained')
    ax.axvspan(20,35,color='#f59e0b',alpha=.16,label='Flash sale (40 orders/min)')
    for c, color in zip([3,4,5,6,7,8], COLORS):
        points=[r for r in traces if r['scenario']=='flash' and r['servers']==c]
        ax.step([r['minute'] for r in points],[r['queue'] for r in points],
                where='post',label=f'{c} servers',color=color,lw=1.3)
    ax.set(xlabel='Simulated time (minutes)',ylabel='Orders waiting (not in service)',
           title='Queue length over time | Flash sale, replication 1',xlim=(0,60))
    ax.grid(axis='y',alpha=.22); ax.legend(ncol=3,fontsize=8,loc='upper left')
    fig.savefig(output/'queue_over_time.png',dpi=200); plt.close(fig)

    fig, (ax, bx) = plt.subplots(1,2,figsize=(9,4),layout='constrained')
    data=[r for r in summary if r['scenario']=='flash']
    xs=np.arange(len(data)); waits=np.array([r['mean_wait_s'] for r in data])
    lo=waits-np.array([r['wait_ci_low_s'] for r in data])
    hi=np.array([r['wait_ci_high_s'] for r in data])-waits
    ax.bar(xs,waits,color=COLORS,yerr=[lo,hi],capsize=3)
    ax.axhline(30,color='#b91c1c',ls='--',lw=1.5,label='30 s target')
    ax.set(xticks=xs,xticklabels=[r['servers'] for r in data],xlabel='Servers',ylabel='Mean wait (seconds)',title='Waiting time (95% CI)')
    ax.legend(fontsize=8); ax.grid(axis='y',alpha=.2)
    bx.bar(xs,[r['utilization_pct'] for r in data],color=COLORS)
    bx.set(xticks=xs,xticklabels=[r['servers'] for r in data],xlabel='Servers',ylabel='Time-weighted utilization (%)',title='Resource utilization',ylim=(0,105))
    bx.grid(axis='y',alpha=.2)
    fig.savefig(output/'configuration_comparison.png',dpi=200); plt.close(fig)

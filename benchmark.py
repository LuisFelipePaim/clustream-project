"""Sondas controladas de complexidade; não substituem comparações de qualidade."""
from pathlib import Path
import hashlib
import json
from time import perf_counter
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from clustream import CluStream
from experiments import Config


def complexity_probe(cfg: Config, root=Path('.')):
    out = Path(root)/'results'/cfg.mode
    table = out/'tables'/'complexity_controlled.csv'
    signature = hashlib.sha256(Path(__file__).read_bytes()+Path(__file__).with_name('clustream.py').read_bytes()).hexdigest()
    manifest = out/'logs'/'complexity_signature.json'
    if table.exists() and manifest.exists() and json.loads(manifest.read_text())['sha256']==signature:
        return pd.read_csv(table)
    default_n = 1000 if cfg.mode=='FAST' else 3000
    base = dict(n=default_n,d=10,m=50,k=3,l=2)
    sweeps = dict(n=[500,1000,3000] if cfg.mode=='FAST' else [1000,3000,6000],
                  d=[2,10,33],m=list(cfg.budgets),k=[2,3,6],l=[1,2,4])
    rows=[]
    for variable,values in sweeps.items():
        for value in values:
            parameters = dict(base,**{variable:value})
            for repetition in range(1 if cfg.mode=='FAST' else 3):
                for workload in ['ordinary','merge_pressure']:
                    rng=np.random.default_rng(cfg.seed+repetition)
                    # Mesma distribuição e ordem entre níveis comparáveis de um sweep.
                    x=rng.normal(size=(parameters['n'],parameters['d']))
                    model=CluStream(parameters['k'],parameters['m'],
                                    radius_factor=2 if workload=='ordinary' else .01,
                                    time_window=10**9,macro_gap=1000,snapshot_interval=100,
                                    l=parameters['l'],seed=cfg.seed+repetition)
                    latency={'absorption':[],'merge':[],'creation':[]}
                    start=perf_counter()
                    for point in x:
                        online_before=model.timing['online']
                        absorption_before=model.counters['absorptions']
                        merge_before=model.counters['merges']
                        model.learn_one(point)
                        event='absorption' if model.counters['absorptions']>absorption_before else (
                            'merge' if model.counters['merges']>merge_before else 'creation')
                        latency[event].append(model.timing['online']-online_before)
                    elapsed=perf_counter()-start
                    # Medição de macro separada após o treino, com mesmos resumos.
                    macro_start=perf_counter()
                    model.update_macro()
                    macro_s=perf_counter()-macro_start
                    rows.append(dict(variable=variable,value=value,workload=workload,seed=cfg.seed+repetition,
                                     **parameters,total_s=elapsed,macro_query_s=macro_s,
                                     throughput=parameters['n']/elapsed,
                                     absorption_median_us=np.median(latency['absorption'])*1e6 if latency['absorption'] else np.nan,
                                     merge_median_us=np.median(latency['merge'])*1e6 if latency['merge'] else np.nan,
                                     absorption_count=len(latency['absorption']),merge_count=len(latency['merge']),
                                     snapshot_count=model.pyramid.n_snapshots,
                                     history_numeric_bytes=model.pyramid.numeric_bytes,
                                     lineage_ids=sum(len(mc.ancestors) for mc in model.micro_clusters)))
    result=pd.DataFrame(rows)
    result.to_csv(table,index=False)
    manifest.write_text(json.dumps(dict(sha256=signature,notes='Tempos suplementares; não são prova de ordem assintótica. Sem tracemalloc.')),
                        encoding='utf8')
    return result


def complexity_figure(cfg: Config, root=Path('.')):
    from reporting import save
    data=complexity_probe(cfg,root)
    fig,axes=plt.subplots(2,3,figsize=(14,9),layout='constrained')
    for ax,variable,label in zip(axes.flat,['n','d','m','k','l'],
                               ['Objetos N','Dimensões d','Micro-clusters m','Macro-clusters k','Expoente de retenção l']):
        for workload,group in data[data.variable==variable].groupby('workload'):
            metric='macro_query_s' if variable=='k' else 'total_s'
            means=group.groupby('value')[metric].mean()
            ax.plot(means.index,means,marker='o',label=workload)
        ax.set(title=f'Variação controlada de {variable}',xlabel=label,ylabel='Tempo de consulta macro (s)' if variable=='k' else 'Tempo de treino (s)')
        ax.legend(fontsize=8)
    ax=axes.flat[-1]
    for event in ['absorption','merge']:
        subset=data[(data.variable=='m') & (data.workload=='merge_pressure')]
        means=subset.groupby('value')[event+'_median_us'].mean()
        ax.plot(means.index,means,marker='o',label=event)
    ax.set(title='Latência online: absorção versus fusão',xlabel='Micro-clusters m',ylabel='Mediana de duração (µs/objeto)')
    ax.legend()
    fig.suptitle(f'{cfg.mode} — sondas de complexidade; uma variável por vez\nBase: d=10, m=50, k=3, l=2; temporização sem métricas e sem tracemalloc')
    save(fig,Path(root)/'results'/cfg.mode/'figures'/'complexity_controlled')
    return data


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['FAST','FULL'],default='FAST')
    args=parser.parse_args()
    complexity_figure(Config(mode=args.mode))

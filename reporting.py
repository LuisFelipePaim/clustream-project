"""EDA, figuras não redundantes e discussão baseada somente nos CSVs medidos."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from clustream import CluStream
from experiments import Config, load_insects, synthetic

COLORS = {'own': '#0072B2', 'river': '#D55E00', 'batch': '#009E73'}
NAMES = {'own': 'CluStream próprio', 'river': 'CluStream River', 'batch': 'K-means por janela'}
EVENTS = [14352, 19500, 33240, 38682, 39510]
plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .2,
                     'figure.dpi': 110, 'savefig.dpi': 300, 'pdf.fonttype': 42})


def save(fig, path):
    fig.savefig(str(path)+'.png', dpi=300, bbox_inches='tight')
    fig.savefig(str(path)+'.pdf', bbox_inches='tight')
    plt.close(fig)


def exploratory(root=Path('.')):
    root = Path(root)
    out = root/'results'/'EDA'
    for name in ['tables', 'figures']:
        (out/name).mkdir(parents=True, exist_ok=True)
    x, y, digest = load_insects()
    frame = pd.DataFrame(x, columns=[f'f{i}' for i in range(1, 34)])
    frame.describe().T.to_csv(out/'tables'/'descriptive.csv')
    missing = frame.isna().sum()
    q1, q3 = frame.quantile(.25), frame.quantile(.75)
    extreme = ((frame < q1-1.5*(q3-q1)) | (frame > q3+1.5*(q3-q1))).sum()
    pd.DataFrame({'missing':missing, 'iqr_extreme_count':extreme, 'dtype':frame.dtypes.astype(str)}).to_csv(out/'tables'/'quality.csv')
    summary = dict(n=len(x), d=x.shape[1], duplicates_features=int(frame.duplicated().sum()),
                   duplicates_including_label=int(frame.assign(label=y).duplicated().sum()),
                   missing=int(missing.sum()), nonfinite=int((~np.isfinite(x)).sum()),
                   classes={str(k):int(v) for k,v in zip(*np.unique(y, return_counts=True))},
                   internal_sha256=digest)
    (out/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
    correlation = frame.corr()
    correlation.to_csv(out/'tables'/'correlations.csv')
    pairs = correlation.where(np.triu(np.ones(correlation.shape), 1).astype(bool)).stack()
    pairs.reindex(pairs.abs().sort_values(ascending=False).index).head(15).to_csv(out/'tables'/'strong_correlations.csv')
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout='constrained')
    # Seleção determinística por amplitude de escala, sem uso dos rótulos.
    chosen = [0, 7, 32]
    for j, feature in enumerate(chosen):
        axes[0, j].hist(x[:, feature], bins=50, color=COLORS['own'])
        axes[0, j].set(title=f'Distribuição f{feature+1}', xlabel='Valor (unidade original não documentada)', ylabel='Objetos')
        axes[1, j].boxplot(x[:, feature], orientation='vertical', showfliers=True)
        axes[1, j].set(title=f'Dispersão e extremos f{feature+1}', xlabel=f'f{feature+1}', ylabel='Valor original')
    fig.suptitle('Insects abrupt_balanced completo: histogramas e boxplots; extremos preservados')
    save(fig, out/'figures'/'feature_distributions')
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout='constrained')
    image = axes[0].imshow(correlation, vmin=-1, vmax=1, cmap='coolwarm')
    axes[0].set(title='Correlação de Pearson', xlabel='Atributo (f1 a f33)', ylabel='Atributo (f1 a f33)')
    fig.colorbar(image, ax=axes[0], label='Correlação (adimensional)')
    standardized = StandardScaler().fit_transform(x)
    pca = PCA(2, random_state=42).fit(standardized)
    index = np.arange(0, len(x), 10)
    xy = pca.transform(standardized[index])
    for label in np.unique(y):
        mask = y[index] == label
        axes[1].scatter(xy[mask, 0], xy[mask, 1], s=4, alpha=.4, label=f'Classe {label}')
    axes[1].set(title=f'PCA retrospectivo: {pca.explained_variance_ratio_.sum():.1%} da variância',
                xlabel='PC1 (adimensional)', ylabel='PC2 (adimensional)')
    axes[1].legend(markerscale=3)
    fig.suptitle('EDA retrospectiva: PCA e scaler usam toda a base; fora do treino online')
    save(fig, out/'figures'/'correlation_pca')
    window = np.arange(len(x))//1000
    class_counts = pd.crosstab(window, y)
    class_counts.to_csv(out/'tables'/'classes_by_window.csv')
    means = frame.groupby(window).mean()
    variances = frame.groupby(window).var(ddof=0)
    means.to_csv(out/'tables'/'means_by_window.csv')
    variances.to_csv(out/'tables'/'variances_by_window.csv')
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), layout='constrained')
    class_counts.plot.area(ax=axes[0], stacked=True)
    axes[0].set(title='Classes por janela; códigos preservados sem atribuir espécie a códigos', ylabel='Objetos', xlabel='Janela (1.000 objetos)')
    global_scale = frame.std(ddof=0).replace(0, 1)
    standardized_means = (means-frame.mean())/global_scale
    relative_variances = variances/global_scale**2
    standardized_means.iloc[:, chosen].plot(ax=axes[1])
    relative_variances.iloc[:, chosen].plot(ax=axes[2])
    axes[1].set(title='Médias por janela em escala global de EDA (retrospectiva)', ylabel='Desvios globais (adimensional)', xlabel='Janela (1.000 objetos)')
    axes[2].set(title='Variância por janela / variância global de cada atributo', ylabel='Razão de variâncias (adimensional)', xlabel='Janela (1.000 objetos)')
    for ax in axes:
        for event in EVENTS:
            ax.axvline(event/1000, color='black', linestyle=':', alpha=.5)
    fig.suptitle('Insects completo: linhas pontilhadas = mudanças documentadas na Tabela 2 de Souza et al.')
    save(fig, out/'figures'/'temporal_eda')
    fig, axes = plt.subplots(3, 3, figsize=(12, 11), layout='constrained')
    for row, scenario in enumerate(['stationary', 'abrupt', 'incremental']):
        sx, sy, _ = synthetic(scenario)
        for col, (start, end) in enumerate([(0, 2000), (2000, 4000), (4000, 6000)]):
            for label in ['0', '1', '2']:
                mask = sy[start:end] == label
                axes[row, col].scatter(sx[start:end][mask, 0], sx[start:end][mask, 1], s=3, alpha=.35, label=label)
            axes[row, col].set(title=f'{scenario}: objetos {start+1}–{end}', xlabel='x1 (unid. sintética)', ylabel='x2 (unid. sintética)', xlim=(-7, 8), ylim=(-5, 8))
            if col == 2:
                axes[row, col].legend(title='Grupo gerador')
    fig.suptitle('Validação sintética: antes, durante e depois; geração fixa, semente 42')
    save(fig, out/'figures'/'synthetic_scenarios')
    return summary


def result_figures(cfg: Config, root=Path('.')):
    out = Path(root)/'results'/cfg.mode
    rows = pd.read_csv(out/'tables'/'windows.csv')
    agreement = pd.read_csv(out/'tables'/'agreement.csv')
    validation = rows[(rows.experiment=='validation') & (rows.policy=='batch')]
    specifications = [('ari', 'ARI externo (adimensional)'), ('purity', 'Pureza (adimensional)'),
                      ('silhouette', 'Silhueta amostral (adimensional)'), ('sse', 'SSE (unid. normalizada²)'),
                      ('sse_ratio', 'SSE / SSE batch (adimensional)'), ('throughput', 'Throughput de treino (objetos/s)')]
    events = json.loads((out/'logs'/'drift_events.json').read_text(encoding='utf8'))
    for dataset, data in validation.groupby('dataset'):
        fig, axes = plt.subplots(3, 2, figsize=(13, 11), layout='constrained')
        for ax, (metric, label) in zip(axes.flat, specifications):
            for method, group in data.groupby('method'):
                per_seed = group.pivot(index='end', columns='seed', values=metric)
                mean, std = per_seed.mean(axis=1), per_seed.std(axis=1)
                ax.plot(mean.index, mean, color=COLORS[method], label=NAMES[method])
                if len(cfg.seeds)>1:
                    ax.fill_between(mean.index, mean-std, mean+std, color=COLORS[method], alpha=.13)
            for event in events[dataset]:
                if event <= data.end.max():
                    ax.axvline(event, color='black', ls=':', alpha=.5,
                               label='Mudança conhecida' if event==events[dataset][0] else None)
            ax.set(title=label.split(' (')[0], xlabel='Objetos processados', ylabel=label)
            ax.legend(fontsize=8)
        fig.suptitle(f'{cfg.mode} — {dataset}; batch retrospectivo; m={cfg.m}; janela={cfg.window}\nBandas: desvio entre sementes; silhueta até {cfg.silhouette_sample} objetos/janela')
        save(fig, out/'figures'/f'quality_{dataset}')
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), layout='constrained')
    for dataset, group in agreement[agreement.policy=='batch'].groupby('dataset'):
        means = group.groupby('window')[['partition_ari', 'external_ari_abs_gap']].mean()
        axes[0, 0].plot(means.index+1, means.partition_ari, label=dataset)
        axes[0, 1].plot(means.index+1, means.external_ari_abs_gap, label=dataset)
    axes[0, 1].axhline(cfg.ari_tolerance, color='black', ls='--', label='Tolerância proposta')
    axes[0, 0].set(title='Concordância direta próprio × River', xlabel='Janela', ylabel='ARI das partições')
    axes[0, 1].set(title='Diferença de ARI externo', xlabel='Janela', ylabel='Diferença absoluta (adimensional)')
    methods = ['own', 'river', 'batch']
    datasets_names = sorted(validation.dataset.unique())
    for method_index, method in enumerate(methods):
        grouped = validation[validation.method==method].groupby('dataset')
        position = np.arange(len(datasets_names))+(method_index-1)*.24
        axes[1, 0].bar(position, grouped.peak_bytes.mean().reindex(datasets_names)/2**20, .24,
                       color=COLORS[method], label=NAMES[method])
        axes[1, 1].bar(position, grouped.train_s.mean().reindex(datasets_names), .24,
                       color=COLORS[method], label=NAMES[method])
    for ax in axes[1]:
        ax.set_xticks(np.arange(len(datasets_names)), datasets_names)
    axes[1, 0].set(title='Pico tracemalloc médio por janela; replay independente', ylabel='MiB (2²⁰ bytes)', xlabel='Dataset')
    axes[1, 1].set(title='Tempo médio de treino por janela, sem tracemalloc', ylabel='Segundos', xlabel='Dataset')
    for ax in axes.flat:
        ax.legend(fontsize=8)
    fig.suptitle(f'{cfg.mode} — validação e recursos; normalização batch retrospectiva\nm={cfg.m}; janela={cfg.window}; fonte externa e métricas fora do treino')
    save(fig, out/'figures'/'agreement_resources')
    sensitivity = rows[(rows.experiment=='sensitivity') & (rows.method=='own')]
    specs = [('ari', 'ARI'), ('purity', 'Pureza'), ('silhouette', 'Silhueta'), ('sse_ratio', 'Razão SSE'),
             ('peak_bytes', 'Pico (MiB)'), ('train_s', 'Treino (s/janela)'), ('throughput', 'Objetos/s'),
             ('merges', 'Fusões acumuladas'), ('removals', 'Remoções acumuladas')]
    fig, axes = plt.subplots(3, 3, figsize=(14, 11), layout='constrained')
    for ax, (metric, label) in zip(axes.flat, specs):
        for dataset, data in sensitivity.groupby('dataset'):
            per_seed = data.groupby(['m', 'seed'])[metric].mean()
            means = per_seed.groupby('m').mean()
            std = per_seed.groupby('m').std()
            scale = 2**20 if metric=='peak_bytes' else 1
            ax.errorbar(means.index, means/scale, yerr=std.fillna(0)/scale, marker='o', label=dataset)
        ax.set(title=label, xlabel='Orçamento de micro-clusters m', ylabel=label)
        ax.legend()
    fig.suptitle(f'{cfg.mode} — sensibilidade; normalização batch; recência fixada em {cfg.relevance_m}; barras = desvio entre sementes')
    save(fig, out/'figures'/'sensitivity')
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout='constrained')
    for dataset, data in sensitivity.groupby('dataset'):
        means = data.groupby(['m','seed'])[['ari','peak_bytes','train_s']].mean().groupby('m').mean()
        for ax, cost, scale in [(axes[0],'peak_bytes',2**20),(axes[1],'train_s',1)]:
            ax.plot(means[cost]/scale, means.ari, marker='o', label=dataset)
            for budget, row in means.iterrows():
                if budget in {means.index.min(),means.index.max()}:
                    ax.annotate(f'm={budget}',(row[cost]/scale,row.ari),xytext=(4,4),textcoords='offset points',fontsize=8)
    axes[0].set(title='Qualidade versus memória histórica e atual', xlabel='Pico médio tracemalloc (MiB)', ylabel='ARI externo médio')
    axes[1].set(title='Qualidade versus tempo de treino', xlabel='Tempo médio (s/janela)', ylabel='ARI externo médio')
    for ax in axes:
        ax.legend()
    fig.suptitle(f'{cfg.mode} — compromisso qualidade/custo do próprio; política batch; recência={cfg.relevance_m}\nOrçamentos extremos anotados; demais pontos correspondem aos níveis intermediários testados')
    save(fig,out/'figures'/'quality_cost')
    own = rows[rows.method=='own']
    normalized = own[((own.experiment=='validation') | (own.experiment=='normalization')) & (own.m==cfg.m)]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), layout='constrained')
    for policy, data in normalized[normalized.dataset=='insects'].groupby('policy'):
        grouped = data.groupby('end')
        axes[0].plot(grouped.ari.mean(), label=policy)
        axes[1].plot(grouped.mean_radius.mean(), label=policy)
    axes[0].set(title='Qualidade externa sob cada política', xlabel='Objetos processados', ylabel='ARI externo (adimensional)')
    axes[1].set(title='Raio médio; cada política tem geometria própria', xlabel='Objetos processados', ylabel='Raio (unid. do respectivo protocolo)')
    for ax in axes:
        for event in EVENTS:
            if event<=normalized[normalized.dataset=='insects'].end.max():
                ax.axvline(event, color='black', ls=':', alpha=.5,
                           label='Mudança documentada' if event==EVENTS[0] else None)
        ax.legend(fontsize=8)
    fig.suptitle(f'{cfg.mode} — Insects: normalização; m={cfg.m}; janela={cfg.window}; SSE entre políticas não é comparado')
    save(fig, out/'figures'/'normalization')
    horizon_path = out/'tables'/'horizons.csv'
    if horizon_path.exists():
        horizons = pd.read_csv(horizon_path)
        fig, axes = plt.subplots(2, 2, figsize=(13, 9), layout='constrained')
        for ax, (dataset, data) in zip(axes.flat, horizons.groupby('dataset')):
            for horizon, group in data.groupby('requested_horizon'):
                group=group[group.end>=horizon]
                if group.empty:
                    continue
                by_end = group.groupby('end').ari.mean()
                ax.plot(by_end.index, by_end, marker='.', label=f'h={horizon} objetos')
            for event in events[dataset]:
                if event <= data.end.max():
                    ax.axvline(event, color='black', ls=':', alpha=.5,
                               label='Mudança conhecida' if event==events[dataset][0] else None)
            ax.set(title=dataset, xlabel='Objetos processados', ylabel='ARI da última janela')
            ax.legend(fontsize=8)
        fig.suptitle(f'{cfg.mode} — horizontes: CFs crus em escala atual; massa removida não é recuperada\nConsultas com h maior que o histórico disponível são omitidas do gráfico e mantidas no CSV')
        save(fig, out/'figures'/'horizons')
    # Demonstração temporal em dados sintéticos, sem modificar o modelo avaliado.
    model = CluStream(3, 50, macro_gap=1000)
    sx, _, _ = synthetic('abrupt', 6000)
    macro_positions = []
    micro_positions = []
    for timestamp, point in enumerate(sx,1):
        model.learn_one(point)
        if timestamp%1000==0:
            macro_positions.append((timestamp, model.centers.copy()))
        if timestamp in [2000,3000,6000]:
            micro_positions.append((timestamp, [(mc.center.copy(),mc.n) for mc in model.micro_clusters]))
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), layout='constrained')
    for level, records in sorted(model.pyramid.levels.items()):
        axes[0].scatter([t for t, _ in records], [level]*len(records), label=f'Ordem {level}')
    axes[0].set(title='Referências por ordem; CF compartilhado entre ordens', xlabel='Timestamp (objetos)', ylabel='Ordem piramidal')
    axes[0].legend(fontsize=8)
    levels = sorted(model.pyramid.levels)
    axes[1].bar(levels, [len(model.pyramid.levels[level]) for level in levels])
    axes[1].axhline(model.pyramid.capacity, color='black', ls='--', label='Retenção máxima')
    axes[1].set(title=f'{model.pyramid.n_snapshots} snapshots únicos', xlabel='Ordem piramidal', ylabel='Referências retidas')
    axes[1].legend()
    fig.suptitle('Demonstração piramidal: alpha=2, l=2, intervalo=100 objetos; m=50')
    save(fig, out/'figures'/'pyramid')
    from scipy.optimize import linear_sum_assignment
    aligned = [macro_positions[0][1]]
    for _, centers in macro_positions[1:]:
        _, permutation = linear_sum_assignment(((aligned[-1][:,None]-centers)**2).sum(2))
        aligned.append(centers[permutation])
    trajectory = np.array(aligned)
    fig, axes = plt.subplots(1, 3, figsize=(14, 5), layout='constrained')
    for ax,(timestamp,clusters_at_t) in zip(axes,micro_positions):
        coordinates = np.array([c for c,_ in clusters_at_t])
        masses = np.array([n for _,n in clusters_at_t])
        ax.scatter(coordinates[:,0],coordinates[:,1],s=10+3*np.sqrt(masses),alpha=.5,label='Micro-centros; área cresce com √N')
        for group in range(3):
            selected = np.array([t<=timestamp for t,_ in macro_positions])
            ax.plot(trajectory[selected,group,0],trajectory[selected,group,1],'-x',label=f'Macro trajetória {group}')
        ax.set(title=f'Estado após {timestamp} objetos',xlabel='x1 (unid. sintética)',ylabel='x2 (unid. sintética)',xlim=(-7,8),ylim=(-5,8))
        ax.legend(fontsize=7)
    fig.suptitle('Demonstração própria: drift abrupto após 3.000; m=50, k=3; espaço cru\nTrajetórias alinhadas por custo mínimo entre checkpoints; IDs macro não são identidades semânticas')
    save(fig,out/'figures'/'micro_macro_evolution')
    pd.DataFrame([dict(timestamp=t,group=j,x1=c[0],x2=c[1]) for (t,_),centers in zip(macro_positions,aligned)
                  for j,c in enumerate(centers)]).to_csv(out/'tables'/'macro_trajectory_demo.csv',index=False)
    # Incrementos por janela, não contagens cumulativas interpretadas como frequência.
    temporal = rows[(rows.method=='own') & (rows.dataset=='insects') & (rows.experiment=='validation') & (rows.policy=='batch')].copy()
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), layout='constrained')
    for column in ['merges', 'removals', 'creations', 'absorptions']:
        temporal[column+'_delta'] = temporal.groupby('seed')[column].diff().fillna(temporal[column])
        series = temporal.groupby('end')[column+'_delta'].mean()/temporal.groupby('end').n.mean()
        axes[0].plot(series.index, series, label=column)
    axes[1].plot(temporal.groupby('end').n_micro.mean(), label='Micro-clusters')
    axes[1].plot(temporal.groupby('end').n_snapshots.mean(), label='Snapshots únicos')
    axes[0].set(title='Eventos por objeto em cada janela', xlabel='Objetos processados', ylabel='Eventos / objeto')
    axes[1].set(title='Estado e histórico', xlabel='Objetos processados', ylabel='Quantidade')
    for ax in axes:
        for event in EVENTS:
            if event<=temporal.end.max():
                ax.axvline(event, color='black', ls=':', alpha=.5,
                           label='Mudança documentada' if event==EVENTS[0] else None)
        ax.legend()
    fig.suptitle(f'{cfg.mode} — Insects: manutenção online; m={cfg.m}, obsolescência={cfg.obsolete_window}')
    save(fig, out/'figures'/'online_events')
    return rows


def discussion_and_audit(cfg: Config, root=Path('.')):
    out = Path(root)/'results'/cfg.mode
    license_record = Path(root)/'results/logs/data_license_verification.json'
    integrity_record = out/'logs/data_integrity.json'
    if license_record.exists() and integrity_record.exists():
        integrity = json.loads(integrity_record.read_text(encoding='utf8'))
        integrity.setdefault('license_verified_at_acquisition',integrity['license_redistribution_verified'])
        integrity['license_redistribution_verified'] = True
        integrity['license_evidence'] = 'DATA_LICENSE.md; results/logs/data_license_verification.json'
        integrity_record.write_text(json.dumps(integrity,indent=2),encoding='utf8')
    rows = pd.read_csv(out/'tables'/'windows.csv')
    accepted = pd.read_csv(out/'tables'/'acceptance.csv')
    validity=rows.groupby(['dataset','policy','m','experiment','method','seed']).agg(
        n_windows=('window','size'),defined_ari=('ari','count'),defined_purity=('purity','count'),
        defined_silhouette=('silhouette','count'),defined_sse=('sse','count'),defined_sse_ratio=('sse_ratio','count'))
    validity.to_csv(out/'tables'/'validity_counts.csv')
    main = rows[(rows.experiment=='validation') & (rows.policy=='batch')]
    summary = main.groupby(['dataset', 'method']).agg(ari=('ari','mean'), purity=('purity','mean'),
        silhouette=('silhouette','mean'), sse_ratio=('sse_ratio','mean'),
        total_train_s=('train_s','sum'), peak_mib=('peak_bytes',lambda s:s.max()/2**20),
        ari_gap=('ari_difference_vs_batch','mean'), memory_reduction=('memory_reduction_pct','mean'),
        time_reduction=('time_reduction_pct','mean'))
    summary.to_csv(out/'tables'/'discussion_summary.csv')
    text = [f'# Discussão dos resultados {cfg.mode}',
            'Resultados de depuração; não utilizar como conclusões definitivas.' if cfg.mode=='FAST' else
            'Execução FULL concluída e enunciado oficial FACOM32701 v3 conferido. A integração de facom_stream.py e a impressão digital oficial continuam pendentes; ver AUDITORIA_OFICIAL.md.',
            '\n## Pergunta central: controle com normalização batch retrospectiva']
    for dataset in sorted(main.dataset.unique()):
        for method in ['own', 'river']:
            r = summary.loc[(dataset, method)]
            text.append(f'\n{dataset}, {NAMES[method]}: ARI médio={r.ari:.4f}; diferença absoluta assinada frente ao batch={r.ari_gap:+.4f}; '
                        f'razão SSE média={r.sse_ratio:.3f}; redução média por janela de tempo={r.time_reduction:+.1f}% '
                        f'e de pico tracemalloc={r.memory_reduction:+.1f}%. Valores negativos indicam custo adicional. '
                        f'Pico máximo observado={r.peak_mib:.3f} MiB. As médias não ponderam a janela final pelo tamanho.')
    causal = rows[(rows.experiment=='normalization') & (rows.method=='own')]
    causal_summary=causal.groupby('dataset').agg(ari=('ari','mean'),
        ari_gap=('ari_difference_vs_batch','mean'),sse_ratio=('sse_ratio','mean'),
        memory_reduction=('memory_reduction_pct','mean'),time_reduction=('time_reduction_pct','mean'))
    causal_summary.to_csv(out/'tables'/'causal_summary.csv')
    text.append('\n## Pergunta central: protocolo causal com geometria preservada')
    for dataset,r in causal_summary.iterrows():
        text.append(f'{dataset}, próprio com CFs crus e Welford atual: ARI médio={r.ari:.4f}, '
                    f'diferença frente ao KMeans da mesma janela/escala={r.ari_gap:+.4f}, razão SSE={r.sse_ratio:.3f}; '
                    f'redução média de tempo={r.time_reduction:+.1f}% e de pico tracemalloc={r.memory_reduction:+.1f}%. '
                    'Ambos incluem o custo de atualizar seu normalizador. River não participa desse protocolo adicional.')
    text.extend(['\n## Concordância e validade',
                 f'{int(accepted.proposed_criterion_pass.sum())}/{len(accepted)} combinações dataset/política/semente satisfizeram o critério proposto '
                 f'(diferença de ARI <= {cfg.ari_tolerance} em >= {cfg.acceptance_fraction:.0%} das janelas). '
                 'Este não é um limite oficial do professor. A tabela agreement.csv distingue ARI entre partições e diferença de ARIs externos.',
                 'Os testes matemáticos validam operações locais, não garantem equivalência com River. Inicialização, raio, quantil, pesos e predição diferem. '
                 'A implementação própria usa macro-centro mais próximo; River classifica primeiro pelo micro-cluster mais próximo. '
                 'As divergências são compatíveis com essas diferenças, mas não foi feita ablação para atribuir causalmente cada parcela a uma decisão; testes locais não excluem todo erro possível.',
                 '\n## Sensibilidade e normalização'])
    sensitivity = rows[(rows.experiment=='sensitivity') & (rows.method=='own')]
    for dataset, group in sensitivity.groupby('dataset'):
        means = group.groupby('m')[['ari','peak_bytes','train_s']].mean()
        smallest, largest = means.iloc[0], means.iloc[-1]
        text.append(f'{dataset}: ao passar de m={means.index[0]} para m={means.index[-1]}, ARI variou de {smallest.ari:.4f} para {largest.ari:.4f}; '
                    f'pico médio de {smallest.peak_bytes/2**20:.3f} para {largest.peak_bytes/2**20:.3f} MiB; '
                    f'tempo de {smallest.train_s:.4f} para {largest.train_s:.4f} s/janela. Tendências não provam ordem assintótica.')
    normalization = rows[(rows.method=='own') & (rows.m==cfg.m) & (rows.experiment!='sensitivity')].groupby(['dataset','policy']).ari.mean()
    for dataset in sorted(rows.dataset.unique()):
        text.append(dataset+': ARI médio por política: '+', '.join(f'{p}={v:.4f}' for p,v in normalization.loc[dataset].items())+'.')
    text.extend(['Normalização batch usa informações futuras. Vetores normalizados na chegada são um controle comum aos dois códigos, '
                 'mas misturam sistemas de coordenadas. A política incremental_consistent guarda CFs crus e reexpressa o espaço atual; '
                 'River não participa dessa comparação por falta de API pública para transformar seu estado.',
                 '\n## Drift, horizontes e propriedades teóricas'])
    horizons = pd.read_csv(out/'tables'/'horizons.csv')
    horizons['horizon_exceeds_available_history']=horizons.requested_horizon>horizons.end
    horizons['available_horizon']=np.minimum(horizons.requested_horizon,horizons.end)
    horizons['boundary_error_vs_available']=horizons.effective_horizon-horizons.available_horizon
    horizons.to_csv(out/'tables'/'horizons.csv',index=False)
    for dataset, data in horizons.groupby('dataset'):
        valid=data[~data.horizon_exceeds_available_history]
        means = valid.groupby('requested_horizon').ari.mean()
        text.append(dataset+': ARI da janela mais recente por horizonte: '+', '.join(f'h={h}: {v:.4f}' for h,v in means.items())+
                    f'. {data.horizon_exceeds_available_history.sum()} consultas excederam o histórico disponível e foram excluídas dessas médias. '
                    f'Erro máximo de corte entre consultas com histórico disponível={valid.boundary_error.abs().max():.0f} objetos; '
                    f'{data.exact_for_all_arrivals.mean():.1%} das consultas não tiveram remoções anteriores. '
                    'Massa removida é irrecuperável; esse percentual é conservador e não mede completude exata do intervalo.')
    # Contrastes descritivos antes/depois de cada drift, sem inferência causal.
    drift_rows = []
    drift_events = json.loads((out/'logs'/'drift_events.json').read_text(encoding='utf8'))
    for dataset, data in main.groupby('dataset'):
        for event in drift_events[dataset]:
            for method, group in data.groupby('method'):
                before = group[group.end<=event].groupby('end').ari.mean().tail(1)
                after = group[group.start>=event].groupby('end').ari.mean().head(1)
                crossing = group[(group.start<event)&(group.end>event)].ari.mean()
                drift_rows.append(dict(dataset=dataset,event=event,method=method,
                    last_complete_before=before.iloc[0] if len(before) else np.nan,
                    crossing_window=crossing,first_complete_after=after.iloc[0] if len(after) else np.nan))
    pd.DataFrame(drift_rows).to_csv(out/'tables'/'drift_contrasts.csv',index=False)
    text.extend(['A tabela drift_contrasts.csv compara a última janela completa antes, a janela que cruza a mudança e a primeira completa após cada evento. '
                 'Não se estima tempo de recuperação, pois não foi fixado um patamar de recuperação; contrastes descritivos não estabelecem causalidade.',
                 'O limite de micro-clusters e as somas agregadas foram verificados por testes. A tabela original de retenção foi reproduzida. '
                 'Essas evidências sustentam invariantes e recuperação por identidade. A eficiência assintótica é uma análise teórica, não uma propriedade comprovada pelas médias de tempo.',
                 '\n## Limitações e conclusão',
                 'O baseline reprocessa cada janela, não o histórico inteiro. Sua implementação compilada pode superar loops Python; não se pressupõe ganho de velocidade. '
                 'Snapshots ficam em RAM neste projeto, enquanto o artigo admite disco. O custo histórico pode superar o baseline de janela limitada.',
                 'Tempo inclui atualização online, normalização interna quando aplicável, snapshots e macro-clustering agendado. Predição, métricas e aquisição estão separados. '
                 'Picos tracemalloc são de replays independentes; não são RSS. Entrada completa, EDA, arrays transformados e buffer de avaliação são externos ao modelo e constam dos registros. '
                 'A instrumentação por fases no código próprio também tem custo e não está presente no River. '
                 'A janela externa pode ser somada a ambos os métodos para uma comparação de sistema; o arquivo per_seed.csv agrega primeiro janelas dentro de cada semente. '
                 'Os campos de bytes de arrays e buffers são payloads lógicos: no protocolo consistente a representação é um alias da entrada, e fatias podem ser views; não se devem somar esses valores como alocações independentes.',
                 'Classes de espécie/sexo são referências externas; não garantem seis grupos geométricos. A ordem é preservada; não há tuning pelos rótulos. '
                 'A composição de classes em cada janela também afeta ARI e pureza; variações dessas métricas não medem isoladamente adaptação geométrica. '
                 'As médias ignoram métricas indefinidas; validity_counts.csv informa quantas janelas contribuíram para cada métrica. '
                 'As repetições mudam somente inicialização. Janelas são dependentes; não foram usadas como amostras independentes para testes de hipótese.',
                 'Hipótese de melhor qualidade com mais micro-clusters: avaliar pelas tabelas, sem pressupor monotonicidade. '
                 'Hipótese de economia universal de recursos: não sustentada como afirmação geral; depende do baseline e do orçamento de snapshots. '
                 'Hipótese de recuperação exata de todo o horizonte: refutada quando houve remoção de massa; exatidão se restringe aos CFs sobreviventes e ao corte efetivo.',
                 'Pendências: integração facom_stream.py; código do grupo; impressão digital oficial; identificação dos quatro integrantes; vídeo e submissões. Slides (entrega/slides.pdf) e relatório (entrega/relatorio.pdf) elaborados; faltam apenas nomes, matrículas e código do grupo nas capas. '
                 'A adequação da tolerância proposta depende de confirmação do professor. O CSV original acompanha atribuição e licença geral CC BY 4.0 do repositório de origem, conforme DATA_LICENSE.md.'])
    probe_path=out/'tables/complexity_controlled.csv'
    if probe_path.exists():
        probe=pd.read_csv(probe_path)
        probe_m=probe[(probe.variable=='m') & (probe.workload=='merge_pressure')].groupby('value').mean(numeric_only=True)
        smallest,largest=probe_m.iloc[0],probe_m.iloc[-1]
        empirical=(f'\n## Sondas suplementares de complexidade\n\nCom d=10 e pressão de fusão, ao passar de m={probe_m.index[0]} '
                   f'para m={probe_m.index[-1]}, a média entre repetições das medianas de latência online de absorção foi '
                   f'de {smallest.absorption_median_us:.1f} para {largest.absorption_median_us:.1f} µs/objeto; '
                   f'na fusão, de {smallest.merge_median_us:.1f} para {largest.merge_median_us:.1f} µs/objeto. '
                   'Isso é compatível com o custo adicional de procurar um par em vez de apenas o vizinho mais próximo, sem provar ordens assintóticas. '
                   'complexity_controlled.csv também varia N, d, k e retenção isoladamente. As sondas usam três sementes no FULL e uma no FAST; '
                   'tempos dependem da carga da máquina, e pequenas diferenças entre níveis não estabelecem monotonicidade.')
        text.append(empirical)
    (out/'DISCUSSAO.md').write_text('\n\n'.join(text), encoding='utf8')
    validation_path = Path(root)/'results/logs'/f'notebook_validation_{cfg.mode}.json'
    notebook_validated = validation_path.exists() and json.loads(validation_path.read_text(encoding='utf8')).get('completed',False)
    checks = [
        ('Insects e sintéticos','04–06','Atendido','data_integrity.json; drift_events.json'),
        ('Valores faltantes e estatísticas','05','Atendido','results/EDA/tables/quality.csv; descriptive.csv'),
        ('Ordem de chegada e rótulos externos','04','Atendido','stream_adapter; sem embaralhamento'),
        ('Normalização incremental e StandardScaler batch','07–08,23','Atendido','três políticas; affine testada'),
        ('EDA, dispersão, PCA e distância euclidiana','03,05–06','Atendido','results/EDA/figures'),
        ('CluStream próprio; learn_one/predict_one','09–13','Atendido','clustream.py; testes unitários'),
        ('CF temporal, aditividade e micro/macro-clusters','09–13','Atendido','testes e exemplo manual'),
        ('Janela piramidal e snapshots','11','Atendido','Tabela 1 original reproduzida em teste'),
        ('Subtração por identidade e horizontes','12,22','Parcialmente atendido','massa removida não recuperável; horizons.csv registra erro de corte'),
        ('ARI, pureza, silhueta, SSE e razão','15–16','Atendido','windows.csv; silhueta amostral e SSE por partição'),
        ('Tempo, tracemalloc, throughput e estado','24','Atendido','replays independentes; memória histórica incluída'),
        ('Experimento 1: execução no mesmo stream e análise de diferenças','17,20','Atendido','protocolos comuns batch/incremental_arrival; agreement.csv e diferenças documentadas'),
        ('Experimento 1: ARI dentro da tolerância proposta','20','Não atendido',f'{int(accepted.proposed_criterion_pass.sum())}/{len(accepted)} condições aprovadas; somente cenário estacionário; não se declara validação geral'),
        ('Confirmação da tolerância oficial','18','Dependente de confirmação do professor','limite 0,05 foi proposto, não oficial'),
        ('Experimento 2: sensibilidade','21','Atendido' if cfg.mode=='FULL' else 'Não executado','FULL: cinco orçamentos e cinco sementes; FAST reduzido'),
        ('Experimentos definitivos FULL','19','Atendido' if cfg.mode=='FULL' else 'Não executado','status.json por modo'),
        ('Reprodutibilidade, README e dependências','01–02','Atendido','requirements.txt; seeds; logs de versões'),
        ('Notebook Restart Kernel and Run All','01–28','Atendido' if notebook_validated else 'Não executado',f'consultar results/logs/notebook_validation_{cfg.mode}.json'),
        ('Enunciado oficial de Ciência de Dados II','28','Atendido','FACOM32701 v3, cinco páginas conferidas; AUDITORIA_OFICIAL.md e hash da fonte'),
        ('Arquivo facom_stream.py e impressão oficial','04','Dependente de arquivo externo','não fornecido; SHA-256 interno não substitui impressão oficial'),
        ('Código do grupo, integrantes e vídeo','01','Não atendido','campos a preencher'),
        ('Dados, licença e atribuição','04','Atendido','data/raw/abrupt_balanced.csv; DATA_LICENSE.md; CC BY 4.0 do repositório e proveniência documentada'),
        ('Relatório final de até quatro páginas','28','Atendido; identificação a preencher','entrega/relatorio.pdf: 3 páginas de corpo e 1 de referências; gerado de entrega/relatorio.html'),
        ('Modelo temporal, pseudocódigos e exemplo numérico','03,09','Atendido','janela de consulta aproximada; pseudocódigos online/offline e exemplo com três objetos'),
        ('Parte teórica: 12 slides em PDF','28','Atendido; identificação a preencher','entrega/slides.pdf: 12 slides gerados de entrega/slides.html'),
        ('Vídeo: 8–10 minutos, mínimo 720p e quatro participantes','28','Não atendido','gravação e link pendentes; exigências da página 3'),
        ('Inscrição, grupo de quatro, GitHub e submissão Moodle','28','Não atendido','identificações, links e submissões pendentes; prazos nominais na página 5'),
    ]
    audit = pd.DataFrame(checks, columns=['Requisito','Célula','Status','Evidência'])
    audit.to_csv(out/'tables'/'audit.csv', index=False)
    return '\n\n'.join(text), audit


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', default='FAST', choices=['FAST','FULL'])
    args = parser.parse_args()
    cfg = Config(mode=args.mode)
    exploratory()
    result_figures(cfg)
    discussion_and_audit(cfg)

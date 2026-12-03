"""Aquisição, protocolo comum e exportação. Rótulos usados somente em métricas."""
from __future__ import annotations
import argparse
import hashlib
import inspect
import json
import platform
import sys
import tracemalloc
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import psutil
from river import cluster, datasets
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from clustream import CluStream, OnlineStandardizer


@dataclass
class Config:
    mode: str = 'FAST'
    seed: int = 42
    k_insects: int = 6
    m: int = 50
    m_values: tuple = (10, 20, 50, 100, 200)
    window: int = 1000
    n_runs: int = 5
    variant: str = 'abrupt_balanced'
    radius_factor: float = 2.
    obsolete_window: int = 1000
    relevance_m: int = 50  # fixo na sensibilidade; não confundir com orçamento q
    initialization_buffer: int = 0  # singleton progressivo; não há buffer de objetos
    macro_gap: int = 1000
    snapshot_interval: int = 100
    pyramid_alpha: int = 2
    pyramid_l: int = 2
    horizons: tuple = (1000, 5000, 10000)
    silhouette_sample: int = 250
    synthetic_full_n: int = 6000
    fast_n: int = 3000
    ari_tolerance: float = .05
    acceptance_fraction: float = .90

    def __post_init__(self):
        self.mode = self.mode.upper()
        if self.mode not in {'FAST', 'FULL'}:
            raise ValueError('Modo deve ser FAST ou FULL')

    @property
    def seeds(self):
        return list(range(self.seed, self.seed+(1 if self.mode == 'FAST' else self.n_runs)))

    @property
    def budgets(self):
        return (10, 50) if self.mode == 'FAST' else self.m_values


def environment():
    return dict(python=sys.version, os=platform.platform(), processor=platform.processor(),
                ram_total_bytes=psutil.virtual_memory().total,
                ram_available_bytes=psutil.virtual_memory().available,
                versions={p: version(p) for p in ['numpy', 'pandas', 'scipy', 'scikit-learn',
                          'river', 'matplotlib', 'psutil', 'nbformat', 'nbclient', 'threadpoolctl']},
                river_signature=str(inspect.signature(cluster.CluStream)))


def stream_adapter(variant='abrupt_balanced'):
    """Único ponto a substituir após receber a interface oficial facom_stream.py."""
    feature_names = [f'f{i}' for i in range(1, 34)]
    for x, label in datasets.Insects(variant=variant):
        yield np.array([float(x[name]) for name in feature_names]), str(label)


def load_insects():
    pairs = list(stream_adapter())  # Somente aquisição/EDA; fora da memória do modelo.
    x = np.array([p[0] for p in pairs])
    y = np.array([p[1] for p in pairs])
    digest = hashlib.sha256(x.astype('<f8').tobytes()+('\n'.join(y)).encode()).hexdigest()
    if x.shape != (52848, 33) or len(np.unique(y)) != 6:
        raise ValueError(f'Base incompatível: {x.shape}, classes={np.unique(y)}')
    if not np.isfinite(x).all():
        raise ValueError('Insects possui valores inválidos; requer política causal explícita')
    return x, y, digest


def synthetic(scenario='stationary', n=6000, seed=42):
    rng = np.random.default_rng(seed)
    labels = rng.integers(0, 3, n)
    initial = np.array([[-4., -2.], [4., -2.], [0., 5.]])
    final = initial + np.array([[5., 4.], [-5., 4.], [3., -6.]])
    t = np.arange(n)
    if scenario == 'stationary':
        mix, events = np.zeros(n), []
    elif scenario == 'abrupt':
        mix, events = (t >= n//2).astype(float), [n//2]
    elif scenario == 'incremental':
        mix = np.clip((t-n//3)/(n//3), 0, 1)
        events = [n//3, 2*(n//3)]
    else:
        raise ValueError('Cenário desconhecido')
    centers = initial[labels]*(1-mix[:, None])+final[labels]*mix[:, None]
    return centers+rng.normal(0, .6, size=(n, 2)), labels.astype(str), events


def prepare(x: np.ndarray, policy: str):
    """Transformações independentes dos rótulos; custo medido separadamente."""
    start = perf_counter()
    if policy == 'batch':
        z = StandardScaler().fit_transform(x)
    elif policy == 'incremental_arrival':
        scaler = OnlineStandardizer()
        z = np.empty_like(x)
        for i, point in enumerate(x):
            scaler.update(point)
            z[i] = scaler.transform(point)
    elif policy == 'incremental_consistent':
        z = x  # O modelo próprio mantém CFs crus e Welford interno.
    else:
        raise ValueError('Política desconhecida')
    return z, perf_counter()-start


def make_model(method: str, k: int, m: int, seed: int, cfg: Config, policy: str):
    if method == 'own':
        return CluStream(k, m, cfg.radius_factor, cfg.obsolete_window, cfg.macro_gap,
                         cfg.snapshot_interval, cfg.pyramid_alpha, cfg.pyramid_l,
                         seed, 'raw' if policy == 'incremental_consistent' else 'fixed', cfg.relevance_m)
    if method == 'river':
        return cluster.CluStream(n_macro_clusters=k, max_micro_clusters=m,
                                 micro_cluster_r_factor=cfg.radius_factor,
                                 time_window=cfg.obsolete_window, time_gap=cfg.macro_gap, seed=seed)
    raise ValueError('Método desconhecido')


def metrics(x, truth, labels, indices):
    """SSE de centroides recalculados da partição, mesma convenção para todos."""
    labels = np.asarray(labels)
    if any(v is None for v in labels):
        return dict(ari=np.nan, purity=np.nan, silhouette=np.nan, sse=np.nan,
                    silhouette_n=0, undefined_reason='macro-clusters indisponíveis')
    clusters = np.unique(labels)
    purity_total, sse = 0, 0.
    for label in clusters:
        mask = labels == label
        purity_total += np.unique(truth[mask], return_counts=True)[1].max()
        sse += float(((x[mask]-x[mask].mean(axis=0))**2).sum())
    sample_labels = labels[indices]
    n_unique = len(np.unique(sample_labels))
    reason = ''
    silhouette = np.nan
    if 1 < n_unique < len(indices):
        silhouette = silhouette_score(x[indices], sample_labels)
    else:
        reason = 'silhueta indefinida: amostra com um cluster ou n_clusters>=n'
    return dict(ari=adjusted_rand_score(truth, labels), purity=purity_total/len(x),
                silhouette=silhouette, sse=sse, silhouette_n=len(indices), undefined_reason=reason)


def windows(n, size):
    for start in range(0, n, size):
        yield start, min(start+size, n)


def quality_pass(x, y, method, k, m, seed, cfg, policy, temporal=False):
    model = None if method == 'batch' else make_model(method, k, m, seed, cfg, policy)
    baseline_scaler = OnlineStandardizer() if method == 'batch' and policy == 'incremental_consistent' else None
    results, predictions, horizon_rows = [], [], []
    for start, end in windows(len(x), cfg.window):
        xw, yw = x[start:end], y[start:end]
        if len(xw) <= k:
            results.append(dict(window=start//cfg.window, end=end, n=len(xw),
                                undefined_reason='janela final insuficiente', ari=np.nan))
            predictions.append(np.full(len(xw), None))
            continue
        start_train = perf_counter()
        if method == 'batch':
            if baseline_scaler is not None:
                for point in xw:
                    baseline_scaler.update(point)
                xw = baseline_scaler.transform(xw)
            model = KMeans(n_clusters=k, random_state=seed, n_init=10).fit(xw)
        else:
            for point in xw:
                model.learn_one(dict(enumerate(point)) if method == 'river' else point)
            # Não antecipa macro-clustering além do calendário comum.
        train_s = perf_counter()-start_train
        start_predict = perf_counter()
        if method == 'batch':
            labels = model.predict(xw)
        else:
            labels = np.array([model.predict_one(dict(enumerate(p)) if method == 'river' else p) for p in xw])
        predict_s = perf_counter()-start_predict
        eval_x = model.scaler.transform(xw) if policy == 'incremental_consistent' and method == 'own' else xw
        # No protocolo consistente, macro pode estar em escala anterior na janela final;
        # predict_one usa a escala de sua última atualização, enquanto métricas usam escala atual.
        indices = np.sort(np.random.default_rng(cfg.seed+start).choice(
            len(xw), min(cfg.silhouette_sample, len(xw)), replace=False))
        start_metrics = perf_counter()
        values = metrics(eval_x, yw, labels, indices)
        metrics_s = perf_counter()-start_metrics
        if method == 'own':
            history_bytes = model.pyramid.numeric_bytes
            counters = model.counters.copy()
            n_mc, n_snapshots = len(model.micro_clusters), model.pyramid.n_snapshots
            timing = {f'{key}_cumulative_s': val for key, val in model.timing.items()}
            radii = np.mean([mc.radius(cfg.radius_factor, model.scaler.scale if model.scaler else None)
                             for mc in model.micro_clusters])
        elif method == 'river':
            history_bytes, counters, timing = 0, {}, {}
            n_mc, n_snapshots = len(model.micro_clusters), 0
            radii = np.mean([mc.radius(cfg.radius_factor) for mc in model.micro_clusters.values()])
        else:
            history_bytes, counters, timing = 0, {}, {}
            n_mc, n_snapshots, radii = 0, 0, np.nan
        results.append(dict(window=start//cfg.window, start=start, end=end, n=len(xw), **values,
                            train_s=train_s, predict_s=predict_s, metrics_s=metrics_s,
                            throughput=len(xw)/train_s, n_micro=n_mc, n_snapshots=n_snapshots,
                            history_numeric_bytes=history_bytes, mean_radius=radii,
                            evaluation_buffer_bytes=xw.nbytes+yw.nbytes,
                            **counters, **timing))
        predictions.append(labels)
        if temporal and method == 'own':
            # Consulta compara com baseline sobre a mesma janela e na mesma escala.
            batch_ref = KMeans(k, n_init=10, random_state=seed).fit(eval_x)
            batch_scores = metrics(eval_x, yw, batch_ref.labels_, indices)
            for horizon in cfg.horizons:
                query_start = perf_counter()
                centers, metadata = model.get_macro_clusters_for_horizon(horizon)
                query_s = perf_counter()-query_start
                if centers is not None:
                    h_labels = ((eval_x[:, None]-centers)**2).sum(2).argmin(1)
                    scores = metrics(eval_x, yw, h_labels, indices)
                else:
                    scores = dict(ari=np.nan, sse=np.nan, undefined_reason='micro-clusters insuficientes no horizonte')
                horizon_rows.append(dict(window=start//cfg.window, end=end, query_s=query_s,
                                         batch_sse=batch_scores['sse'], **metadata, **scores))
    return pd.DataFrame(results), predictions, pd.DataFrame(horizon_rows), model


def memory_pass(x, method, k, m, seed, cfg, policy):
    """Replay independente. Entrada externa pré-existente não entra em tracemalloc.

    Pico absoluto por janela inclui estado vivo anterior; exclui aquisição,
    métricas, predições e buffer de avaliação externo. Não mede RSS.
    """
    import gc
    gc.collect()
    tracemalloc.start()
    model = None
    rows = []
    try:
        model = None if method == 'batch' else make_model(method, k, m, seed, cfg, policy)
        scaler = OnlineStandardizer() if method == 'batch' and policy == 'incremental_consistent' else None
        for start, end in windows(len(x), cfg.window):
            tracemalloc.reset_peak()
            if end-start <= k:
                rows.append(dict(window=start//cfg.window, peak_bytes=np.nan, state_bytes=np.nan))
                continue
            if method == 'batch':
                # Janela já externa, como a fonte externa dos algoritmos incrementais.
                # O custo comum de mantê-la é reportado separadamente.
                xw = x[start:end]
                if scaler is not None:
                    for point in xw:
                        scaler.update(point)
                    xw = scaler.transform(xw)
                model = KMeans(k, random_state=seed, n_init=10).fit(xw)
            else:
                for point in x[start:end]:
                    model.learn_one(dict(enumerate(point)) if method == 'river' else point)
            current, peak = tracemalloc.get_traced_memory()
            rows.append(dict(window=start//cfg.window, peak_bytes=peak, state_bytes=current))
    finally:
        tracemalloc.stop()
    return pd.DataFrame(rows)


def run_suite(cfg: Config, root: Path = Path('.'), resume=True):
    root = Path(root)
    out = root/'results'/cfg.mode
    for folder in [out/'tables', out/'figures', out/'logs', out/'cache']:
        folder.mkdir(parents=True, exist_ok=True)
    env = environment()
    (out/'logs'/'environment.json').write_text(json.dumps(env, indent=2), encoding='utf8')
    (out/'logs'/'config.json').write_text(json.dumps(asdict(cfg), indent=2), encoding='utf8')
    (out/'logs'/'river_source.py').write_text(inspect.getsource(cluster.CluStream), encoding='utf8')
    full_x, full_y, digest = load_insects()
    (out/'logs'/'data_integrity.json').write_text(json.dumps(dict(
        n=len(full_x), d=full_x.shape[1], classes=list(np.unique(full_y)), internal_sha256=digest,
        official_fingerprint=None, original_order=True, license_redistribution_verified=False), indent=2), encoding='utf8')
    insects_n = cfg.fast_n if cfg.mode == 'FAST' else len(full_x)
    synth_n = cfg.fast_n if cfg.mode == 'FAST' else cfg.synthetic_full_n
    sources = {'insects': (full_x[:insects_n], full_y[:insects_n], [14352, 19500, 33240, 38682, 39510])}
    sources.update({name: synthetic(name, synth_n, cfg.seed) for name in ['stationary', 'abrupt', 'incremental']})
    (out/'logs'/'drift_events.json').write_text(json.dumps({k:v[2] for k,v in sources.items()}, indent=2), encoding='utf8')
    source_hash = hashlib.sha256((Path(__file__).read_bytes()+Path(__file__).with_name('clustream.py').read_bytes()
                                  +json.dumps(asdict(cfg), sort_keys=True).encode()+digest.encode()
                                  +json.dumps(env['versions'], sort_keys=True).encode())).hexdigest()[:16]
    all_rows, all_horizons, agreements = [], [], []
    def run_one(name, x, y, policy, seed, m, experiment, methods):
        k = cfg.k_insects if name == 'insects' else 3
        z, prep_s = prepare(x, policy)
        pair_predictions, pair_frames = {}, {}
        for method in methods:
            key = f'{source_hash}_{name}_{policy}_{seed}_{m}_{experiment}_{method}'
            cache = out/'cache'/f'{key}.pkl'
            context = dict(dataset=name, policy=policy, seed=seed, m=m, method=method,
                           experiment=experiment, mode=cfg.mode, preprocessing_s=prep_s,
                           input_array_bytes=x.nbytes, representation_bytes=z.nbytes)
            if resume and cache.exists():
                frame, pred, temporal = pd.read_pickle(cache)
            else:
                print(f'{cfg.mode}: {name} {policy} seed={seed} m={m} {experiment} {method}', flush=True)
                frame, pred, temporal, trained_model = quality_pass(z, y, method, k, m, seed, cfg, policy,
                                                                    temporal=experiment=='normalization')
                del trained_model
                memory = memory_pass(z, method, k, m, seed, cfg, policy)
                frame = frame.merge(memory, on='window', validate='one_to_one')
                pd.to_pickle((frame, pred, temporal), cache)
            frame = frame.assign(**context)
            all_rows.append(frame)
            pair_predictions[method], pair_frames[method] = pred, frame
            if not temporal.empty:
                all_horizons.append(temporal.assign(**context))
        if 'own' in pair_predictions and 'river' in pair_predictions:
            for window, (a, b) in enumerate(zip(pair_predictions['own'], pair_predictions['river'])):
                comparable = all(v is not None for v in a) and all(v is not None for v in b)
                own_row, river_row = pair_frames['own'].iloc[window], pair_frames['river'].iloc[window]
                gap = abs(own_row.ari-river_row.ari)
                agreements.append(dict(dataset=name, policy=policy, seed=seed, m=m, experiment=experiment,
                                       window=window, partition_ari=adjusted_rand_score(a, b) if comparable else np.nan,
                                       external_ari_abs_gap=gap, within_proposed_tolerance=bool(gap <= cfg.ari_tolerance)))
        # Checkpoint consolidado após cada comparação completa.
        pd.concat(all_rows, ignore_index=True).to_csv(out/'tables'/'windows_partial.csv', index=False)

    # Um único thread nativo reduz ruído e evita oversubscription em janelas pequenas.
    with threadpool_limits(limits=1):
        for name, (x, y, _) in sources.items():
            for policy in ['batch', 'incremental_arrival']:
                for seed in cfg.seeds:
                    run_one(name, x, y, policy, seed, cfg.m, 'validation', ['own', 'river', 'batch'])
            for seed in cfg.seeds:
                run_one(name, x, y, 'incremental_consistent', seed, cfg.m, 'normalization', ['own', 'batch'])
        # Sensibilidade em ambos os tipos de base; outros parâmetros constantes.
        for name in ['insects', 'abrupt']:
            x, y, _ = sources[name]
            for m in cfg.budgets:
                for seed in cfg.seeds:
                    run_one(name, x, y, 'batch', seed, m, 'sensitivity', ['own', 'batch'])
    rows = pd.concat(all_rows, ignore_index=True)
    # Baseline da comparação correspondente; coerência de objetos/representação.
    keys = ['dataset', 'policy', 'seed', 'm', 'experiment', 'window']
    baseline = rows[rows.method == 'batch'][keys+['sse', 'train_s', 'peak_bytes', 'ari']].rename(
        columns={c:f'batch_{c}' for c in ['sse', 'train_s', 'peak_bytes', 'ari']})
    rows = rows.merge(baseline, on=keys, how='left', validate='many_to_one')
    rows['sse_ratio'] = np.where(rows.batch_sse > 0, rows.sse/rows.batch_sse, np.nan)
    rows['ari_difference_vs_batch'] = rows.ari-rows.batch_ari
    rows['time_reduction_pct'] = 100*(rows.batch_train_s-rows.train_s)/rows.batch_train_s
    rows['memory_reduction_pct'] = 100*(rows.batch_peak_bytes-rows.peak_bytes)/rows.batch_peak_bytes
    rows.to_csv(out/'tables'/'windows.csv', index=False)
    agreement = pd.DataFrame(agreements)
    agreement.to_csv(out/'tables'/'agreement.csv', index=False)
    acceptance = agreement.groupby(['dataset', 'policy', 'seed'], as_index=False).agg(
        fraction_within_tolerance=('within_proposed_tolerance', 'mean'),
        mean_partition_ari=('partition_ari', 'mean'), max_external_gap=('external_ari_abs_gap', 'max'))
    acceptance['proposed_criterion_pass'] = acceptance.fraction_within_tolerance >= cfg.acceptance_fraction
    acceptance.to_csv(out/'tables'/'acceptance.csv', index=False)
    if all_horizons:
        pd.concat(all_horizons, ignore_index=True).to_csv(out/'tables'/'horizons.csv', index=False)
    # Agrega janelas dentro de cada repetição antes de resumir sementes.
    values = ['ari', 'purity', 'silhouette', 'sse_ratio', 'train_s', 'peak_bytes', 'throughput',
              'ari_difference_vs_batch', 'memory_reduction_pct', 'time_reduction_pct']
    per_seed = rows.groupby(['dataset', 'policy', 'm', 'experiment', 'method', 'seed'])[values].mean()
    per_seed.to_csv(out/'tables'/'per_seed.csv')
    summary = per_seed.groupby(['dataset', 'policy', 'm', 'experiment', 'method']).agg(['mean', 'std', 'median'])
    summary.to_csv(out/'tables'/'summary.csv')
    status = dict(mode=cfg.mode, completed=True, rows=len(rows), configurations=len(all_rows),
                  interpretation='definitivo sem validação oficial' if cfg.mode=='FULL' else 'depuração, não definitivo')
    (out/'logs'/'status.json').write_text(json.dumps(status, indent=2), encoding='utf8')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['FAST', 'FULL'], default='FAST')
    parser.add_argument('--no-resume', action='store_true')
    args = parser.parse_args()
    run_suite(Config(mode=args.mode), resume=not args.no_resume)

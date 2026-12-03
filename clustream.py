"""CluStream educacional: implementação própria, sem dependência de River/sklearn."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from statistics import NormalDist
from time import perf_counter
import numpy as np


def nonnegative(value: np.ndarray | float, reference=1.0):
    """Aceita somente resíduos negativos compatíveis com arredondamento."""
    value = np.asarray(value, dtype=float)
    tolerance = 1e-10 * np.maximum(1.0, np.abs(reference))
    if np.any(value < -tolerance):
        raise ArithmeticError("Variância negativa além da tolerância numérica")
    return np.maximum(value, 0.0)


class OnlineStandardizer:
    """Média e variância populacional com Welford; update antes de transform."""
    def __init__(self):
        self.n = 0
        self.mean = None
        self.m2 = None

    def update(self, x: np.ndarray) -> OnlineStandardizer:
        x = np.asarray(x, float)
        if not np.isfinite(x).all():
            raise ValueError("Atributos devem ser finitos")
        if self.n == 0:
            self.mean, self.m2 = np.zeros_like(x), np.zeros_like(x)
        self.n += 1
        delta = x - self.mean
        self.mean += delta / self.n
        self.m2 += delta * (x - self.mean)
        return self

    @property
    def scale(self) -> np.ndarray:
        if not self.n:
            raise ValueError("Normalizador ainda vazio")
        std = np.sqrt(nonnegative(self.m2 / self.n))
        return np.where(std > 1e-12, std, 1.0)

    def transform(self, x: np.ndarray) -> np.ndarray:
        return (x - self.mean) / self.scale


@dataclass
class MicroCluster:
    """CF temporal (N, LS, SS, LT, ST), sem os objetos individuais.

    Ancestors contém apenas IDs necessários para snapshots ainda retidos.
    """
    n: int
    ls: np.ndarray
    ss: np.ndarray
    lt: float
    st: float
    uid: int = -1
    ancestors: set[int] = field(default_factory=set)

    @classmethod
    def point(cls, x: np.ndarray, timestamp: float, uid: int = -1) -> MicroCluster:
        x = np.asarray(x, float)
        return cls(1, x.copy(), x*x, timestamp, timestamp*timestamp, uid, {uid})

    def insert(self, x: np.ndarray, timestamp: float) -> None:
        self.n += 1
        self.ls += x
        self.ss += x*x
        self.lt += timestamp
        self.st += timestamp*timestamp

    @property
    def center(self) -> np.ndarray:
        return self.ls / self.n

    @property
    def variance(self) -> np.ndarray:
        return nonnegative(self.ss/self.n - self.center**2, self.ss/self.n)

    @property
    def time_mean(self) -> float:
        return self.lt / self.n

    @property
    def time_variance(self) -> float:
        return float(nonnegative(self.st/self.n - self.time_mean**2, self.st/self.n))

    def radius(self, factor: float = 2.0, scale=None) -> float:
        variance = self.variance if scale is None else self.variance/scale**2
        return factor * float(np.sqrt(variance.sum()))

    def relevance_stamp(self, m: int) -> float:
        if self.n < 2*m:
            return self.time_mean
        return self.time_mean + np.sqrt(self.time_variance)*NormalDist().inv_cdf(m/(2*self.n))

    def copy(self, lineage=True) -> MicroCluster:
        return MicroCluster(self.n, self.ls.copy(), self.ss.copy(), self.lt,
                            self.st, self.uid, self.ancestors.copy() if lineage else set())

    def merge(self, other: MicroCluster, uid: int) -> MicroCluster:
        return MicroCluster(self.n+other.n, self.ls+other.ls, self.ss+other.ss,
                            self.lt+other.lt, self.st+other.st, uid,
                            self.ancestors | other.ancestors | {self.uid, other.uid, uid})

    def subtract(self, other: MicroCluster) -> MicroCluster | None:
        """Chamador deve comprovar que other representa subconjunto disjunto compatível."""
        if other.n > self.n:
            raise ValueError("Subtração com massa negativa")
        if other.n == self.n:
            if not (np.allclose(self.ls, other.ls) and np.allclose(self.ss, other.ss)
                    and np.isclose(self.lt, other.lt) and np.isclose(self.st, other.st)):
                raise ValueError("CFs incompatíveis com massa igual")
            return None
        result = MicroCluster(self.n-other.n, self.ls-other.ls, self.ss-other.ss,
                              self.lt-other.lt, self.st-other.st, self.uid)
        _ = result.variance, result.time_variance
        return result

    def affine(self, mean: np.ndarray, scale: np.ndarray) -> MicroCluster:
        """Transforma CF sob uma mesma transformação afim diagonal, scale>0."""
        if np.any(scale <= 0):
            raise ValueError("Escalas devem ser positivas")
        result = self.copy()
        result.ls = (self.ls-self.n*mean)/scale
        result.ss = (self.ss-2*mean*self.ls+self.n*mean**2)/scale**2
        _ = result.variance
        return result


def weighted_kmeans(x: np.ndarray, weights: np.ndarray, k: int, seed: int = 42,
                    max_iter: int = 100, tol: float = 1e-6, n_init: int = 5):
    """Lloyd ponderado e inicialização k-means++; retorno (centros, objetivo)."""
    x, weights = np.asarray(x, float), np.asarray(weights, float)
    if x.ndim != 2 or len(x) < k or k < 1 or np.any(weights <= 0):
        raise ValueError("Dimensões, pesos ou k inválidos")
    rng = np.random.default_rng(seed)
    best_centers, best_loss = None, np.inf
    for _ in range(n_init):
        chosen = [int(rng.choice(len(x), p=weights/weights.sum()))]
        while len(chosen) < k:
            distance = ((x[:, None]-x[chosen])**2).sum(axis=2).min(axis=1)
            probability = weights*distance
            available = np.setdiff1d(np.arange(len(x)), chosen)
            chosen.append(int(rng.choice(len(x), p=probability/probability.sum()))
                          if probability.sum() > 0 else int(available[0]))
        centers = x[chosen].copy()
        for _ in range(max_iter):
            distances = ((x[:, None]-centers)**2).sum(axis=2)
            labels = distances.argmin(axis=1)
            updated = centers.copy()
            empty = []
            for j in range(k):
                mask = labels == j
                if mask.any():
                    updated[j] = np.average(x[mask], weights=weights[mask], axis=0)
                else:
                    empty.append(j)
            # Representante de maior erro ponderado; não reutiliza na mesma iteração.
            scores = weights*distances.min(axis=1)
            for j in empty:
                farthest = int(scores.argmax())
                updated[j] = x[farthest]
                scores[farthest] = -1
            converged = np.max(np.linalg.norm(updated-centers, axis=1)) <= tol
            centers = updated
            if converged:
                break
        loss = float((weights*((x[:, None]-centers)**2).sum(axis=2).min(axis=1)).sum())
        if loss < best_loss:
            best_centers, best_loss = centers.copy(), loss
    return best_centers, best_loss


class PyramidalTimeFrame:
    """Ordens i para as quais alpha**i divide o tick; alpha**l+1 por ordem.

    A unidade é `interval` objetos. Ordens compartilham a mesma cópia do CF.
    O snapshot vazio em t=0 é uma sentinela de início, fora da retenção.
    """
    def __init__(self, alpha: int = 2, l: int = 2, interval: int = 100):
        if alpha < 2 or l < 0 or interval < 1:
            raise ValueError("Parâmetros piramidais inválidos")
        self.alpha, self.l, self.interval = alpha, l, interval
        self.capacity = alpha**l+1
        self.levels = defaultdict(lambda: deque(maxlen=self.capacity))

    def capture(self, timestamp: int, micro_clusters: list[MicroCluster]) -> bool:
        if timestamp % self.interval:
            return False
        tick, order = timestamp//self.interval, 0
        if tick <= 0:
            return False
        snapshot = (timestamp, [mc.copy(False) for mc in micro_clusters])
        self.levels[0].append(snapshot)
        while tick % self.alpha == 0:
            tick //= self.alpha
            order += 1
            self.levels[order].append(snapshot)
        return True

    def snapshots(self):
        unique = {snapshot[0]: snapshot for level in self.levels.values() for snapshot in level}
        return sorted(unique.values(), key=lambda s: s[0])

    def get_snapshot(self, timestamp: int):
        candidates = [(0, [])] + [s for s in self.snapshots() if s[0] <= timestamp]
        t, clusters = candidates[-1]
        return t, [mc.copy(False) for mc in clusters]

    @property
    def n_snapshots(self):
        return len(self.snapshots())

    @property
    def numeric_bytes(self):
        return sum(mc.ls.nbytes+mc.ss.nbytes+24 for _, clusters in self.snapshots() for mc in clusters)


class CluStream:
    """Online em O(md), fusão O(m²d), CFs O(md), snapshots O(md log T).

    geometry='raw' preserva CFs crus e compara no sistema Welford atual.
    geometry='fixed' aceita vetores no sistema fornecido, sem reexpressão.
    Retorna None antes do primeiro macro-clustering válido.
    """
    def __init__(self, n_macro_clusters: int = 6, max_micro_clusters: int = 50,
                 radius_factor: float = 2, time_window: int = 1000,
                 macro_gap: int = 1000, snapshot_interval: int = 100,
                 alpha: int = 2, l: int = 2, seed: int = 42, geometry: str = 'fixed',
                 relevance_m: int = 50):
        if not 2 <= max_micro_clusters or not 1 <= n_macro_clusters <= max_micro_clusters:
            raise ValueError("Exige 1<=k<=m e m>=2")
        if radius_factor <= 0 or time_window <= 0 or macro_gap <= max_micro_clusters:
            raise ValueError("Raio/janela positivos e macro_gap>m necessários")
        if geometry not in {'raw', 'fixed'}:
            raise ValueError("Geometria desconhecida")
        if relevance_m < 1:
            raise ValueError("Parâmetro de recência deve ser positivo")
        self.k, self.m, self.radius_factor = n_macro_clusters, max_micro_clusters, radius_factor
        self.time_window, self.macro_gap, self.seed = time_window, macro_gap, seed
        self.geometry = geometry
        self.relevance_m = relevance_m
        self.scaler = OnlineStandardizer() if geometry == 'raw' else None
        self.micro_clusters = []
        self.pyramid = PyramidalTimeFrame(alpha, l, snapshot_interval)
        self.timestamp, self.next_id = 0, 0
        self.centers = None
        self.macro_mean, self.macro_scale = None, None
        self.counters = dict(processed=0, absorptions=0, creations=0, merges=0, removals=0)
        self.timing = dict(online=0., offline=0., snapshots=0.)

    def _uid(self):
        uid = self.next_id
        self.next_id += 1
        return uid

    def learn_one(self, x: np.ndarray, timestamp: int | None = None) -> CluStream:
        start = perf_counter()
        x = np.asarray(x, float)
        if x.ndim != 1 or not np.isfinite(x).all():
            raise ValueError("Objeto deve ser vetor finito")
        if self.micro_clusters and x.shape != self.micro_clusters[0].ls.shape:
            raise ValueError("Número de atributos mudou")
        t = self.timestamp+1 if timestamp is None else timestamp
        if int(t) != t or t <= self.timestamp:
            raise ValueError("Timestamps inteiros estritamente crescentes")
        self.timestamp = int(t)
        self.counters['processed'] += 1
        if self.scaler is not None:
            self.scaler.update(x)
        scale = self.scaler.scale if self.scaler else np.ones_like(x)
        if len(self.micro_clusters) < self.m:
            self.micro_clusters.append(MicroCluster.point(x, t, self._uid()))
            self.counters['creations'] += 1
        else:
            centers = np.array([mc.center for mc in self.micro_clusters])
            distances = np.linalg.norm((centers-x)/scale, axis=1)
            nearest = int(distances.argmin())
            mc = self.micro_clusters[nearest]
            if mc.n == 1:
                separations = np.linalg.norm((centers-centers[nearest])/scale, axis=1)
                separations[nearest] = np.inf
                radius = separations.min()
            else:
                radius = mc.radius(self.radius_factor, scale)
            if distances[nearest] <= radius:
                mc.insert(x, t)
                self.counters['absorptions'] += 1
            else:
                stamps = [mc.relevance_stamp(self.relevance_m) for mc in self.micro_clusters]
                oldest = int(np.argmin(stamps))
                if stamps[oldest] < t-self.time_window:
                    self.micro_clusters.pop(oldest)
                    self.counters['removals'] += 1
                else:
                    delta = (centers[:, None]-centers[None, :])/scale
                    pair_distances = np.einsum('ijk,ijk->ij', delta, delta)
                    pair_distances[np.tril_indices(self.m)] = np.inf
                    a, b = np.unravel_index(pair_distances.argmin(), pair_distances.shape)
                    self.micro_clusters[a] = self.micro_clusters[a].merge(self.micro_clusters[b], self._uid())
                    self.micro_clusters.pop(b)
                    self.counters['merges'] += 1
                self.micro_clusters.append(MicroCluster.point(x, t, self._uid()))
                self.counters['creations'] += 1
        self.timing['online'] += perf_counter()-start
        start = perf_counter()
        if self.pyramid.capture(self.timestamp, self.micro_clusters):
            retained_ids = {mc.uid for _, clusters in self.pyramid.snapshots() for mc in clusters}
            for mc in self.micro_clusters:
                mc.ancestors.intersection_update(retained_ids)
                mc.ancestors.add(mc.uid)
        self.timing['snapshots'] += perf_counter()-start
        if self.counters['processed'] % self.macro_gap == 0:
            self.update_macro()
        return self

    def update_macro(self):
        start = perf_counter()
        if len(self.micro_clusters) >= self.k:
            x = np.array([mc.center for mc in self.micro_clusters])
            if self.scaler:
                self.macro_mean, self.macro_scale = self.scaler.mean.copy(), self.scaler.scale.copy()
                x = (x-self.macro_mean)/self.macro_scale
            self.centers, _ = weighted_kmeans(x, np.array([mc.n for mc in self.micro_clusters]), self.k, self.seed)
        self.timing['offline'] += perf_counter()-start

    def predict_one(self, x: np.ndarray) -> int | None:
        if self.centers is None:
            return None
        x = np.asarray(x, float)
        if self.scaler:
            x = (x-self.macro_mean)/self.macro_scale
        return int(np.argmin(((self.centers-x)**2).sum(axis=1)))

    def get_snapshot(self, timestamp: int):
        return self.pyramid.get_snapshot(timestamp)

    def get_micro_clusters_for_horizon(self, horizon: int):
        """Subtrai ancestrais, nunca posições; massa removida não é recuperável."""
        if horizon <= 0:
            raise ValueError("Horizonte deve ser positivo")
        cut, historical = self.get_snapshot(max(0, self.timestamp-horizon))
        output, matched = [], set()
        for current in self.micro_clusters:
            remainder = current.copy()
            for old in historical:
                if old.uid == current.uid or old.uid in current.ancestors:
                    matched.add(old.uid)
                    remainder = remainder.subtract(old)
                    if remainder is None:
                        break
            if remainder is not None and remainder.n:
                output.append(remainder)
        # Diagnóstico: massa antiga sem descendente e número total de remoções.
        metadata = dict(requested_horizon=horizon, effective_horizon=self.timestamp-cut,
                        cut=cut, boundary_error=self.timestamp-cut-horizon,
                        unmatched_historical_mass=sum(mc.n for mc in historical if mc.uid not in matched),
                        removals_total=self.counters['removals'],
                        exact_for_retained_mass=True, exact_for_all_arrivals=self.counters['removals']==0)
        return output, metadata

    def get_macro_clusters_for_horizon(self, horizon: int):
        clusters, metadata = self.get_micro_clusters_for_horizon(horizon)
        if len(clusters) < self.k:
            return None, metadata
        x = np.array([mc.center for mc in clusters])
        if self.scaler:
            x = self.scaler.transform(x)
        centers, _ = weighted_kmeans(x, np.array([mc.n for mc in clusters]), self.k, self.seed)
        return centers, metadata

"""Deterministic offline recommendation and leave-last-two evaluation."""

import os

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
import csv, json, hashlib, re
from collections import defaultdict
from pathlib import Path
from concurrent.futures import CancelledError
import numpy as np
import torch
from torch import nn
from catalog import ITEMS, TRACKS, code

torch.set_num_threads(1)
COUNT = len(ITEMS)
METHODS = ["Popular", "Content", "Co-likes", "Neural", "Hybrid"]
WEIGHTS = np.array([0.08, 0.32, 0.30, 0.30])
CODES = {code(i): i for i in range(COUNT)}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unit(matrix):
    return matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12)


def content():
    tags = sorted(set(t for p in ITEMS for t in p.tags))
    vectors = unit(
        np.array(
            [
                [1.6 * (p.track == t) for t in TRACKS]
                + [int(t in p.tags) for t in tags]
                for p in ITEMS
            ]
        )
    )
    return np.clip(vectors @ vectors.T, 0, 1)


SIM = content()


def synthetic():
    rng = np.random.default_rng(2026)
    pop = rng.normal(0, 0.64, COUNT)
    topics = np.array([TRACKS.index(p.track) for p in ITEMS])
    groups = rng.normal(0, 0.9, (7, COUNT))
    rows = []
    for _ in range(640):
        preferences = np.zeros(len(TRACKS))
        preferences[rng.choice(len(TRACKS), 2, replace=False)] = [2.9, 1.9]
        values = (
            pop
            + preferences[topics]
            + groups[rng.integers(7)]
            + rng.normal(0, 0.33, COUNT)
        )
        weights = np.exp(values)
        picks = rng.choice(COUNT, size=13, replace=False, p=weights / weights.sum())
        rows.append([int(i) for i in rng.permutation(picks)])
    return rows


def read_csv(path):
    path = Path(path)
    check(path.stat().st_size <= 2_000_000, "CSV exceeds 2 MB.")
    sequences = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        check(
            next(reader, None) == ["profile", "step", "item"],
            "Expected header: profile,step,item",
        )
        for j, line in enumerate(reader, 2):
            check(
                len(line) == 3 and j <= 30001,
                f"Row {j}: expected three fields and at most 30,000 records.",
            )
            user, step, item = (x.strip() for x in line)
            check(
                re.fullmatch(r"[A-Za-z0-9_-]{1,32}", user)
                and re.fullmatch("[1-9][0-9]{0,7}", step)
                and item in CODES,
                f"Row {j}: check profile, positive step and catalog ID.",
            )
            group = sequences[user]
            check(
                int(step) not in group and CODES[item] not in group.values(),
                f"Row {j}: repeated step or item.",
            )
            group[int(step)] = CODES[item]
    check(10 <= len(sequences) <= 2500, "Use 10 to 2,500 pseudonymous profiles.")
    check(
        all(5 <= len(v) <= 50 for v in sequences.values()),
        "Each profile needs 5 to 50 unique choices.",
    )
    return [[v[i] for i in sorted(v)] for _, v in sorted(sequences.items())]


def split(rows):
    x = np.zeros((len(rows), COUNT), dtype=np.float32)
    for i, row in enumerate(rows):
        check(
            5 <= len(row) <= 50
            and len(row) == len(set(row))
            and all(type(j) is int and 0 <= j < COUNT for j in row),
            "Invalid sequence.",
        )
        x[i, row[:-2]] = 1
    return x, [set(r[-2:]) for r in rows]


def measure(ranks, targets):
    check(len(ranks) == len(targets) > 0, "Empty or mismatched benchmark.")
    hits = recall = mrr = 0
    catalog = set()
    for top, true in zip(ranks, targets):
        positions = [j + 1 for j, i in enumerate(top) if i in true]
        hits += bool(positions)
        recall += len(positions) / len(true)
        if positions:
            mrr += 1 / positions[0]
        catalog.update(top)
    n = len(ranks)
    return dict(
        hit=hits / n, recall=recall / n, mrr=mrr / n, coverage=len(catalog) / COUNT
    )


def rerank(scores, allowed, diversity, k):
    remain = set(allowed)
    picks = []
    penalty = np.zeros(COUNT)
    for _ in range(min(k, len(remain))):
        i = min(remain, key=lambda j: (-scores[j] + diversity * penalty[j], j))
        picks.append((i, float(scores[i]), float(diversity * penalty[i])))
        remain.remove(i)
        penalty = np.maximum(penalty, SIM[i])
    return picks


def normalize(x):
    return x / np.maximum(x.max(axis=1, keepdims=True), 1e-9)


class Model:
    def __init__(self, data, *, evaluating=False):
        check(
            data.get("source") in ("Synthetic", "Imported")
            and len(data.get("losses", [])) == 65
            and np.isfinite(data["losses"]).all(),
            "Invalid training record.",
        )
        check(
            all(
                isinstance(data.get(key), int) and data[key] > 0
                for key in ("profiles", "events", "train")
            ),
            "Invalid dataset size.",
        )
        if not evaluating:
            check(
                all(
                    0 <= data["metrics"][m][k] <= 1
                    for m in METHODS
                    for k in ("hit", "recall", "mrr", "coverage")
                ),
                "Invalid evaluation.",
            )
        self.data = data
        self.pop = np.array(data["pop"])
        self.co = np.array(data["co"])
        self.w, self.b, self.v, self.d = [np.array(x) for x in data["weights"]]
        check(
            self.co.shape == (COUNT, COUNT)
            and self.w.shape == (16, COUNT)
            and self.v.shape == (COUNT, 16)
            and self.pop.shape == (COUNT,)
            and self.b.shape == (16,)
            and self.d.shape == (COUNT,),
            "Incorrect model dimensions.",
        )
        check(
            all(
                np.isfinite(x).all()
                for x in (self.w, self.b, self.v, self.d, self.co, self.pop)
            ),
            "Invalid model values.",
        )

    def batch(self, x):
        pop = np.tile(self.pop, (len(x), 1))
        known = x * (self.pop > 0)
        neural = torch.sigmoid(
            torch.from_numpy(np.tanh(known @ self.w.T + self.b) @ self.v.T + self.d)
        ).numpy()
        content_values = normalize(x @ SIM)
        collaborative = normalize(x @ self.co)
        neural = normalize(neural)
        fallback = (known.sum(1, keepdims=True) == 0) | (self.pop[None, :] == 0)
        neural = np.where(fallback, content_values, neural)
        collaborative = np.where(fallback, content_values, collaborative)
        parts = np.stack([pop, content_values, collaborative, neural])
        parts[:, x.sum(1) == 0, :] = pop[x.sum(1) == 0]
        return np.concatenate(
            [parts, (WEIGHTS @ parts.reshape(4, -1)).reshape(1, len(x), COUNT)]
        )

    def personal(self, likes, interests, omit=None):
        x = np.zeros((1, COUNT))
        x[0, list(likes)] = 1
        parts = self.batch(x)[:4, 0, :]
        if interests:
            prior = np.array([p.track in interests for p in ITEMS], float)
            parts[1] = 0.42 * parts[1] + 0.58 * prior if likes else prior
        weights = WEIGHTS.copy()
        if omit in METHODS[:4]:
            weights[METHODS.index(omit)] = 0
            weights /= weights.sum()
        return parts, weights, weights @ parts

    def recommend(
        self, likes, interests, excluded, level="Any", diversity=0.2, k=10, omit=None
    ):
        parts, weights, scores = self.personal(likes, interests, omit)
        allowed = [
            i
            for i, p in enumerate(ITEMS)
            if i not in excluded
            and i not in likes
            and (level == "Any" or p.level == level)
        ]
        return rerank(scores, allowed, diversity, k)

    def neighbours(self, i, method):
        if method == "Content":
            a = SIM
        elif method == "Co-likes":
            a = self.co
        else:
            emb = unit(self.w.T) * (self.pop > 0)[:, None]
            a = emb @ emb.T
        return sorted(
            [(j, float(v)) for j, v in enumerate(a[i]) if j != i and v > 1e-9],
            key=lambda pair: (-pair[1], pair[0]),
        )[:8]


def fit(rows, source, stop=None, progress=None):
    def guard():
        if stop and stop.is_set():
            raise CancelledError()

    guard()
    x, targets = split(rows)
    count = x.sum(0)
    pop = count / count.max()
    norm = unit(x.T)
    co = norm @ norm.T
    np.fill_diagonal(co, 0)
    torch.manual_seed(123)
    net = nn.Sequential(nn.Linear(COUNT, 16), nn.Tanh(), nn.Linear(16, COUNT))
    optim = torch.optim.Adam(net.parameters(), lr=0.035)
    y = torch.from_numpy(x)
    losses = []
    for epoch in range(65):
        guard()
        masked = y * (torch.rand_like(y) > 0.35)
        logits = net(masked)
        loss = nn.functional.binary_cross_entropy_with_logits(
            logits, y, reduction="none"
        )
        loss = (loss * (1 - masked)).sum() / (1 - masked).sum()
        optim.zero_grad()
        loss.backward()
        optim.step()
        losses.append(float(loss.detach()))
        if progress:
            progress(epoch + 1)
    guard()
    data = dict(
        source=source,
        profiles=len(rows),
        events=sum(map(len, rows)),
        train=int(x.sum()),
        fingerprint=hashlib.sha256(x.tobytes()).hexdigest(),
        torch=str(torch.__version__),
        numpy=np.__version__,
        pop=pop.tolist(),
        co=co.tolist(),
        weights=[v.detach().tolist() for v in net.parameters()],
        losses=losses,
    )
    model = Model(data, evaluating=True)
    results = {}
    for method, preds in zip(METHODS, model.batch(x)):
        guard()
        preds[x > 0] = -np.inf
        top = np.argsort(-preds, axis=1, kind="stable")[:, :5]
        results[method] = measure(top, targets)
    data["metrics"] = results
    return Model(data)

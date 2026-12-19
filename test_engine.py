from engine import *
import pytest, threading
from storage import Store


@pytest.fixture(scope="module")
def model():
    return fit(synthetic(), "Synthetic")


@pytest.fixture
def db(tmp_path, model):
    d = Store(tmp_path / "db.db")
    d.save_model(model)
    yield d
    d.db.close()


def test_examples():
    assert len({i.title for i in ITEMS}) == 60
    assert all(i.test and i.goal for i in ITEMS)
    assert np.isfinite(unit(np.zeros((2, 3)))).all()
    assert np.allclose(SIM, SIM.T) and np.allclose(np.diag(SIM), 1)


def test_metrics():
    m = measure(
        [[0, 1, 2, 3, 4], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]], [{1, 4}, {6, 7}, {5, 7}]
    )
    assert m == dict(hit=2 / 3, recall=0.5, mrr=0.5, coverage=0.1)


def test_heldout(model):
    rows = synthetic()
    x, truth = split(rows)
    assert all(not x[i, list(t)].any() for i, t in enumerate(truth))
    for r in rows:
        r[-2:] = [k for k in range(COUNT) if k not in r][:2]
    other = fit(rows, "Synthetic")
    for key in ["weights", "co", "pop", "losses", "fingerprint"]:
        assert model.data[key] == other.data[key]
    assert other.data["metrics"] != model.data["metrics"]


def test_learning(model):
    d = model.data
    assert d["losses"][-1] < d["losses"][0]
    assert d["train"] == 7040 and d["profiles"] == 640
    assert len(d["metrics"]) == 5
    assert all(0 <= v <= 1 for m in d["metrics"].values() for v in m.values())
    x, _ = split(synthetic())
    net = nn.Sequential(nn.Linear(COUNT, 16), nn.Tanh(), nn.Linear(16, COUNT))
    with torch.no_grad():
        for param, saved in zip(net.parameters(), d["weights"]):
            param.copy_(torch.tensor(saved))
        result = normalize(net(torch.tensor(x[:10])).sigmoid().numpy())
    assert np.allclose(result, model.batch(x[:10])[3], atol=1e-6)


@pytest.mark.parametrize("method", METHODS[:4])
def test_signal(model, method):
    values, w, p = model.personal([1, 2], ["Python"], method)
    assert w[METHODS.index(method)] == 0 and w.sum() == pytest.approx(1)
    assert np.allclose(w @ values, p)


def test_cold(model):
    assert np.allclose(model.personal([], [])[2], model.pop)
    assert model.recommend([], [], set(range(COUNT))) == []
    assert all(
        ITEMS[i].level == "Starter"
        for i, *_ in model.recommend([2], ["Python"], {0, 4}, level="Starter")
    )
    assert rerank(np.zeros(COUNT), {0, 2, 4}, 0, 3) == [
        (0, 0.0, 0.0),
        (2, 0.0, 0.0),
        (4, 0.0, 0.0),
    ]


def test_sparse():
    m = fit([[0, 1, 2, 3, 4]] * 10, "Imported")
    assert m.neighbours(5, "Neural") == m.neighbours(5, "Co-likes") == []
    assert m.neighbours(5, "Content")
    parts, _, _ = m.personal([4], [])
    assert np.allclose(parts[1], parts[2]) and np.allclose(parts[1], parts[3])


def test_neighbors(model):
    for mode in ["Content", "Neural", "Co-likes"]:
        top = model.neighbours(0, mode)
        assert top and all(i != 0 and v > 0 for i, v in top)
        assert top == sorted(top, key=lambda r: (-r[1], r[0]))


def test_import(tmp_path):
    p = tmp_path / "examples.csv"
    rows = [f"a{i},{j+1},{code(j)}" for i in range(10) for j in reversed(range(5))]
    p.write_text("profile,step,item\n" + "\n".join(rows))
    assert read_csv(p) == [list(range(5))] * 10


@pytest.mark.parametrize(
    "bad",
    [
        "wrong,fields",
        "profile,step,item\na,0,N001",
        "profile,step,item\na,1,N000",
        "profile,step,item\na,1,N001\na,2,N001",
        "profile,step,item\na,1,N001\na,1,N002",
        "profile,step,item\na,1,N002",
        "x" * 2000001,
    ],
)
def test_bad(tmp_path, bad):
    p = tmp_path / "invalid.csv"
    p.write_text(bad)
    with pytest.raises(ValueError):
        read_csv(p)


def test_cancel():
    event = threading.Event()
    with pytest.raises(CancelledError):
        fit(synthetic(), "Synthetic", event, lambda epoch: event.set())


def test_isolation(db):
    before = db.feed()
    for i, f in enumerate(["liked", "hidden", "finished", "saved"]):
        db.mark(i, f)
    assert not set(range(4)) & {i for i, *_ in db.feed()}
    db.create("Study")
    assert db.feed() == before
    with pytest.raises(ValueError):
        db.create("study")
    db.prefs(["Python"], "Advanced", 60)
    db.select(1)
    for _ in range(4):
        db.undo()
    assert db.feed() == before
    db.select(2)
    assert db.state["variety"] == 60


def test_restart(db):
    db.mark(5, "liked")
    d = Store(db.path)
    assert d.feed() == db.feed()
    db.mark(8, "hidden")
    with pytest.raises(ValueError):
        d.mark(4, "saved")
    d.db.close()


def test_backup(db, tmp_path):
    p = tmp_path / "back.db"
    db.mark(9, "liked")
    before = db.feed()
    db.backup(p)
    with pytest.raises(FileExistsError):
        db.backup(p)
    db.create("Extra")
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"broken")
    with pytest.raises(Exception):
        db.restore(bad)
    assert db.name == "Extra"
    safety = db.restore(p)
    assert db.feed() == before and len(db.profiles()) == 1
    db.restore(safety)
    assert db.name == "Extra"


def test_export(db, tmp_path):
    db.mark(0, "hidden")
    out = db.export(tmp_path)
    assert (
        json.loads((out / "experiment.json").read_text())["metrics"]
        == db.model.data["metrics"]
    )
    with (out / "recommendations.csv").open() as f:
        r = list(csv.DictReader(f))
    assert len(r) == 59 and r[0]["item"] == code(db.feed()[0][0])
    assert all(row["item"] != "N001" for row in r)


def test_versions(db):
    db.save_model(fit([[0, 1, 2, 3, 4]] * 10, "Imported"))
    assert db.model.data["source"] == "Imported"
    db.activate(1)
    assert db.model.data["source"] == "Synthetic"


def test_packaged_csv():
    cohort = read_csv(Path(__file__).with_name("sample.csv"))
    assert cohort == synthetic()[:50]


def test_diversity_reranking():
    s = np.zeros(COUNT)
    s[0] = 1
    s[1] = 0.96
    s[6] = 0.93
    assert [i for i, *_ in rerank(s, [0, 1, 6], 0, 3)] == [0, 1, 6]
    assert [i for i, *_ in rerank(s, [0, 1, 6], 0.65, 3)] == [0, 6, 1]


def test_bad_model_backup(db, tmp_path):
    import sqlite3

    p = tmp_path / "badmodel.db"
    db.backup(p)
    con = sqlite3.connect(p)
    with con:
        con.execute("update models set body='{}'")
    con.close()
    before = db.feed()
    with pytest.raises(ValueError):
        db.restore(p)
    assert db.feed() == before


def test_exact_export(db, tmp_path):
    db.prefs(["Python"], "Intermediate", 60)
    db.mark(2, "liked")
    out = db.export(tmp_path)
    with (out / "recommendations.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row, (i, score, penalty) in zip(rows, db.feed(), strict=True):
        assert row["item"] == code(i) and float(row["adjusted"]) == pytest.approx(
            score - penalty
        )
    assert (
        json.loads((out / "experiment.json").read_text())["metrics"]
        == db.model.data["metrics"]
    )

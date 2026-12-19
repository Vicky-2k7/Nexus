import json, sqlite3, csv
from datetime import datetime
from contextlib import closing
from pathlib import Path
from engine import Model, check, COUNT
from catalog import ITEMS, LEVELS, TRACKS, code


def valid_name(name):
    check(
        isinstance(name, str) and 0 < len(name.strip()) <= 22 and name.isprintable(),
        "Use 1–22 visible characters.",
    )
    return name.strip()


def validate(d):
    check(
        set(d) == {"interests", "level", "variety", "items"}
        and set(d["interests"]) <= set(TRACKS)
        and d["level"] in ["Any"] + LEVELS
        and type(d["variety"]) is int
        and 0 <= d["variety"] <= 70,
        "Invalid preferences.",
    )
    for key, val in d["items"].items():
        check(
            str(int(key)) == key
            and 0 <= int(key) < COUNT
            and val in ["liked", "hidden", "finished", "saved"],
            "Invalid project state.",
        )


def initial():
    return dict(interests=[], level="Any", variety=20, items={})


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        self.db.executescript(schema)
        if not self.profiles():
            self.create("My profile")
        self.select(int(self.get("profile", "1")))
        self.model = self.get_model()

    def get(self, key, default):
        row = self.db.execute("select v from settings where k=?", (key,)).fetchone()
        return row[0] if row else default

    def put(self, key, value):
        with self.db:
            self.db.execute(
                "insert or replace into settings values(?,?)", (key, str(value))
            )

    def profiles(self):
        return self.db.execute("select id,name from profiles order by id").fetchall()

    def create(self, name):
        name = valid_name(name)
        check(
            name.casefold() not in {n.casefold() for _, n in self.profiles()},
            "Choose a different profile name.",
        )
        with self.db:
            key = self.db.execute(
                "insert into profiles(name,body) values(?,?)",
                (name, json.dumps(initial())),
            ).lastrowid
        self.select(key)

    def select(self, key):
        row = self.db.execute(
            "select name,body from profiles where id=?", (key,)
        ).fetchone()
        check(row, "Unknown profile.")
        d = json.loads(row[1])
        validate(d)
        self.profile = key
        self.name = row[0]
        self.state = d
        self.put("profile", key)

    def change(self, d, action):
        validate(d)
        if d == self.state:
            return
        with self.db:
            old = json.dumps(self.state)
            changed = self.db.execute(
                "update profiles set body=? where id=? and body=?",
                (json.dumps(d), self.profile, old),
            )
            check(changed.rowcount == 1, "Profile changed. Reopen it before editing.")
            self.db.execute(
                "insert into activity(profile,action,previous) values(?,?,?)",
                (self.profile, action, old),
            )
        self.state = d

    def history(self):
        return self.db.execute(
            "select action,created from activity where profile=? order by id desc limit 100",
            (self.profile,),
        ).fetchall()

    def undo(self):
        row = self.db.execute(
            "select id,previous from activity where profile=? order by id desc limit 1",
            (self.profile,),
        ).fetchone()
        check(row, "No changes to undo.")
        d = json.loads(row[1])
        validate(d)
        with self.db:
            check(
                self.db.execute(
                    "update profiles set body=? where id=? and body=?",
                    (row[1], self.profile, json.dumps(self.state)),
                ).rowcount
                == 1,
                "Reopen this profile first.",
            )
            self.db.execute("delete from activity where id=?", (row[0],))
        self.state = d

    def mark(self, i, flag):
        d = dict(self.state)
        items = d["items"] = dict(d["items"])
        if flag == "clear" or items.get(str(i)) == flag:
            items.pop(str(i), None)
            flag = "cleared"
        else:
            items[str(i)] = flag
        self.change(d, f"{code(i)}  {ITEMS[i].title}  ·  {flag}")

    def prefs(self, topics, level, variety):
        d = dict(
            self.state, interests=sorted(set(topics)), level=level, variety=variety
        )
        self.change(d, "Updated ranking preferences")

    def inputs(self):
        items = self.state["items"]
        likes = [int(i) for i, v in items.items() if v in ("liked", "finished")]
        return (
            likes,
            self.state["interests"],
            set(map(int, items)),
            self.state["level"],
            self.state["variety"] / 100,
        )

    def feed(self, omit=None):
        return self.model.recommend(*self.inputs(), k=COUNT, omit=omit)

    def get_model(self):
        key = self.get("model", "")
        row = self.db.execute("select body from models where id=?", (key,)).fetchone()
        return Model(json.loads(row[0])) if row else None

    def save_model(self, m):
        with self.db:
            key = self.db.execute(
                "insert into models(body) values(?)",
                (json.dumps(m.data, allow_nan=False),),
            ).lastrowid
            self.db.execute(
                "insert or replace into settings values('model',?)", (str(key),)
            )
        self.model = m

    def versions(self):
        return self.db.execute(
            "select id,created,json_extract(body,'$.source') from models order by id desc"
        ).fetchall()

    def activate(self, key):
        r = self.db.execute("select body from models where id=?", (key,)).fetchone()
        check(r, "Unknown model.")
        model = Model(json.loads(r[0]))
        self.put("model", key)
        self.model = model

    def backup(self, path):
        p = Path(path)
        check(p.suffix.lower() == ".db", "Use a new .db file.")
        p.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(p)) as target:
            self.db.backup(target)
            check(
                target.execute("pragma integrity_check").fetchone() == ("ok",),
                "Invalid copy.",
            )

    def restore(self, path):
        p = Path(path).resolve()
        check(p != self.path.resolve(), "Choose a separate trusted backup.")
        with closing(sqlite3.connect(p.as_uri() + "?mode=ro", uri=True)) as src:
            check(
                src.execute("pragma integrity_check").fetchone() == ("ok",),
                "Damaged snapshot.",
            )
            for t in ["profiles", "activity", "models", "settings"]:
                q = f"pragma table_info({t})"
                check(
                    src.execute(q).fetchall() == self.db.execute(q).fetchall(),
                    "Wrong snapshot format.",
                )
            prefs = dict(src.execute("select k,v from settings"))
            for name, body in src.execute("select name,body from profiles"):
                valid_name(name)
                validate(json.loads(body))
            for (body,) in src.execute("select previous from activity"):
                validate(json.loads(body))
            check(
                src.execute(
                    "select 1 from profiles where id=?", (prefs.get("profile"),)
                ).fetchone(),
                "Missing profile.",
            )
            for (body,) in src.execute("select body from models"):
                Model(json.loads(body))
            check(
                src.execute(
                    "select 1 from models where id=?", (prefs.get("model"),)
                ).fetchone(),
                "Missing model.",
            )
            safe = self.path.with_name(
                datetime.now().strftime("before-restore-%Y%m%d-%H%M%S-%f.db")
            )
            self.backup(safe)
            src.backup(self.db)
            self.select(int(prefs["profile"]))
            self.model = self.get_model()
            return safe

    def export(self, folder):
        out = Path(folder) / datetime.now().strftime("NEXUS-%Y%m%d-%H%M%S-%f")
        out.mkdir()
        data = self.model.data
        header = {k: v for k, v in data.items() if k not in ("pop", "co", "weights")}
        header.update(settings=self.state, model_version=self.get("model", ""), k=5)
        (out / "experiment.json").write_text(
            json.dumps(header, indent=2), encoding="utf8"
        )
        with (out / "recommendations.csv").open("w", newline="", encoding="utf8") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "cohort",
                    "rank",
                    "item",
                    "title",
                    "score",
                    "variety_penalty",
                    "adjusted",
                ]
            )
            for n, (i, score, penalty) in enumerate(self.feed(), 1):
                w.writerow(
                    [
                        data["source"],
                        n,
                        code(i),
                        ITEMS[i].title,
                        score,
                        penalty,
                        score - penalty,
                    ]
                )
        (out / "summary.md").write_text(
            "# NEXUS ranking benchmark\n\n"
            + data["source"]
            + " interactions. Top five, two withheld choices per profile.\n\n|Method|Hit rate|Recall|MRR|Coverage|\n|---|---|---|---|---|\n"
            + "".join(
                "|"
                + k
                + "|"
                + "|".join(f"{v[x]:.4f}" for x in ["hit", "recall", "mrr", "coverage"])
                + "|\n"
                for k, v in data["metrics"].items()
            )
            + "\nThe benchmark uses fixed settings, separate from your personal feed.\n",
            encoding="utf8",
        )
        return out

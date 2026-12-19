"""NEXUS local discovery studio."""

import gc, os, sys, threading, logging
from concurrent.futures import ThreadPoolExecutor, CancelledError
from pathlib import Path
from queue import SimpleQueue
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb
from catalog import ITEMS, TRACKS, LEVELS, code
from engine import SIM, METHODS, WEIGHTS, COUNT, read_csv, synthetic, fit, check
from storage import Store

FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
ROOT = Path(os.getenv("NEXUS_HOME", Path.home() / ".nexus"))
PAGES = ["For you", "Catalog", "My shelf", "Ranking lab", "Profiles", "Workspace"]


def pct(v):
    return f"{100*v:.1f}%"


class App:
    def __init__(self, root, path=ROOT / "studio.db"):
        self.root = root
        root.title("NEXUS  /  Project discovery")
        root.geometry(
            f"{min(1240,root.winfo_screenwidth()-24)}x{min(840,root.winfo_screenheight()-60)}"
        )
        root.minsize(1000, 700)
        self.store = Store(path)
        self.pool = ThreadPoolExecutor(1)
        self.stop = threading.Event()
        self.busy = False
        self.page = 0
        self.status = ""
        self.offset = 0
        self.track = "All tracks"
        self.search = ""
        self.shelf = "All"
        self.omit = "None"
        self.mode = "Content"
        self.item = 0
        self.trail = []
        self.origin = 0
        root.report_callback_exception = lambda t, e, b: self.error(e)
        root.protocol("WM_DELETE_WINDOW", self.close)
        for n in range(6):
            root.bind(f"<Alt-Key-{n+1}>", lambda e, i=n: self.go(i))
        root.bind("<Escape>", lambda e: self.back() if self.page >= 6 else None)
        self.build()
        if self.store.model is None:
            self.train()

    def close(self):
        self.stop.set()
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.store.db.close()
        self.root.destroy()

    def error(self, e):
        logging.warning("Action failed (%s)", type(e).__name__)
        mb.showerror("NEXUS", str(e)[:260], parent=self.root)

    def train(self, path=None):
        if self.busy:
            return
        self.busy = True
        self.stop.clear()
        self.progress = 0
        self.draw()
        gc.collect()
        stop = self.stop
        queue = SimpleQueue()

        def task():
            events = read_csv(path) if path else synthetic()
            return fit(events, "Imported" if path else "Synthetic", stop, queue.put)

        fut = self.pool.submit(task)

        def poll():
            while not queue.empty():
                self.progress = queue.get()
            if not fut.done():
                self.train_label.config(
                    text=f"Training on CPU   ·   Epoch {self.progress} / 65"
                )
                self.root.after(75, poll)
                return
            self.busy = False
            try:
                if self.stop.is_set():
                    raise CancelledError()
                self.store.save_model(fut.result())
                self.status = "Model saved locally."
                self.offset = 0
            except CancelledError:
                self.status = "Cancelled. No model changes."
            except Exception as e:
                self.status = "Training stopped."
                self.error(e)
            self.draw()

        self.root.after(75, poll)

    def box(self, p, side="top", fill="x", expand=False, card=False, **kw):
        a = tk.Frame(p, bg=self.card if card else p["bg"])
        a.pack(side=side, fill=fill, expand=expand, **kw)
        return a

    def label(self, p, s, size=10, color=None, bold=False, side="top", wrap=0, **kw):
        a = tk.Label(
            p,
            text=s,
            bg=p["bg"],
            fg=color or self.fg,
            anchor="w",
            justify="left",
            font=(FONT, size, "bold" if bold else "normal"),
            wraplength=wrap,
            bd=0,
        )
        a.pack(side=side, anchor="w", **kw)
        return a

    def button(self, p, s, cmd, primary=False, side="left", **kw):
        b = tk.Button(
            p,
            text=s,
            command=cmd,
            font=(FONT, 10, "bold"),
            cursor="hand2",
            relief="flat",
            padx=11,
            pady=8,
            bg=self.accent if primary else self.edge,
            fg=self.bg if primary else self.fg,
            activebackground=self.teal,
            activeforeground=self.bg,
            highlightthickness=1,
            highlightcolor=self.accent,
            highlightbackground=p["bg"],
            bd=0,
        )
        b.pack(side=side, **kw)
        return b

    def select(self, p, values, selected, callback, width=15):
        a = ttk.Combobox(p, values=values, width=width, state="readonly")
        a.set(selected)
        a.pack(side="left", padx=(0, 10))
        a.bind("<<ComboboxSelected>>", lambda e: callback(a.get()))
        return a

    def table(self, p, cols, rows, callback=None, height=4):
        box = self.box(p, fill="both", expand=True)
        t = ttk.Treeview(
            box,
            columns=list(range(len(cols))),
            show="headings",
            selectmode="browse",
            height=height,
        )
        sb = ttk.Scrollbar(box, command=t.yview)
        sb.pack(side="right", fill="y")
        t.configure(yscrollcommand=sb.set)
        t.pack(fill="both", expand=True)
        for j, (name, w) in enumerate(cols):
            t.heading(j, text=name, anchor="w")
            t.column(j, width=w, minwidth=36)
        for key, values in rows:
            t.insert("", "end", iid=str(key), values=values)
        if callback:

            def pick(e):
                if t.selection():
                    callback(t.selection()[0])

            t.bind("<Return>", pick)
            t.bind("<Double-Button-1>", pick)
        return t

    def strip(self, items):
        grid = self.box(self.body, pady=(0, 14))
        for i, (title, value, tint) in enumerate(items):
            grid.columnconfigure(i, weight=1, uniform="cards")
            f = tk.Frame(grid, bg=self.card)
            f.grid(
                row=0, column=i, sticky="nsew", padx=(0, 9 if i < len(items) - 1 else 0)
            )
            self.label(f, title, 9, self.dim, True, padx=14, pady=(11, 3))
            self.label(f, value, 19, tint, True, padx=14, pady=(0, 10))

    def build(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.light = self.store.get("theme", "dark") == "light"
        (
            self.bg,
            self.card,
            self.edge,
            self.fg,
            self.dim,
            self.accent,
            self.teal,
            self.coral,
        ) = (
            (
                "#f3f2ef",
                "#ffffff",
                "#e4e4e9",
                "#232332",
                "#5b5b69",
                "#a73423",
                "#007269",
                "#6744ad",
            )
            if self.light
            else (
                "#111119",
                "#1d1d2a",
                "#303043",
                "#faf8fc",
                "#b7b6ce",
                "#ff946c",
                "#6dddc9",
                "#bca8ff",
            )
        )
        r = self.root
        r.configure(bg=self.bg)
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(
            "Treeview",
            background=self.card,
            foreground=self.fg,
            fieldbackground=self.card,
            borderwidth=0,
            rowheight=34,
            font=(FONT, 10),
        )
        st.configure(
            "Treeview.Heading",
            background=self.edge,
            foreground=self.dim,
            font=(FONT, 9, "bold"),
            relief="flat",
            padding=7,
        )
        st.map(
            "Treeview",
            background=[("selected", self.accent)],
            foreground=[("selected", self.bg)],
        )
        st.map("Treeview.Heading", background=[("active", self.edge)])
        st.configure("TCombobox", padding=5)
        top = self.box(r, card=True)
        logo = tk.Canvas(top, width=150, height=62, highlightthickness=0, bg=self.card)
        logo.pack(side="left", padx=8)
        for x, y, c in [
            (11, 23, self.accent),
            (24, 34, self.teal),
            (37, 23, self.coral),
        ]:
            logo.create_polygon(
                x, y, x + 8, y - 5, x + 16, y + 7, x + 8, y + 12, fill=c
            )
        logo.create_text(
            61, 30, text="NEXUS", anchor="w", fill=self.fg, font=(FONT, 15, "bold")
        )
        self.nav = [
            self.button(top, name, lambda n=i: self.go(n), padx=1)
            for i, name in enumerate(PAGES)
        ]
        self.button(
            top, "Dark" if self.light else "Light", self.theme, side="right", padx=12
        )
        main = self.box(r, fill="both", expand=True, padx=23, pady=14)
        foot = self.box(main, side="bottom", pady=(10, 0))
        self.msg = self.label(foot, "", 9, self.dim, side="left")
        self.source = self.label(foot, "", 9, self.teal, True, side="right")
        self.body = self.box(main, fill="both", expand=True)
        self.draw()

    def theme(self):
        self.store.put("theme", "dark" if self.light else "light")
        self.build()

    def go(self, n):
        self.page = n
        self.status = ""
        self.trail = []
        self.draw()

    def draw(self):
        for child in self.body.winfo_children():
            child.destroy()
        for i, b in enumerate(self.nav):
            b.config(
                bg=self.edge if i == self.page else self.card,
                fg=self.accent if i == self.page else self.dim,
            )
        s = self.store
        m = s.model
        self.msg.config(
            text=self.status[:70]
            or "Alt + 1–6   ·   Switch views      /      Esc   ·   Back"
        )
        self.source.config(
            text=f"{s.name}   /   "
            + (
                m.data["source"] + " cohort   ·   v" + s.get("model", "")
                if m
                else "Offline"
            )
        )
        if self.busy:
            self.label(self.body, "Learning project patterns", 19, bold=True, pady=18)
            self.train_label = self.label(
                self.body,
                f"Training on CPU   ·   Epoch {self.progress} / 65",
                12,
                self.dim,
                pady=12,
            )
            return self.button(self.body, "Cancel training", self.stop.set, True)
        if not m:
            return self.button(self.body, "Train sample model", self.train, True)
        [
            self.feed,
            self.catalog,
            self.library,
            self.lab,
            self.profiles,
            self.workspace,
            self.detail,
            self.graph,
        ][self.page]()

    def title(self, text, sub=""):
        p = self.box(self.body, pady=(0, 12))
        left = self.box(p, "left", "both", True)
        self.label(left, text, 20, bold=True)
        if sub:
            self.label(left, sub, 10, self.dim, pady=(4, 0), wrap=680)
        return p

    def badge(self, p, i):
        c = tk.Canvas(p, width=48, height=48, bg=self.card, highlightthickness=0)
        c.pack(side="left", padx=(0, 10))
        color = [self.teal, self.accent, self.coral][i % 3]
        c.create_oval(3, 3, 45, 45, outline=color, width=2)
        c.create_text(24, 24, text=f"{i+1:02}", fill=color, font=(FONT, 11, "bold"))

    def inspect(self, i):
        if self.page < 6:
            self.origin = self.page
            self.trail = []
        elif self.item != int(i):
            self.trail.append((self.page, self.item))
        self.item = int(i)
        self.page = 6
        self.draw()

    def back(self):
        if self.trail:
            self.page, self.item = self.trail.pop()
        else:
            self.page = self.origin
        self.draw()

    def action(self, i, flag):
        self.store.mark(i, flag)
        self.status = f"{ITEMS[i].title}   ·   " + self.store.state["items"].get(
            str(i), "cleared"
        )
        self.draw()

    def undo(self):
        self.store.undo()
        self.status = "Last profile change undone."
        self.draw()

    def undo_btn(self, p):
        if self.store.history():
            self.button(p, "Undo", self.undo, side="right", padx=5)

    def feed(self):
        s = self.store
        likes, topics, excluded, level, var = s.inputs()
        picks = s.feed()
        if self.offset >= len(picks):
            self.offset = max(0, ((len(picks) - 1) // 6) * 6)
        sub = (
            "Start with popular ideas. Like one or choose topics to personalize."
            if not likes and not topics
            else f"{len(likes)} positive choices   /   {len(topics)} interests   /   {level} level   /   {var:.0%} variety"
        )
        p = self.title("What will you build?", sub)
        self.button(p, "Edit interests", lambda: self.go(4), True, side="right")
        self.undo_btn(p)
        row = self.box(self.body, pady=(0, 8))
        self.label(
            row,
            f"{len(picks)} suggestions   ·   Saved items move to My shelf",
            9,
            self.dim,
            side="left",
        )

        def move(step):
            self.offset += step
            self.draw()

        if self.offset + 6 < len(picks):
            self.button(row, "Next  →", lambda: move(6), side="right")
        if self.offset:
            self.button(row, "‹  Previous", lambda: move(-6), side="right", padx=6)
        if not picks:
            self.label(
                self.body,
                "No unseen projects at this level. Change the filter or restore an item from My shelf.",
                11,
                self.teal,
                pady=16,
            )
            return
        area = self.box(self.body, fill="both", expand=True)
        for j in range(3):
            area.rowconfigure(j, weight=1, uniform="r")
        for j in range(2):
            area.columnconfigure(j, weight=1, uniform="c")
        for j, (i, score, pen) in enumerate(picks[self.offset : self.offset + 6]):
            a = tk.Frame(area, bg=self.card)
            a.grid(
                row=j // 2,
                column=j % 2,
                sticky="nsew",
                padx=(0, 6) if j % 2 == 0 else (6, 0),
                pady=5,
            )
            q = ITEMS[i]
            top = self.box(a, padx=14, pady=(8, 1))
            self.badge(top, i)
            self.label(top, q.title, 12, bold=True, side="left")
            self.label(top, f"#{self.offset+j+1}", 10, self.dim, side="right")
            self.label(
                a,
                f"{q.track}   /   {q.level}   ·   {q.tags[0]} + {q.tags[1]}",
                9,
                self.dim,
                padx=16,
            )
            buttons = self.box(a, side="bottom", pady=9, padx=12)
            self.button(buttons, "Open", lambda i=i: self.inspect(i), True)
            for name, flag in [
                ("Like", "liked"),
                ("Save", "saved"),
                ("Hide", "hidden"),
            ]:
                self.button(
                    buttons, name, lambda i=i, f=flag: self.action(i, f), padx=2
                )
            description = self.label(
                a, q.goal, 9, self.fg, wrap=405, padx=16, pady=(6, 0)
            )

            def resize(ev, label=description):
                if ev.height < 166:
                    label.pack_forget()
                elif not label.winfo_manager():
                    label.pack(anchor="w", padx=16, pady=(6, 0))

            a.bind("<Configure>", resize)

    def listing(self, ids):
        def values(i):
            q = ITEMS[i]
            return (
                code(i),
                q.title,
                q.track,
                q.level,
                ", ".join(q.tags),
                self.store.state["items"].get(str(i), "—"),
            )

        self.table(
            self.body,
            [
                ("ID", 52),
                ("Project", 199),
                ("Track", 133),
                ("Level", 112),
                ("Tags", 156),
                ("State", 78),
            ],
            [(i, values(i)) for i in ids],
            self.inspect,
        )

    def catalog(self):
        self.title(
            "Project catalog",
            "Double-click a row or press Enter to see its brief, acceptance test and ranking explanation.",
        )
        row = self.box(self.body, pady=(0, 12))

        def change(v):
            self.track = v
            self.draw()

        self.select(row, ["All tracks"] + TRACKS, self.track, change, 19)
        f = tk.Entry(row, font=(FONT, 11), width=24)
        f.insert(0, self.search)
        f.pack(side="left", ipady=6, padx=5)

        def apply(e=None):
            self.search = f.get().strip().lower()
            self.draw()

        def reset():
            self.track = "All tracks"
            self.search = ""
            self.draw()

        self.button(row, "Search", apply, True)
        self.button(row, "Reset", reset, padx=6)
        f.bind("<Return>", apply)
        ids = [
            i
            for i, q in enumerate(ITEMS)
            if self.track in ("All tracks", q.track)
            and self.search
            in " ".join([code(i), q.title, q.track, q.level, *q.tags, q.goal]).lower()
        ]
        self.label(row, f"{len(ids)} matches", 10, self.teal, True, side="right")
        self.listing(ids)

    def library(self):
        p = self.title(
            "My shelf",
            "Like and finish personalize your feed. Save sets a project aside. Hide removes it from suggestions.",
        )
        self.undo_btn(p)
        row = self.box(self.body, pady=(0, 10))

        def change(v):
            self.shelf = v
            self.draw()

        self.select(
            row, ["All", "Saved", "Liked", "Finished", "Hidden"], self.shelf, change
        )
        self.label(
            row,
            "Open any project to change or clear its state.",
            9,
            self.dim,
            side="left",
        )
        ids = [
            int(k)
            for k, v in self.store.state["items"].items()
            if self.shelf in ("All", v.title())
        ]
        if not ids:
            self.label(
                self.body,
                "Nothing here yet. Browse the catalog to start.",
                11,
                self.teal,
                pady=10,
            )
        self.listing(ids)

    def detail(self):
        i = self.item
        q = ITEMS[i]
        s = self.store
        p = self.title(
            q.title,
            f"{code(i)}    /    {q.track}   ·   {q.level}   ·   "
            + s.state["items"].get(str(i), "unseen"),
        )
        self.button(p, "Back", self.back, side="right")
        self.button(
            p, "Similarity map", lambda: self.go_map(), True, side="right", padx=6
        )
        panel = self.box(self.body, card=True, pady=(0, 10))
        for heading, t, c in [
            ("BUILD", q.goal, self.teal),
            ("CHECK", q.test, self.accent),
        ]:
            row = self.box(panel, padx=14, pady=8)
            self.label(row, heading, 9, c, True, side="left", padx=(0, 16))
            self.label(row, t, 10, side="left", wrap=780)
        row = self.box(self.body, pady=(0, 13))
        for flag in ("liked", "saved", "finished", "hidden", "clear"):
            self.button(
                row,
                {
                    "liked": "Like",
                    "saved": "Save",
                    "finished": "Finish",
                    "hidden": "Hide",
                    "clear": "Clear state",
                }[flag],
                lambda f=flag: self.action(i, f),
                s.state["items"].get(str(i)) == flag,
                padx=(0, 5),
            )
        self.undo_btn(row)
        self.label(self.body, "Why this project?", 13, bold=True, pady=(0, 6))
        likes, topics, _, level, var = s.inputs()
        likes = [k for k in likes if k != i]
        parts, weights, base = s.model.personal(likes, topics)
        reason = []
        if str(i) in s.state["items"] or level not in ("Any", q.level):
            reason.append(
                "Outside your feed. This preview ignores feedback on this item."
            )
        if q.track in topics:
            reason.append("Matches your interest in " + q.track + ".")
        if likes:
            best = max(likes, key=lambda j: SIM[i, j])
            if SIM[i, best] > 0 and i != best:
                reason.append("Shares a track or tag with " + ITEMS[best].title + ".")
        if not likes:
            reason.append("No positive choices yet. Popularity fills missing signals.")
        if likes and (not s.model.pop[i] or not any(s.model.pop[k] for k in likes)):
            reason.append(
                "Sparse cohort history. Co-likes and neural use metadata here."
            )
        if not reason:
            reason.append("The mix uses cohort behaviour and your positive choices.")
        self.label(self.body, " ".join(reason), 10, self.dim, wrap=890, pady=(0, 8))
        for j, name in enumerate(METHODS[:4]):
            row = self.box(self.body, pady=4)
            self.label(
                row, f"{name}   ×   {weights[j]:.0%}", 10, self.fg, side="left"
            ).config(width=20)
            bar = self.box(row, side="left", expand=True, padx=8)
            bar.config(height=9, bg=self.edge)
            tk.Frame(bar, bg=[self.dim, self.accent, self.teal, self.coral][j]).place(
                relwidth=parts[j, i], relheight=1
            )
            self.label(
                row,
                f"{parts[j,i]:.3f}    →    {weights[j]*parts[j,i]:.3f}",
                9,
                self.dim,
                side="right",
            )
        row = self.box(self.body, pady=10)
        self.label(row, "Temporarily remove   ", 10, self.dim, side="left")

        def change(v):
            self.omit = v
            self.draw()

        self.select(row, ["None"] + METHODS[:4], self.omit, change)

        def pos(omit):
            for n, (k, score, penalty) in enumerate(s.feed(omit), 1):
                if i == k:
                    return f"#{n}  ({score:.3f} − {penalty:.3f})"
            return "outside feed"

        self.label(
            row,
            pos(None) + "   →   " + pos(self.omit),
            10,
            self.teal,
            True,
            side="left",
        )
        self.label(
            self.body,
            "Original signal → weighted contribution. Rank uses the sum minus a variety penalty. Scores are not probabilities.",
            9,
            self.dim,
            wrap=880,
        )

    def go_map(self):
        self.trail.append((self.page, self.item))
        self.page = 7
        self.draw()

    def graph(self):
        p = self.title(
            "Similarity map",
            ITEMS[self.item].title
            + "   ·   Select a connected ID or open a row below.",
        )
        self.button(p, "Back", self.back, side="right")

        def change(v):
            self.mode = v
            self.draw()

        self.select(p, ["Content", "Co-likes", "Neural"], self.mode, change, 11)
        neighbours = self.store.model.neighbours(self.item, self.mode)
        c = tk.Canvas(
            self.body, height=245, width=80, bg=self.card, highlightthickness=0
        )
        c.pack(fill="x")

        def plot(ev):
            c.delete("all")
            x = ev.width / 2
            for j, (i, value) in enumerate(neighbours):
                tx = ev.width * ((j % 4) + 0.5) / 4
                ty = 43 if j < 4 else 201
                c.create_line(
                    x, 122, tx, ty, fill=self.dim, width=max(1, round(value * 3))
                )
                tag = f"p{i}"
                c.create_rectangle(
                    tx - 100,
                    ty - 27,
                    tx + 100,
                    ty + 27,
                    fill=self.edge,
                    outline=self.teal,
                    tags=tag,
                )
                c.create_text(
                    tx,
                    ty - 9,
                    text=ITEMS[i].title,
                    fill=self.fg,
                    font=(FONT, 9, "bold"),
                    tags=tag,
                )
                c.create_text(
                    tx,
                    ty + 11,
                    text=f"{code(i)}   ·   {value:.3f}",
                    fill=self.teal,
                    font=(FONT, 9),
                    tags=tag,
                )
                c.tag_bind(tag, "<Button-1>", lambda e, i=i: self.inspect(i))
            c.create_rectangle(x - 118, 100, x + 118, 144, fill=self.accent, outline="")
            c.create_text(
                x,
                122,
                text=ITEMS[self.item].title,
                font=(FONT, 10, "bold"),
                fill=self.bg,
            )

        c.bind("<Configure>", plot)
        tip = {
            "Content": "Shared track and tag vectors",
            "Co-likes": "Overlapping cohort choices",
            "Neural": "Cosine of learned input embeddings",
        }[self.mode]
        self.label(
            self.body,
            (
                tip + "   ·   Up to eight positive neighbours"
                if neighbours
                else "No positive neighbours for this signal. Try Content."
            ),
            9,
            self.dim,
            pady=8,
        )
        self.table(
            self.body,
            [("ID", 60), ("Title", 200), ("Track", 145), ("Cosine", 95)],
            [
                (i, (code(i), ITEMS[i].title, ITEMS[i].track, f"{v:.4f}"))
                for i, v in neighbours
            ],
            self.inspect,
        )

    def lab(self):
        s = self.store
        d = s.model.data
        p = self.title(
            "Ranking lab",
            "Can the first five suggestions recover either of the last two choices per profile?",
        )
        self.button(p, "Train sample", self.train, side="right")

        def upload():
            path = fd.askopenfilename(filetypes=[("Interaction CSV", "*.csv")])
            if path:
                self.train(path)

        self.button(p, "Fit CSV", upload, True, side="right", padx=6)
        self.strip(
            [
                ("PROFILES", f'{d["profiles"]:,}', self.fg),
                ("TRAIN CHOICES", f'{d["train"]:,}', self.teal),
                ("HELD OUT", f'{2*d["profiles"]:,}', self.coral),
                ("BOTTLENECK", "16 units", self.accent),
            ]
        )
        p = self.box(self.body, card=True, pady=(0, 10))
        line = self.box(p, padx=14, pady=8)
        self.label(line, "Neural training loss", 11, bold=True, side="left")
        loss = d["losses"]
        self.label(
            line,
            f"{loss[0]:.4f}  →  {loss[-1]:.4f}    /    {len(loss)} epochs",
            10,
            self.teal,
            side="right",
        )
        c = tk.Canvas(p, bg=self.card, highlightthickness=0, height=93, width=60)
        c.pack(fill="x", padx=14, pady=(0, 8))

        def plot(e):
            c.delete("all")
            for h in (12, 46, 80):
                c.create_line(0, h, e.width, h, fill=self.edge)
            xy = []
            for j, v in enumerate(loss):
                xy.extend(
                    [
                        j * (e.width - 1) / (len(loss) - 1),
                        80 - 68 * (v - min(loss)) / max(1e-9, max(loss) - min(loss)),
                    ]
                )
            c.create_polygon(0, 91, *xy, e.width, 91, fill=self.edge)
            c.create_line(*xy, fill=self.teal, width=2)

        c.bind("<Configure>", plot)
        vals = d["metrics"]
        best = max(METHODS, key=lambda k: vals[k]["hit"])
        self.label(
            self.body,
            f"Best hit rate: {best}   ·   Fixed top 5 benchmark, independent of your preferences and variety setting.",
            9,
            self.dim,
            pady=(0, 6),
        )
        table = self.table(
            self.body,
            [
                ("Method", 140),
                ("Hit rate", 111),
                ("Recall", 101),
                ("MRR", 97),
                ("Coverage", 123),
            ],
            [
                (
                    k,
                    (
                        k,
                        pct(v["hit"]),
                        pct(v["recall"]),
                        f'{v["mrr"]:.3f}',
                        pct(v["coverage"]),
                    ),
                )
                for k, v in vals.items()
            ],
        )
        table.selection_set(best)
        self.label(
            self.body,
            "Hit = at least one match. Recall = share of withheld choices recovered. MRR rewards an early match. Coverage = fraction of catalog shown.",
            9,
            self.dim,
            pady=9,
            wrap=910,
        )

    def profiles(self):
        s = self.store
        p = self.title(
            "Profiles",
            "Choose a separate local history or create a new one. Preferences and feedback stay with each profile.",
        )
        self.undo_btn(p)
        row = self.box(self.body, pady=(0, 13))
        ids = {name: k for k, name in s.profiles()}

        def switch(name):
            s.select(ids[name])
            self.offset = 0
            self.omit = "None"
            self.shelf = "All"
            self.draw()

        self.select(row, list(ids), s.name, switch, 22)
        name = tk.Entry(row, width=21, font=(FONT, 10))
        name.pack(side="left", ipady=6, padx=6)

        def create():
            s.create(name.get())
            self.offset = 0
            self.omit = "None"
            self.shelf = "All"
            self.draw()

        self.button(row, "Create profile", create)
        f = self.box(self.body, card=True, pady=(0, 9))
        self.label(f, "Topics you want to explore", 11, bold=True, padx=14, pady=9)
        area = self.box(f, padx=12)
        toggles = {}
        for j, t in enumerate(TRACKS):
            v = tk.BooleanVar(value=t in s.state["interests"])
            toggles[t] = v
            area.columnconfigure(j % 5, weight=1, uniform="q")
            tk.Checkbutton(
                area,
                text=t,
                variable=v,
                fg=self.fg,
                bg=self.card,
                selectcolor=self.edge,
                activebackground=self.edge,
                activeforeground=self.fg,
                font=(FONT, 10),
                anchor="w",
            ).grid(row=j // 5, column=j % 5, sticky="ew", pady=5)
        bar = self.box(f, padx=14, pady=9)
        self.label(bar, "Level    ", 10, self.dim, side="left")
        level = self.select(bar, ["Any"] + LEVELS, s.state["level"], lambda _: None, 14)
        self.label(bar, "Variety   ", 10, self.dim, side="left")
        slider = tk.Scale(
            bar,
            from_=0,
            to=70,
            orient="horizontal",
            length=190,
            highlightthickness=0,
            bg=self.card,
            fg=self.fg,
            troughcolor=self.edge,
            activebackground=self.teal,
        )
        slider.set(s.state["variety"])
        slider.pack(side="left")

        def save():
            s.prefs(
                [t for t, v in toggles.items() if v.get()], level.get(), slider.get()
            )
            self.offset = 0
            self.go(0)

        self.button(bar, "Save & discover", save, True, side="right")
        self.label(
            f,
            "More variety pushes projects similar to earlier picks further down the feed. Save before switching views.",
            9,
            self.dim,
            padx=14,
            pady=(0, 12),
        )
        self.label(self.body, "Recent activity   /   UTC", 10, bold=True, pady=7)
        self.table(
            self.body,
            [("Profile action", 460), ("Saved at", 200)],
            list(enumerate(s.history())),
        )

    def workspace(self):
        s = self.store
        self.title(
            "Workspace",
            "Model versions are shared by all local profiles. Double-click a version to restore its rankings.",
        )

        def activate(k):
            s.activate(int(k))
            self.offset = 0
            self.status = "Active model changed."
            self.draw()

        t = self.table(
            self.body,
            [("Version", 70), ("Training source", 230), ("Created UTC", 220)],
            [(i, (f"v{i}", src, stamp)) for i, stamp, src in s.versions()],
            activate,
            height=3,
        )
        t.selection_set(s.get("model", ""))

        def backup():
            p = fd.asksaveasfilename(
                defaultextension=".db", initialfile="nexus-copy.db"
            )
            if p:
                s.backup(p)
                self.msg.config(text="Verified snapshot saved.")

        def restore():
            p = fd.askopenfilename(filetypes=[("Trusted snapshot", "*.db")])
            if p and mb.askyesno(
                "Replace workspace",
                "Replace every local profile and model from this trusted backup? A safety copy is saved first.",
            ):
                safe = s.restore(p)
                self.offset = 0
                self.status = "Safety copy: " + safe.name
                self.build()

        def export():
            folder = fd.askdirectory()
            if folder:
                self.msg.config(text="Saved " + s.export(folder).name)

        for name, text, cmd in [
            (
                "Export",
                "Save the current rankings, model benchmark and settings in a new folder.",
                export,
            ),
            (
                "Back up",
                "Create a verified copy of profiles, feedback, preferences and models.",
                backup,
            ),
            (
                "Restore",
                "Reopen a trusted local snapshot after creating an automatic safety copy.",
                restore,
            ),
        ]:
            bar = self.box(self.body, card=True, pady=(9, 0))
            self.button(bar, name, cmd, True, side="right", padx=12, pady=9)
            self.label(bar, text, 10, self.dim, side="left", wrap=660, padx=13)
        self.label(
            self.body,
            "Local database    /    " + str(s.path),
            9,
            self.dim,
            wrap=880,
            pady=(10, 0),
        )


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()

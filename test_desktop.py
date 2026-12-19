from app import *
from engine import synthetic
import time, pytest


def walk(parent):
    for w in parent.winfo_children():
        yield w
        yield from walk(w)


@pytest.mark.parametrize("size", ["1000x700", "1240x840"])
def test_journey(tmp_path, monkeypatch, size):
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("No graphical display")
    errors = []
    monkeypatch.setattr(mb, "showerror", lambda *args, **kw: errors.append(args))
    monkeypatch.setattr(mb, "askyesno", lambda *args, **kw: True)
    db = tmp_path / "n.db"
    a = App(r, db)
    r.geometry(size)
    r.update()

    def wait():
        deadline = time.time() + 45
        while a.busy and time.time() < deadline:
            r.update()
            time.sleep(0.02)
        assert not a.busy

    def click(name):
        b = next(w for w in walk(r) if isinstance(w, tk.Button) and w["text"] == name)
        assert b.winfo_ismapped(), name
        b.invoke()
        r.update()
        assert not errors, errors

    def get(cls, n=0):
        return [w for w in walk(a.body) if type(w) is cls][n]

    def choose(val, n=0):
        c = get(ttk.Combobox, n)
        c.set(val)
        c.event_generate("<<ComboboxSelected>>")
        r.update()

    def enter(key):
        t = get(ttk.Treeview)
        t.selection_set(str(key))
        t.focus_force()
        r.update()
        t.event_generate("<Return>")
        r.update()

    try:
        wait()
        assert not errors
        click("Next  →")
        click("‹  Previous")
        initial = a.store.feed()
        click("Like")
        assert initial[0][0] not in [x[0] for x in a.store.feed()]
        click("Undo")
        assert a.store.feed() == initial
        click("Save")
        click("Hide")
        click("My shelf")
        assert len(get(ttk.Treeview).get_children()) == 2
        choose("Hidden")
        enter(initial[1][0])
        click("Clear state")
        click("Back")
        click("Catalog")
        get(tk.Entry).insert(0, "zzxyz")
        click("Search")
        assert not get(ttk.Treeview).get_children()
        click("Reset")
        enter(0)
        click("Like")
        choose("Content")
        click("Similarity map")
        choose("Neural")
        t = get(ttk.Treeview)
        enter(t.get_children()[0])
        assert a.item != 0
        click("Back")
        click("Back")
        assert a.item == 0
        click("Profiles")
        get(tk.Entry).insert(0, "Work")
        click("Create profile")
        assert not a.store.state["items"]
        get(tk.Checkbutton).invoke()
        choose("Starter", 1)
        get(tk.Scale).set(45)
        click("Save & discover")
        assert (
            a.store.state["interests"] == ["Python"]
            and a.store.state["level"] == "Starter"
        )
        click("Ranking lab")
        click("Train sample")
        click("Cancel training")
        wait()
        assert len(a.store.versions()) == 1
        file = tmp_path / "demo.csv"
        monkeypatch.setattr(fd, "askopenfilename", lambda **kw: str(file))
        file.write_text("not valid")
        click("Fit CSV")
        wait()
        assert len(errors) == 1 and len(a.store.versions()) == 1
        errors.clear()
        file.write_text(
            "profile,step,item\n"
            + "\n".join(
                f"P{i},{j+1},{code(v)}"
                for i, row in enumerate(synthetic()[:25])
                for j, v in enumerate(row)
            )
        )
        click("Fit CSV")
        wait()
        assert len(a.store.versions()) == 2
        click("Workspace")
        enter(1)
        assert a.store.model.data["source"] == "Synthetic"
        monkeypatch.setattr(fd, "askdirectory", lambda: str(tmp_path))
        click("Export")
        assert list(tmp_path.glob("*/recommendations.csv"))
        snap = tmp_path / "copy.db"
        monkeypatch.setattr(fd, "asksaveasfilename", lambda **kw: str(snap))
        monkeypatch.setattr(fd, "askopenfilename", lambda **kw: str(snap))
        click("Back up")
        click("Restore")
        click("Light")
        click("Dark")
        r.focus_force()
        r.update()
        r.event_generate("<Alt-KeyPress-1>")
        r.update()
        assert a.page == 0
        for i, b in enumerate(a.nav):
            for event in ["<Enter>", "<ButtonPress-1>", "<ButtonRelease-1>"]:
                b.event_generate(event, x=12, y=10)
                r.update()
            assert a.page == i
        assert not errors
    finally:
        a.close()
    r = tk.Tk()
    a = App(r, db)
    try:
        r.update()
        assert a.store.name == "Work" and a.store.state["variety"] == 45
        click("Profiles")
        choose("My profile")
        assert a.store.state["items"]["0"] == "liked"
    finally:
        a.close()

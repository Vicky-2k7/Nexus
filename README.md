# NEXUS · Project discovery studio

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square) ![SQL](https://img.shields.io/badge/SQL-006B76?style=flat-square) ![Windows Batch](https://img.shields.io/badge/Windows%20Batch-45556B?style=flat-square) ![PyTorch](https://img.shields.io/badge/PyTorch-CB4327?style=flat-square) ![NumPy](https://img.shields.io/badge/NumPy-294776?style=flat-square) ![Tkinter](https://img.shields.io/badge/Tkinter-20634E?style=flat-square) ![SQLite](https://img.shields.io/badge/SQLite-005583?style=flat-square) ![pytest](https://img.shields.io/badge/pytest-215480?style=flat-square) ![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-244DB3?style=flat-square)

Choose your next programming project from 60 practical briefs across ten tracks. Compare what changes when the recommender uses your interests, other learners’ choices, a neural representation or a blend. Every project includes a concrete build goal and a test you can perform independently.

## Languages and technology

| Component | Technology | Role |
|---|---|---|
| Application | [Python](app.py), Tkinter and Canvas | Desktop navigation, recommendations and similarity maps |
| Ranking | [PyTorch and NumPy](engine.py) | Neural training, vector similarity, ranking and evaluation |
| Local data | [SQL](schema.sql) and [SQLite](storage.py) | Profiles, feedback history, model versions and preferences |
| Startup | [Windows Batch](Start-Windows.bat) and [Python](start.py) | Select the interpreter and prepare the isolated environment |
| Verification | [pytest](test_engine.py) and [GitHub Actions](.github/workflows/tests.yml) | Automated engine and desktop tests configured in YAML |
| Supporting formats | Markdown, CSV and JSON | Documentation, sample interactions and model snapshots |

## Start

Extract the ZIP to a writable folder. Install 64-bit Python 3.12 with Tk and pip. The first launch downloads CPU PyTorch, NumPy and their dependencies. The PyTorch download alone can be around 184 MB on Linux. No GPU, key or subscription is required. Later launches work offline.

- Windows — double-click Start-Windows.bat. Install the Python launcher and Tcl/Tk components if missing.
- Fedora — install Tk for Python 3.12 and run `python3.12 start.py`.
- Manual — in a new Python 3.12 virtual environment run `python -m pip install -r requirements.txt` then `python app.py`.

The pins target x86-64 Windows and Linux with CPU wheels. Use a window at least 1000 × 700. The first launch fits the sample model and saves it locally.

## Try this experiment

1. In **Profiles**, choose Python and Data analysis. Set the level to Starter and click **Save & discover**.
2. Like a project, then open another suggestion. Note its rank. Remove Content temporarily and check how far it moves. This preview does not change your stored profile.
3. Open **Similarity map** and compare Content, Co-likes and Neural. Select a connected project. Esc returns to the previous view.
4. Choose **Save** on an idea you want to build. In **My shelf**, open it, read the acceptance check and select Finish when you have implemented it. Use Undo for mistakes.
5. Open **Ranking lab** to compare the five approaches. Fit sample.csv to train on a smaller synthetic subset. In **Workspace**, double-click the earlier version to return to the original 640-profile benchmark.
6. Export your ranking, make a backup and restart. Alt + 1 through Alt + 6 switch views. Press Enter or double-click to open a selected row.

## Data and privacy

The built-in training history is synthetic. It demonstrates ranking mechanics and provides no evidence about real learner engagement. The catalog contains original practice briefs. No course entitlement, external content feed or hosted service is required.

Your SQLite file is stored in .nexus/studio.db under your home directory. Set NEXUS_HOME for a different workspace. Use one app instance at a time. Profiles share trained model versions, but have independent local preferences and activity. Their names are labels, not access controls. Data is unencrypted. Use only pseudonymous, authorized CSV records. Restore only trusted snapshots you created. Restore replaces all profiles after creating a safety copy.

## Read further

- [Build prompt](NEXUS-build-prompt.md)
- [Architecture](ARCHITECTURE.md)
- [Training data and import contract](DATASET.md)
- [Model card and benchmark](MODEL_CARD.md)
- [LevelUp mapping](ROADMAP_MAPPING.md)
- [Testing evidence](TESTING.md)
- [Independent practice](LEARNING_GUIDE.md)
- [Interview preparation](INTERVIEW_PREPARATION.md)

This AI-assisted project uses Python, NumPy, Tkinter, SQLite and CPU PyTorch. The roadmap map identifies what to practice before describing a skill as independently mastered.

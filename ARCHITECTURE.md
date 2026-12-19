# Architecture

```mermaid
flowchart TD
 A[Seeded cohort or validated CSV] --> B[Per-profile split]
 B --> C[Observed choices]
 B --> D[Withheld pairs]
 C --> E[Co-likes and popularity]
 C --> F[Neural training]
 G[Catalog metadata] --> H[Content similarity]
 E --> I[Five rankings]
 F --> I
 H --> I
 I --> J[Top-five evaluation]
 D --> J
 J --> K[SQLite model version]
 K --> L[Local profile scoring]
 M[Topics and feedback] --> L
 L --> N[Level filter and diversity]
 N --> O[Personal feed]
```

catalog.py defines the ID order and briefs. engine.py validates data, computes features, trains and evaluates. storage.py stores separate profiles, undo snapshots, settings and versioned model arrays as JSON in SQLite. app.py runs the Tk interface. start.py creates the local dependency environment.

Training uses one worker. A queue carries epoch numbers to the UI. Cancellation is checked between epochs and again before committing. Only the UI thread updates Tk widgets and writes SQLite. Failed imports do not alter the active model. Model selection is global to this local workspace. Personal actions immediately rescore a profile but never retrain the shared neural network.

The catalog is small enough for dense similarity matrices and a greedy diversity pass. Both scale quadratically with the number of projects. Large catalogs would require a different retrieval strategy. Profile updates compare the previous serialized state before overwriting it. Only use a single running instance. The latest 100 actions are shown per profile. Undo pops the latest remaining profile change. Older models and backups consume disk space.

The backup function uses SQLite's online copy and integrity checks. Restore validates required tables, profile records, model dimensions and selected IDs, then saves the existing database before replacement. No executable model files are loaded.

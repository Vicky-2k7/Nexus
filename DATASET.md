# Project and interaction data

The 60 original briefs in catalog.py are ordered by track and carry stable positional IDs N001–N060. Each has two tags, a track, a level, a goal and an acceptance check. Preserve their order when extending the catalog. Changing the catalog dimension requires retraining and migrating old models.

## Synthetic cohort

NumPy seed 2026 generates 640 fictional profiles with 13 unique choices each. Each profile has two favored tracks, an additional shared taste group and individual noise. Global popularity varies by item. Sampling is weighted without replacement. The sequence order is randomly shuffled for the demonstration. These are simulated choice positions, not real timestamps. sample.csv contains the first 50 profiles from this same source and is not independent validation data.

The first eleven choices per default profile form the training matrix. Positions twelve and thirteen are withheld. This gives 7,040 training interactions and 1,280 test targets. No real student behavior is bundled.

## Import

Use a UTF-8 comma-separated file with exactly this header and layout.

    profile,step,item
    demo_1,1,N001
    demo_1,2,N006

The example illustrates syntax only. Use sample.csv for a complete valid file. Profile IDs may contain 1–32 ASCII letters, digits, underscores or hyphens. Step is a positive integer with up to eight digits. Use one distinct step and one distinct item per profile entry. Input order does not matter. The last two choices by numeric step are withheld separately for each profile. Steps need not be consecutive.

Limits are 10–2,500 profiles, 5–50 unique projects per profile, 30,000 rows and 2,000,000 bytes. Duplicate steps, repeated items, unknown IDs and unrecognized columns are rejected. Do not use names, account details, grades or personal identifiers.

Only fitted values, loss history, training matrix fingerprint, sizes and aggregate metrics are retained for an imported model. The app does not save raw uploaded CSV rows. Local feedback is stored separately. The export contains your settings and item states, recommendations and benchmark summaries. Treat exports and backups as private.

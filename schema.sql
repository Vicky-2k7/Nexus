-- Local workspace. Apply on first launch and safely reopen existing workspaces.
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE COLLATE NOCASE,
    body TEXT
);

CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY,
    profile INTEGER,
    action TEXT,
    previous TEXT,
    created DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS activity_by_profile ON activity(profile, id);

CREATE TABLE IF NOT EXISTS models (
    id INTEGER PRIMARY KEY,
    body TEXT,
    created DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS settings (
    k TEXT PRIMARY KEY,
    v TEXT
);

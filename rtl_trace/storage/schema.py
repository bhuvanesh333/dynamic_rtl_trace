"""SQLite layout for derived RTL records; raw JSON stays in the nodes table.

Version 9 distinguishes RHS element/range selectors from data references.
Older semantic caches rebuild automatically; the raw nodes table is unchanged.
"""
import json

SEMANTIC_VERSION = 9


TABLE_SCHEMAS = {
    "bodies": """
        addr TEXT PRIMARY KEY,
        node INTEGER
    """,
    "instances": """
        path TEXT PRIMARY KEY,
        parent TEXT,
        module TEXT,
        node INTEGER
    """,
    "signals": """
        id INTEGER PRIMARY KEY,
        instance TEXT,
        scope TEXT,
        name TEXT,
        addr TEXT,
        type TEXT,
        direction TEXT,
        source TEXT,
        node INTEGER,
        UNIQUE(instance,scope,name)
    """,
    "aliases": """
        instance TEXT,
        addr TEXT,
        signal INTEGER,
        PRIMARY KEY(instance,addr)
    """,
    "ports": """
        instance TEXT,
        name TEXT,
        addr TEXT,
        internal TEXT,
        direction TEXT,
        node INTEGER,
        PRIMARY KEY(instance,name)
    """,
    "blocks": """
        node INTEGER,
        instance TEXT,
        kind TEXT
    """,
    "assignments": """
        id INTEGER PRIMARY KEY,
        instance TEXT,
        node INTEGER,
        kind TEXT,
        nonblocking INTEGER,
        source TEXT
    """,
    "access": """
        assignment INTEGER,
        signal INTEGER,
        role TEXT,
        PRIMARY KEY(assignment,signal,role)
    """,
    "edges": """
        source INTEGER,
        target INTEGER,
        role TEXT,
        assignment INTEGER,
        PRIMARY KEY(source,target,role,assignment)
    """,
    "issues": """
        id INTEGER PRIMARY KEY,
        instance TEXT,
        node INTEGER,
        message TEXT
    """,
    "occurrences": """
        signal INTEGER,
        node INTEGER,
        file TEXT,
        line INTEGER,
        col INTEGER,
        end_line INTEGER,
        end_col INTEGER,
        role TEXT,
        PRIMARY KEY(signal,node)
    """,
}


def create_tables(db):
    """Reset derived records inside the caller's build transaction."""
    db.execute("DELETE FROM rtl_meta")
    for name, schema in TABLE_SCHEMAS.items():
        db.execute(f"DROP TABLE IF EXISTS rtl_{name}")
        db.execute(f"CREATE TABLE rtl_{name} ({schema})")
    db.execute("CREATE INDEX rtl_parent ON rtl_instances(parent)")
    db.execute("CREATE INDEX rtl_signal_lookup ON rtl_signals(instance,name)")
    db.execute("CREATE INDEX rtl_symbol_lookup ON rtl_aliases(addr)")
    db.execute("CREATE INDEX rtl_drivers ON rtl_edges(target)")
    db.execute("CREATE INDEX rtl_loads ON rtl_edges(source)")
    db.execute("CREATE INDEX rtl_source_lines ON rtl_occurrences(line,end_line)")
    # Slang writes repeated elaborated bodies as address references. Index
    # those addresses on disk instead of copying bodies for each instance.
    for node_id, addr in db.execute(
            "SELECT k.parent,a.value FROM nodes k JOIN nodes a ON a.parent=k.parent AND a.name='addr' "
            "WHERE k.name='kind' AND k.value='\"InstanceBody\"'"):
        db.execute("INSERT OR IGNORE INTO rtl_bodies VALUES (?,?)", (str(json.loads(addr)), node_id))

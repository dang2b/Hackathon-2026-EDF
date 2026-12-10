from src.core.sqlite_state import (
    get_constraints_from_db,
    get_network_state_from_db,
    get_network_topology_from_db,
)


def test_historical_scenario_from_sqlite(demo_db):
    state = get_network_state_from_db("2025-01-09T10:00:00", demo_db)
    open_lines = {
        line["line_id"]
        for line in state["lines"]
        if line["state"] == "out_of_service"
    }
    assert open_lines == {
        "Poste16-Poste26",
        "Poste16-Poste40",
        "Poste21-Poste25_B",
    }

def test_forecast_comparison_from_sqlite(demo_db):
    before = get_network_state_from_db("2027-03-05T10:00:00", demo_db)
    after = get_network_state_from_db("2027-03-08T10:00:00", demo_db)

    before_closed = {line["line_id"] for line in before["lines"] if line["state"] == "out_of_service"}
    after_closed = {line["line_id"] for line in after["lines"] if line["state"] == "out_of_service"}

    assert before_closed - after_closed == {"Poste16-Poste25_A", "Poste27-Poste30"}
    assert after_closed - before_closed == {"Poste17-Poste20", "Poste34-Poste37"}

def test_sqlite_constraints_and_topology(demo_db):
    topology = get_network_topology_from_db(demo_db)
    constraints = get_constraints_from_db("Poste16-Poste40", demo_db)

    assert len(topology["lines"]) == 48
    assert len(constraints) == 3


def test_coverage_is_computed_once_per_import(demo_db):
    import os
    from contextlib import closing

    import src.core.sqlite_state as sqlite_state
    from src.db import connect

    class CountingConnection:
        def __init__(self, conn):
            self.conn, self.calls = conn, 0

        def execute(self, *args):
            self.calls += 1
            return self.conn.execute(*args)

    sqlite_state._coverage_cache.clear()
    with closing(connect(demo_db)) as real:
        conn = CountingConnection(real)
        first = sqlite_state.get_coverage(conn, demo_db)
        sqlite_state.get_coverage(conn, demo_db)
        assert conn.calls == 1  # second appel servi par le cache
        assert set(first) == {"histo", "prev"}

        stat = demo_db.stat()  # base réimportée : date de modification changée
        os.utime(demo_db, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
        sqlite_state.get_coverage(conn, demo_db)
        assert conn.calls == 2

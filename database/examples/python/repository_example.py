"""Dependency-injected PostgreSQL example. It does not open a real connection."""
from contextlib import contextmanager
import os

def connection_settings(env=os.environ):
    return {"host": env.get("S GAI_DB_HOST".replace(" ", ""), "NOT_DEFINED"), "port": int(env.get("SGAI_DB_PORT", "5432")), "dbname": env.get("SGAI_DB_NAME", "NOT_DEFINED"), "connect_timeout": 5}

class ExperimentRepository:
    def __init__(self, connection_factory): self._connection_factory = connection_factory
    def find_by_id(self, experiment_id):
        with self._connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, status FROM ai_experiments.experiment WHERE id = %s", (experiment_id,))
                return cur.fetchone()
    def create_audit_event(self, event_type):
        with self._connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO system_audit.event (event_type) VALUES (%s)", (event_type,))
            conn.commit()

@contextmanager
def mock_connection():
    """Test seam only; deliberately no psycopg.connect call."""
    raise RuntimeError("Connection factory must be supplied by a future approved runtime")
    yield

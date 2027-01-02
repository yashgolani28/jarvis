"""Local workflow audit metadata and user-saved templates (no tool outputs)."""
import json
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from core.workflow import validate_workflow

MAX_RUNS = 100
MAX_TEMPLATES = 50


class WorkflowStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, total INTEGER NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL,
                started REAL NOT NULL, ended REAL
            );
            CREATE TABLE IF NOT EXISTS steps (
                run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                step INTEGER NOT NULL, tool TEXT NOT NULL, state TEXT NOT NULL,
                elapsed_ms INTEGER, PRIMARY KEY(run_id,step)
            );
            CREATE TABLE IF NOT EXISTS templates (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, plan TEXT NOT NULL,
                created REAL NOT NULL
            );
            """)
            db.execute("UPDATE runs SET state='interrupted', ended=? WHERE state='running'", (time.time(),))
            db.execute("UPDATE steps SET state='interrupted' WHERE state='running'")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=3)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return closing(db)

    def record(self, event):
        kind = event["type"]
        with self.connect() as db, db:
            if kind == "workflow_started":
                db.execute("INSERT INTO runs(id,name,total,state,started) VALUES(?,?,?,'running',?)",
                           (event["run_id"],event["name"],event["total"],time.time()))
                db.execute("DELETE FROM runs WHERE id IN (SELECT id FROM runs WHERE state!='running' ORDER BY started DESC LIMIT -1 OFFSET ?)", (MAX_RUNS-1,))
            elif kind == "workflow_step":
                db.execute("BEGIN IMMEDIATE")
                run=db.execute("SELECT state,total FROM runs WHERE id=?",(event["run_id"],)).fetchone()
                if run is None or run["state"]!="running" or not 1<=event["step"]<=run["total"]:
                    return
                prior=db.execute("SELECT state FROM steps WHERE run_id=? AND step=?",(event["run_id"],event["step"])).fetchone()
                if prior is not None and prior["state"]!="running":
                    return
                db.execute("""INSERT INTO steps(run_id,step,tool,state,elapsed_ms) VALUES(?,?,?,?,?)
                    ON CONFLICT(run_id,step) DO UPDATE SET state=excluded.state,elapsed_ms=excluded.elapsed_ms""",
                    (event["run_id"], event["step"],event["tool"],event["state"],event.get("elapsed_ms")))
                if event["state"] == "completed":
                    db.execute("UPDATE runs SET completed=(SELECT count(*) FROM steps WHERE run_id=? AND state='completed') WHERE id=?", (event["run_id"],event["run_id"]))
            elif kind == "workflow_finished":
                db.execute("UPDATE runs SET state=?,completed=?,ended=? WHERE id=? AND state='running'",
                    (event["state"],event["completed"],time.time(),event["run_id"]))

    def interrupt(self, run_id, state="interrupted"):
        if state not in ("interrupted","cancelled"):
            raise ValueError("Invalid terminal state")
        with self.connect() as db, db:
            db.execute("UPDATE runs SET state=?,ended=? WHERE id=? AND state='running'",(state,time.time(),run_id))
            db.execute("UPDATE steps SET state=? WHERE run_id=? AND state='running'",(state,run_id))

    def save_template(self, plan):
        plan = validate_workflow(plan)
        template_id = str(uuid.uuid4())
        with self.connect() as db, db:
            if db.execute("SELECT count(*) FROM templates").fetchone()[0] >= MAX_TEMPLATES:
                raise ValueError("Template limit reached")
            db.execute("INSERT INTO templates VALUES(?,?,?,?)",(template_id,plan["name"],json.dumps(plan),time.time()))
        return template_id

    def delete_template(self, template_id):
        with self.connect() as db, db:
            return db.execute("DELETE FROM templates WHERE id=?",(template_id,)).rowcount == 1

    def snapshot(self):
        with self.connect() as db:
            runs = [dict(row) for row in db.execute("SELECT * FROM runs ORDER BY started DESC LIMIT ?",(MAX_RUNS,))]
            for run in runs:
                run["steps"] = [dict(row) for row in db.execute("SELECT step,tool,state,elapsed_ms FROM steps WHERE run_id=? ORDER BY step",(run["id"],))]
            templates = [{"id":row["id"], "name":row["name"],"plan":json.loads(row["plan"])}
                         for row in db.execute("SELECT * FROM templates ORDER BY created DESC")]
        return {"runs":runs,"templates":templates}

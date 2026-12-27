"""Recreate the EMPTY ndr_events table so it matches the new model."""
import shutil
from datetime import datetime

from sqlalchemy import inspect, text

from app.db import engine
from app.models.domain import NDREventModel

backup = f"rescueai.db.backup_{datetime.now():%Y%m%d_%H%M%S}"
shutil.copy2(engine.url.database, backup)
print("Database backup:", backup)

table = NDREventModel.__table__
if inspect(engine).has_table(table.name):
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT COUNT(*) FROM ndr_events")).scalar()
    if rows:
        raise SystemExit(f"STOPPED: ndr_events has {rows} rows. Nothing changed.")
    table.drop(engine)

table.create(engine)
column = {c["name"]: c["type"] for c in inspect(engine).get_columns(table.name)}
print("ndr_reason_code is now:", column["ndr_reason_code"])

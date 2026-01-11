Manual test scripts

These scripts hit real services (DB/Wekan) or run long loops.
Run them explicitly when the stack is up.

due_soon_manual.py creates a temporary card with a near deadline, waits for a sync,
checks notified_due_24h in the DB, and deletes the card and DB row.

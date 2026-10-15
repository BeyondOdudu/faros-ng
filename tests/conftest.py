import os
import tempfile

# Keep test runs out of the real audit log.
os.environ.setdefault("FAROS_AUDIT_LOG", os.path.join(tempfile.mkdtemp(prefix="faros_audit_"), "audit.jsonl"))

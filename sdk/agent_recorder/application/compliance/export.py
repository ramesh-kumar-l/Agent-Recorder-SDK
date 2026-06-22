"""ComplianceExporter: bundle traces + audit log into a portable archive (Phase 7).

Produces a single ``.zip`` containing a ``manifest.json`` (counts + provenance),
the decrypted/redacted traces as readable JSON, and the audit trail as JSONL.
Traces are read through the trace store, so encryption-at-rest is transparently
reversed for the export. See adrs/0010-data-governance.md.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from agent_recorder.ports.audit_sink import AuditSink
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.store import TraceStore
from agent_recorder.serialization.audit_codec import audit_to_dict
from agent_recorder.serialization.json_codec import trace_to_dict
from agent_recorder.serialization.timefmt import ns_to_iso

SCHEMA_VERSION = 1


class ComplianceExporter:
    """Builds a compliance export archive from traces and the audit log."""

    def __init__(
        self, *, trace_store: TraceStore, audit_sink: AuditSink, clock: Clock
    ) -> None:
        self._traces = trace_store
        self._audit = audit_sink
        self._clock = clock

    def export(self, out_path: str, *, generated_by: str = "system") -> dict[str, Any]:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        trace_ids = self._traces.list_ids()
        events = self._audit.read()
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "generated_at": ns_to_iso(self._clock.now_ns()),
            "generated_by": generated_by,
            "trace_count": len(trace_ids),
            "audit_event_count": len(events),
        }
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))
            for tid in trace_ids:
                trace = self._traces.get(tid)
                if trace is None:
                    continue
                zf.writestr(
                    f"traces/{tid}.json",
                    json.dumps(trace_to_dict(trace), indent=2, ensure_ascii=False),
                )
            audit_lines = "\n".join(
                json.dumps(audit_to_dict(e), ensure_ascii=False) for e in events
            )
            zf.writestr("audit/audit.jsonl", audit_lines + ("\n" if audit_lines else ""))
        return manifest

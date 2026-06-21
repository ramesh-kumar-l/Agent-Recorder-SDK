"""Ports: abstract interfaces the domain/application depend on.

Adapters (adapters/) implement these. Ports are ``Protocol`` classes so any
object with the right shape qualifies — third parties can supply their own
storage/export backends without inheriting our types.
See project-memory-bank/02-system-architecture.md.
"""

from agent_recorder.ports.clock import Clock
from agent_recorder.ports.exporter import Exporter
from agent_recorder.ports.id_gen import IdGen
from agent_recorder.ports.redactor import RedactionResult, Redactor
from agent_recorder.ports.scp import (
    MemoryDescriptor,
    ScpMemoryPort,
    ScpQueryPort,
    ScpTrustPort,
)
from agent_recorder.ports.serializer import Serializer
from agent_recorder.ports.store import BlobStore, TraceStore

__all__ = [
    "Clock",
    "IdGen",
    "TraceStore",
    "BlobStore",
    "Redactor",
    "RedactionResult",
    "Serializer",
    "Exporter",
    "ScpMemoryPort",
    "ScpTrustPort",
    "ScpQueryPort",
    "MemoryDescriptor",
]

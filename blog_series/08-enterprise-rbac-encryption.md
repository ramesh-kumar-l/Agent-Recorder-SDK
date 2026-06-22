---
title: "Enterprise Without Bloat"
subtitle: "RBAC, encryption-at-rest, retention and compliance — as optional, lazy-loaded extras"
tags: [security, rbac, encryption, compliance, python]
series: "Building Agent Recorder"
---

# Enterprise Without Bloat

"Enterprise features" is where clean projects go to die. RBAC, encryption,
Postgres, S3, audit logs, compliance exports — each one tends to drag in a heavy
dependency and a tangle of conditionals, until the lean core you were proud of is
buried under flags.

For [Agent Recorder](01-flagship-you-cant-debug-what-you-cant-replay.md) I had a
non-negotiable: the enterprise phase could **not** add a single required dependency
to the core, and could **not** make the simple path more complicated. This post is
how RBAC, encryption-at-rest, retention/erasure, and compliance export all landed as
**optional, lazy-loaded** capabilities that you don't pay for unless you use them.

## Principle 1: extras are opt-in and lazy

The heavy machinery — cryptography, Postgres, S3 — lives behind optional install
extras:

```toml
[project.optional-dependencies]
encryption = ["cryptography>=42.0"]
postgres   = ["psycopg>=3.1"]
s3         = ["boto3>=1.34"]
enterprise = ["cryptography>=42.0", "psycopg>=3.1", "boto3>=1.34"]
```

But declaring an extra isn't enough — if any module does `import boto3` at the top,
a plain install breaks. So every heavy adapter **imports lazily, at point of use**,
and raises a *typed* error if the extra is missing:

```python
def _client(self):
    try:
        import boto3
    except ImportError as exc:
        raise DependencyError(
            "S3 support requires the [s3] extra: pip install agent-recorder[s3]"
        ) from exc
    return boto3.client("s3")
```

A `DependencyError` (a subclass of `ConfigurationError`), not a raw `ImportError`,
with an actionable message. The core never imports any of it. You can run the entire
recording/replay/diff/RCA stack with the standard library alone; the enterprise bits
materialize only when you ask for them.

## Principle 2: compose, don't fork

The slick part is **encryption-at-rest**, and it's a lesson in choosing the right
seam. I could have added an "encrypted store" alongside the JSON store, the SQLite
store, the Postgres store… an N×2 explosion. Instead I put encryption at the
**serializer** layer, as a decorator:

```python
class EncryptingSerializer:
    def __init__(self, inner: Serializer, encryptor: Encryptor) -> None:
        self._inner = inner
        self._encryptor = encryptor

    def serialize(self, obj) -> bytes:
        return self._encryptor.encrypt(self._inner.serialize(obj))

    def deserialize(self, data: bytes):
        return self._inner.deserialize(self._encryptor.decrypt(data))
```

```mermaid
flowchart LR
    OBJ["Trace"] --> SER["JsonSerializer"]
    SER --> ENC["EncryptingSerializer<br/>(decorator)"]
    ENC --> STORE["any TraceStore<br/>(local / SQLite / Postgres / S3)"]
```

Because every store takes a `Serializer`, wrapping it in an `EncryptingSerializer`
encrypts data for **all** backends without touching any of them. The `Encryptor`
port has a `FernetEncryptor` (AES-128-CBC + HMAC, via the `[encryption]` extra) and
a `NullEncryptor` (zero-dep identity pass-through) so the default path stays
unencrypted and dependency-free. One decorator, every backend, zero store changes.
That's composition paying off.

## Principle 3: security is a port, and auth is enforced at one seam

RBAC is modeled in the domain — `Permission`, `Role`, `Principal`, with three
built-in roles (`VIEWER`, `ANALYST`, `ADMIN`) — and enforced in exactly one place:
the request dispatcher, against each route's required permission.

```python
@dataclass(frozen=True)
class Route:
    method: str
    pattern: str
    permission: Permission | None   # None = public (health, metrics)
    action: str
    handler: Handler
```

```mermaid
flowchart TD
    REQ["Request + Bearer token"] --> AUTH["AuthProvider → Principal"]
    AUTH --> CHK{"principal has<br/>route.permission?"}
    CHK -->|yes| H["handler"]
    CHK -->|no| D["403 + audit deny"]
```

A token resolves to a `Principal` via the `AuthProvider` port; the dispatcher calls
`authorizer.require(principal, route.permission)`; failures become a 403 and an audit
entry. Public routes (`/api/health`, `/metrics`) carry `permission=None` and skip the
whole dance.

And here's the backward-compatibility trick that kept the simple path simple: when
auth is **off**, the server uses an anonymous principal pre-granted the `ADMIN`
role. Every route is open, behaving exactly like the pre-enterprise server. You opt
*into* security; you're never forced to configure it just to look at a trace
locally.

## Principle 4: compliance is first-class, not an afterthought

Regulated teams need three things, and each is a small, focused component behind a
port:

- **Audit trail** — `AuditLogger` writing append-only JSONL via an `AuditSink`
  port. Every privileged action (read, erase, export) is recorded with principal,
  action, resource, and outcome. The logger *swallows sink failures* — auditing can
  never crash a request.
- **Retention & erasure** — a `RetentionService` that sweeps expired traces, plus a
  GDPR-style right-to-erasure (`agent-recorder erase <id>`, `DELETE /api/traces/{id}`).
- **Compliance export** — `ComplianceExporter` bundles traces + audit into a single
  zip for a regulator or auditor (`agent-recorder compliance-export out.zip`).

```bash
agent-recorder erase <trace_id>             # right-to-erasure
agent-recorder retention-sweep              # delete expired data
agent-recorder compliance-export out.zip    # auditable bundle
agent-recorder audit                        # who did what
```

None of this is in the hot path, and none of it is required. But when an enterprise
needs it, it's there — modeled in the domain, enforced at the edge, and tested.

## The result: 65 new tests, zero new core dependencies

The enterprise phase added RBAC, encryption, SQL and S3 stores, audit, retention,
and compliance export across 65 new tests — and the core SDK still installs with
**nothing but the standard library**. Run `pip install agent-recorder` and you get
the full recording/replay/diff/RCA experience. Run `pip install
agent-recorder[enterprise]` and the heavy machinery lights up.

## The lesson: put features at the right seam

The reason this phase didn't bloat the core comes down to two seam choices:

1. **Encryption at the serializer**, not per-store — so one decorator covers every
   backend.
2. **Auth at the dispatcher**, not per-handler — so one enforcement point covers
   every route, and "off" degrades to the original open behavior.

Find the single seam where a cross-cutting concern naturally lives, implement it
once, and let composition distribute it. The alternative — sprinkling the concern
across N implementations — is how "enterprise" becomes a synonym for "unmaintainable."

## Try it

```bash
uv pip install -e ".[encryption]"
agent-recorder keygen                  # generate a Fernet key
# set the key, record, and your traces are encrypted at rest
```

---

*Part 8 of **Building Agent Recorder**. ⭐ the repo if "enterprise without bloat"
is a hill you'd die on too. Next: [performance as a test, and OpenTelemetry export
without the OTel SDK](09-performance-and-otel.md).*

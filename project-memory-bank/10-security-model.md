# 10 — Security Model

## Principles
Security by design; trust through transparency. Traces often contain the most sensitive data in the stack (raw prompts, tool args, user inputs).

## Threats considered
- Sensitive data (PII, secrets, credentials) captured into traces.
- Trace exfiltration from storage.
- Tampering with audit trails.
- Over-collection beyond retention/compliance needs.

## Controls
### PII / secret redaction (Phase 1)
- `Redactor` port runs **before persistence**. Strategies: `drop | mask | hash | tokenize`.
- Rule sources: built-in detectors (emails, keys, tokens), field-path allow/deny lists, user callbacks.
- Every redaction is logged as a `Redaction` value object in the trace → transparent, auditable. See [[06-trace-model]].

### Encryption
- **In transit**: TLS for all remote adapters/exporters.
- **At rest**: `Encryptor` port; AES-GCM envelope encryption for remote stores; key management external (KMS). Required for non-local stores.

### Integrity / tamper-evidence
- Traces are append-only and content-addressed (`sha256`). Optional hash-chaining of spans for tamper-evident audit logs (Phase 7).

### Least collection
- Reference-not-inline default keeps raw payloads out of the trace body where possible. See [[09-storage-model]].
- Retention policies enforce deletion (Phase 7).

## Compliance posture
- Architecture targets **SOC2, GDPR, HIPAA-compatible** (not certified by code alone). See [[16-performance-targets]] for NFRs.
- GDPR: redaction + retention + right-to-erasure via trace deletion by subject id.
- Secrets never logged; the SDK fails closed (drops) on detector uncertainty for high-risk fields.

## Trust boundary note
Agent Recorder never stores SCP-owned memory/trust data — only references. See [[11-trust-boundaries]].

See also: [[12-observability-model]], [[09-storage-model]].

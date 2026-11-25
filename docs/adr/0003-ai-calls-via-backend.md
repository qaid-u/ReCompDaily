# ADR-0003: AI calls go through the backend

**Status:** Accepted (2026-11-25); provider choice remains conditional on terms and T-01 checks

## Context
The AI key must stay secret, and the cap, validation, timeout and data minimisation must be enforced.

## Decision
Only the backend calls AI, through a provider adapter. After checking the session it reserves a daily-cap slot, sends only meal text or a cleaned photo with fixed instructions, validates the output and logs usage without content. No tools and no automatic retry. The provider choice is separate and still open.

## Alternative
Call AI from the browser. Less backend code, but the key is exposed to the device and its scripts, and the cap and validation cannot be enforced reliably.

## Consequences
- Photos pass through the host's memory, so the host also processes them.
- Upload size and function duration limits apply.
- The cap limits only calls made through this app; a leaked key bypasses it, so revoke an exposed key.

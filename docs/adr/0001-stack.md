# ADR-0001: Application stack

**Status:** Accepted with checks (2026-11-25); depends on T-01 deployment and cold-start checks

## Context
Solo developer who knows React and FastAPI; phone-first PWA; ship quickly. See PRD-lite §3 and §7.

## Decision
A modular monolith in one repository, served from one origin: React, Vite, TypeScript, vite-plugin-pwa and Tailwind; FastAPI, Pydantic, SQLAlchemy 2 and Alembic.

## Alternative
Laravel for the backend. Its fit with the planned host is unverified.

## Consequences
- Pydantic checks both API input and AI output.
- Two languages to build and test.
- The service worker caches static files only.
- Main risk: cold starts or deployment limits. T-01 checks them before this is final.

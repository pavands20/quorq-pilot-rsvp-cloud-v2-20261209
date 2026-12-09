<!-- sdlc:auto:start adr -->
# ADR-0001: Use React 19 for Frontend

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Frontend technology does the project use? Decided in architecture v1.

## Considered Options

- React 19
- Vue
- Svelte

## Decision Outcome

Chosen option: React 19, because Approved stack. Built as a TypeScript SPA (Vite) whose component model adapts the public event page and RSVP form cleanly from a 360px phone to desktop, and TypeScript catches the email-format, 0-5 extras and length-limit validation before it reaches a guest.

## Consequences

A SPA needs the API base URL injected at build time via VITE_API_BASE_URL and sends a bearer token itself rather than relying on cookies, since it is served from a different origin than the API.
<!-- sdlc:auto:end adr -->
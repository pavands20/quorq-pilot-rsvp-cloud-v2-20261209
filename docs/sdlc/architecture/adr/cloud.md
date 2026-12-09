<!-- sdlc:auto:start adr -->
# ADR-0004: Use AWS for Cloud

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Cloud technology does the project use? Decided in architecture v1.

## Considered Options

- AWS
- GCP
- Azure

## Decision Outcome

Chosen option: AWS, because Approved stack. Static hosting (S3/CloudFront) for the React build, one Fargate task for FastAPI and managed RDS PostgreSQL start small for the demo and scale later without re-platforming, with automated backups protecting data from day one.

## Consequences

Two origins (CDN for the SPA, a separate host for the API) is the intended topology and drives the bearer-token session design instead of cookies.
<!-- sdlc:auto:end adr -->
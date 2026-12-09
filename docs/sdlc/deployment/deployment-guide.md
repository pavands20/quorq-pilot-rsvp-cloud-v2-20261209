# Deployment Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start how-it-deploys -->
Pushes to `main` run `.github/workflows/deploy.yml`, which builds the API image (if there is a backend) and deploys the SPA to AWS Amplify. Commits touching only `docs/sdlc/**` don't deploy. Deployments can also be started from the platform's Deployment tab.
<!-- sdlc:auto:end how-it-deploys -->

<!-- sdlc:auto:start environments -->
| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| Web SPA Hosting | React build on S3 + CloudFront | Static assets | CDN edge cache | dev |
| API Container | FastAPI on ECS Fargate (single task) | Python 3.12 + Uvicorn | Single task for demo scale; scale task count later | dev |
| Database | Amazon RDS for PostgreSQL 16 | PostgreSQL 16 | Single instance with automated backups | dev |
<!-- sdlc:auto:end environments -->

<!-- sdlc:auto:start live -->
**Frontend URL:** https://pb8a16690d07b.d3j61xaup4zgrx.amplifyapp.com

**Backend URL:** https://184-33-161-63.sslip.io/apps/b8a16690d07b/

**Database:** PostgreSQL · app

**Version:** 979bda53f89f

**Commit:** `979bda5`

**Finished:** 2026-12-09
<!-- sdlc:auto:end live -->

<!-- sdlc:auto:start topology -->
```mermaid
graph LR
  n_Web_SPA_Hosting["Web SPA Hosting<br/>React build on S3 + CloudFront"]
  n_API_Container["API Container<br/>FastAPI on ECS Fargate (single task)"]
  n_Database["Database<br/>Amazon RDS for PostgreSQL 16"]
  n_Web_SPA_Hosting -->|"HTTPS"| n_API_Container
  n_API_Container -->|"PostgreSQL/TLS"| n_Database
```
<!-- sdlc:auto:end topology -->

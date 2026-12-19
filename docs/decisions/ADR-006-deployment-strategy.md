# ADR-006 - Deployment Strategy

- Decision ID: ADR-006
- Status: Accepted as provisional direction by owner on 2026-12-19; final deployment decision deferred to Phase 7 with owner approval
- Date: 2026-12-17

## Context

Early development must remain lightweight and native. Deployment is not part of the MVP approval and must not start during Phase 0 or early phases. The owner's instructions prefer evaluating native deployment with Uvicorn, systemd, Nginx, and an Ubuntu VPS, and comparing it with Docker only when deployment is actually considered.

## Problem

How should the system eventually be deployed without letting infrastructure complexity distract from forecasting correctness and without assuming a paid service or public hosting is approved?

## Considered Alternatives

1. **Native Ubuntu VPS with Uvicorn, systemd, and Nginx reverse proxy.** Provisional preference.
2. **Docker image with a small compose setup.** Reconsider only in Phase 7 if reproducible packaging, isolation, or reproducibility benefits clearly outweigh operations overhead on the target machine.
3. **Paid managed platform or cloud ML service.** Out of scope without explicit owner approval and demonstrated need.
4. **Local-only demonstration recording instead of hosting.** Always acceptable fallback; no hosting obligation.

## Selected Option

Do not deploy during Phases 0 to 6 beyond local loopback execution. In Phase 7, record a written comparison of native Ubuntu VPS deployment against containerized deployment, covering reproducibility, setup effort, resource use, cost, security, monitoring, rollback, and dataset license constraints. Then implement only the option and scope approved by the owner. Public demo or publishing requires separate explicit authorization and license review.

## Justification

- Keeps development lightweight and consistent with the 8 GB constraint.
- Native services are easier to inspect and explain for a learner.
- Avoids adding Docker simply to satisfy a technology checklist.
- Deployment decision benefits from measured application behavior and real target requirements rather than assumptions now.

## Consequences

- README and docs will distinguish local development run instructions from future deployment runbooks.
- Any deployment must document secrets management, reverse proxy, process supervision, rollback, and monitoring.
- Model predictions can be demonstrated locally without paid infrastructure.
- No production-readiness claim is made before deployment exists and is verified.

## Limitations

- Native deployment can drift between machines unless dependencies and OS are documented.
- Containerization might later be better for portability; comparison may change the provisional preference.
- Hosting derived forecasts may still be constrained by Kaggle competition data terms; legal review is the owner's decision.

## Conditions for Revisiting

- Phase 7 begins after UI-001 is verified.
- Owner requests public demo or hosting, or chooses a different target environment.
- Dataset or license terms change.

# Legal review tracker

A register of questions for a qualified lawyer or compliance specialist, together with the evidence needed to answer them. This document is not a legal opinion, does not confirm that any requirement applies, and does not replace a specialist's decision.

The question sets below cover the EU AI Act, GDPR and ISO/IEC 42001 as review areas. This is a map of questions, not a conclusion that the project falls under these requirements.

## How to use

1. Fill in the scope: jurisdictions, product, users, affected persons, data and processing methods.
2. Separate confirmed facts, assumptions and unknowns. Do not mark the unknown as done.
3. State a testable question and the evidence needed to answer it.
4. Assign an owner and a due date; record the status and the specialist's answer with the date and the scope of application.
5. Reopen the question when the product, data, model, provider, market or requirements change.

## Current project scope

Repository observations checked on 27.12.2026, limited to the current checkout:

- the product includes documentation and a local `sdlc` CLI; the README describes release `1.3.0` and development work targeting `1.4.0`;
- the core CLI supports offline use without runtime dependencies; optional managed integrations and explicitly enabled technology-source commands can make network requests;
- bundled examples use synthetic data in some scenarios; user-created `work/` tasks may contain real data;
- the [third-party inventory](../reference/third-party.md) records material and licenses for review.

The release limitation below still refers to preview, while the README describes
an existing release. The owner and specialist must resolve this mismatch; this
observation is not approval to release or a legal conclusion.

Unknown and requiring an answer from the owner or counsel:

- jurisdictions and markets where the materials are used;
- scenarios in which a user applies the templates to real people, high-impact decisions or regulated data;
- processing of personal data in issues, CI logs and on the user's side;
- sector-specific restrictions and customer requirements (including certification).

## Register

One ID is one testable question. A status is set only after a specialist's answer or an explicit owner decision to monitor.

Statuses: `not started`, `intake`, `in review`, `answer received`, `not applicable (confirmed by counsel)`, `monitoring`.

### EU AI Act

| ID | Question | Evidence | Owner | Status | Counsel answer / date |
|---|---|---|---|---|---|
| EUA-001 | What role does the project play under the regulation — provider, deployer, importer or distributor — when publishing documentation, templates and a local CLI? Which owner actions create or change the role? | product description, README, repository composition, distribution model | owner | not started |  |
| EUA-002 | Do the examples, templates and demo scenarios fall under prohibited practices? Are restrictions needed on the examples that are published? | composition of `examples/`, templates, guide texts | owner | not started |  |
| EUA-003 | If a user applies the templates to a high-risk scenario, which obligations remain with the user and which may arise for the project? Are warnings needed in the templates? | gate templates, risk register, system card, usage documentation | owner | not started |  |
| EUA-004 | Which set of artifacts is needed for instructions for use, technical documentation, logging and human oversight, and should the project include them in the templates? | `docs/sdlc/templates/`, gates, system card, eval plan | owner | not started |  |
| EUA-005 | Which transparency obligations arise when publishing materials about the capabilities of AI systems and examples of interaction? | README and guide texts, examples | owner | not started |  |
| EUA-006 | Which application dates apply to each role, and how should changes to the regulation and official guidance be tracked? | register log, [keeping content current](../MAINTENANCE.md) | owner | not started |  |
| EUA-007 | Which disclaimer and release notes wording does not create a promise of compliance? | README, `SECURITY.md`, release checklist | owner | not started |  |

### GDPR and data protection

| ID | Question | Evidence | Owner | Status | Counsel answer / date |
|---|---|---|---|---|---|
| GDPR-001 | Does the project process personal data through issues, pull requests, CI logs and local artifacts, and who is the controller and who is the processor in these scenarios? | repository settings, workflows, `reports/`, `work/` | owner | not started |  |
| GDPR-002 | Which lawful bases, notices and minimisation are needed for a public repository and for tools that may appear later? | README, `SUPPORT.md`, `SECURITY.md`, CI processes | owner | not started |  |
| GDPR-003 | Is a data protection impact assessment (DPIA) needed, and in which scenarios of template use? Who initiates it — the project or the user? | templates, data-flow description, usage scenarios | owner | not started |  |
| GDPR-004 | Which data subject rights and response deadlines apply to the repository, and how are they separated from the user's obligations? | issue processes, contacts, `SECURITY.md` | owner | not started |  |
| GDPR-005 | Which cross-border transfer and subprocessor requirements follow from the chosen hosting and CI? | workflow configuration, repository hosting | owner | not started |  |
| GDPR-006 | How should a data deletion request be handled if the data has reached git history, forks, caches and backups? | secrets and history policy, `SECURITY.md` | owner | not started |  |
| GDPR-007 | Which retention and deletion rules are needed for `work/`, `reports/`, logs and generated files? | `.gitignore`, workflows, `docs/automation.md` | owner | not started |  |
| GDPR-008 | How should the boundary of responsibility be stated when a user applies the materials to their own data processing? | README, `SUPPORT.md`, templates | owner | not started |  |

### ISO/IEC 42001

| ID | Question | Evidence | Owner | Status | Counsel answer / date |
|---|---|---|---|---|---|
| ISO-001 | Is certification of an AI management system required for the target market and customers, or is a documented internal system sufficient? | release plans, requirements of intended users | owner | not started |  |
| ISO-002 | Which areas of the standard apply to the project: context, leadership, planning, support, operation, performance evaluation, improvement? | `GOVERNANCE.md`, `docs/QUALITY.md`, gates | owner | not started |  |
| ISO-003 | Which records and documents must exist, and how do they relate to gates, evidence and the remediation register? | `docs/sdlc/`, `docs/plans/remediation.md` | owner | not started |  |
| ISO-004 | How should the AI policy, roles and allocation of responsibility be defined for an open-source project with a single owner? | `GOVERNANCE.md`, `CONTRIBUTING.md` | owner | not started |  |
| ISO-005 | Which controls from the annex to the standard are relevant to the project, and which require data that the project does not have? | risk register, security checklist, eval plan | owner | not started |  |
| ISO-006 | How should the AI risk management and information security standards be addressed together without duplicating documents? | `docs/ai-engineering/risk-management.md`, `infosec-and-legal.md` | owner | not started |  |

### General questions

| ID | Question | Evidence | Owner | Status | Counsel answer / date |
|---|---|---|---|---|---|
| L-001 | Which sector-specific requirements (healthcare, finance, education, public sector, minors) apply to the materials and templates? | usage scenarios, roadmap | owner | not started |  |
| L-002 | Which rights to training/eval data, models, code and generated outputs must be verified, and how should provenance be documented? | [inventory of third-party materials](../reference/third-party.md) | owner | not started |  |
| L-003 | Which statements about capabilities, limitations and quality are acceptable in the README, release notes and documentation? | README, CHANGELOG, release checklist | owner | not started |  |
| L-004 | Which provider terms and contracts must be reviewed before connecting external services and models? | MCP and CI configuration, integration plans | owner | not started |  |
| L-005 | Which documents, approvals and audit trail must be kept for review and release? | gates, evidence, remediation log | owner | not started |  |

## Release limitation

While questions remain unanswered:

- the release stays in preview and makes no claims of compliance with GDPR, the EU AI Act, ISO/IEC 42001 or sector-specific requirements;
- the README, CHANGELOG and release notes do not use the wording "certified", "compliant" and their equivalents;
- the questions critical to the release (`EUA-001`, `EUA-003`, `GDPR-001`, `GDPR-008`, `L-001`, `L-003`) are not closed by an assumption or a model answer;
- the `release` gate in the task workspace is not considered closed without a specialist's answer or an explicit owner decision with residual risk.

Lifting the limitation is recorded in this document with the date, scope of application and responsible person.

## What to record in a counsel answer

- the jurisdiction and the revision of the legal provision or standard;
- the date of the answer and the date of the next review;
- applicability to a specific product, role and scenario;
- the assumptions and the data that were missing;
- the required changes to the product or documents;
- the residual risk and who accepts it.

## Boundaries

- Do not derive an obligation or an exemption from a general benchmark, provider setting or public page.
- Do not replace a specialist's answer with a template, a checklist or a model answer.
- Do not send confidential data or contracts to an external service without permission.
- Do not transfer an answer to another product, market or scenario without re-checking it.

Related materials: [InfoSec and legal readiness](infosec-and-legal.md), [AI risk management](risk-management.md), [privacy and incidents](privacy-and-incidents.md), [inventory of third-party materials](../reference/third-party.md).

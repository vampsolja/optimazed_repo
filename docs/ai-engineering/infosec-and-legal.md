# InfoSec and legal readiness for AI systems

An AI system is more than a model: the security/legal scope includes data, prompts, retrieval, tools, CI/CD, providers, serving, logs, outputs, and the people making decisions. This checklist helps to collect questions and evidence; it does not replace legal advice, a sector audit, or a security assessment.

## 1. Establish the system boundaries

Build an inventory:

- models, versions, artifacts, licenses, and provenance;
- training/eval/production data, indexes, embeddings, caches, backups, and logs;
- prompts, system instructions, tools, permissions, APIs, and agent workflows;
- providers, subprocessors, MCP/CLI/integrations, repositories, build runners, and deployment targets;
- secrets, keys, service identities, and personal/confidential data;
- owners, users, affected persons, and processing regions.

Draw the trust boundaries and data flows: where each input comes from, who can read it, what is sent outside, and where derived copies remain.

## 2. Baseline InfoSec controls

- **Identity and access:** least privilege for agents, runtime, CI, and operators; separate identities and scopes; credential revocation; regular access review.
- **Secrets:** a secret manager instead of prompt/env dumps; minimal scope/lifetime, rotation, log redaction; never put keys in fixtures, generated docs, or model context.
- **Supply chain:** verify the publisher and the source of model weights, packages, tools, and actions; pin versions/hashes; assess licenses, vulnerability disclosures, and updates.
- **Network and runtime:** close unnecessary egress and public endpoints; authn/authz, quotas, and rate limits; isolate untrusted files/code; limit CPU/GPU, memory, time, and cost.
- **Data protection:** encryption in transit/at rest according to the architecture; tenant isolation; retention/deletion, backup, and access to logs; do not send sensitive data to a provider without an approved policy.
- **Application security:** schema validation, safe output handling, protection against injection and authorization bypass; tool permissions are checked on the server rather than trusted to the model.
- **Resilience:** dependency/update process, patching, rollback, backup restore test, incident escalation, kill switch, and fallback.
- **Verification:** threat model, abuse cases, security tests, review of complex boundaries, and fixing findings before rollout.

Security is not proven by a single prompt, filter, model card, provider certificate, or a passing test suite. A control must be tied to a threat and verified in the target environment.

## 3. Contract and provider questions

Before transferring data or making a purchase, record the answers from the provider and the internal owner:

- Which data are accepted, retained, logged, or used for training/improvement?
- Which retention/deletion periods, regions, subprocessors, and transfer mechanisms apply?
- Who can view data, outputs, traces, and abuse reports?
- How are incidents, model changes, service termination, and account deletion notified?
- What are the rights and restrictions on model weights, datasets, generated outputs, and commercial use?
- What happens on refusal, contract termination, region change, or migration to another provider?
- Are the chosen use cases, automation, load, and data types permitted under the current terms?

Keep the date, the version of the terms, the contract/responsible person, and the accepted exceptions. A marketing description of a service does not replace a contract and technical verification.

## 4. Legal review matrix

A lawyer or a dedicated compliance specialist must determine applicability for the specific product, subjects, data, sector, and jurisdictions. At a minimum, collect these questions:

| Area | What to check with the responsible specialist |
|---|---|
| Privacy/data protection | Party roles, purpose and legal basis for processing, notices/consent where applicable, data subject rights, DPIA/impact assessment, retention, transfers, and deletion |
| Intellectual property | Rights to training/eval corpora, third-party code/models, license obligations, provenance, and a plan for responding to claims |
| Consumer/product | Accuracy of statements about capabilities, disclosure of AI interaction, liability, accessibility, and a redress channel |
| High-impact use | Permissibility of automated decision-making, human oversight, explainability, appeal, and restrictions on use |
| Records/governance | Which documents, approvals, audit trail, risk assessments, and evidence must be retained |
| Sector/jurisdiction | Special requirements of healthcare, finance, education, the public sector, minors, and cross-border operation |

Do not derive an obligation or an exemption from it from a general benchmark, a provider setting, or a public page without an applicability analysis. Requirements and deadlines change; record the jurisdiction, the version of the provision, and the verification date.

## 5. Release gate and evidence

Before launch, assign an owner for each open item and retain:

- architecture/data-flow and threat model;
- [system card](system-card-template.md) of the target version with limitations and human oversight;
- data/model/software provenance and verified licenses/contracts;
- security/privacy tests, results, exceptions, and residual risk;
- the list of providers/subprocessors, scopes, retention, egress, and logging controls;
- incident contacts, kill switch, rollback, and the mechanism for fulfilling deletion rights;
- the legal/compliance decision with scope, date, and responsible specialist.

The gate cannot be closed while a critical risk is open or not formally accepted by a responsible person and there is no working way to stop the system. Changes to the purpose, data, model, provider, or autonomy level require reassessment.

To track questions, evidence, and specialist answers, use the [legal review tracker](legal-review-tracker.md). It does not replace an opinion and does not confirm that requirements apply.

Related procedures: [AI risk management](risk-management.md), [privacy and incidents](privacy-and-incidents.md), [serving and operations](serving-and-operations.md), [data governance](data-governance.md).

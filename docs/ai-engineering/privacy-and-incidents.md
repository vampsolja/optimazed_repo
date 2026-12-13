# Privacy and incidents in AI systems

AI systems can transmit, log, index, and reuse user data through the model, tools, and infrastructure. Privacy must be verified across the entire data flow, not just across the prompt text. This memo does not replace a legal assessment of the requirements of a specific jurisdiction.

## Privacy before launch

### Data map

For each scenario, note:

- categories of inputs/outputs, the owner, the purpose, and the expected volume;
- personal, sensitive, children's, medical, financial, and confidential data;
- processing locations: client, backend, provider/API, retrieval, logs, traces, cache, backup, and third-party tools;
- users and employees with access, region/transfer, and retention periods;
- the purpose of reuse, training, analytics, and human review;
- the method for correction, export, and verifiable deletion of data and derived artifacts.

Request and transmit only the necessary fields. If a function works without an identifier, do not send the identifier. Do not rely on removing a name as a guarantee of anonymity if the context allows re-identification.

### Providers and logs

- Review the applicable contracts, retention, the provider's use of data, processing location, subprocessors, and the terms of use of outputs.
- Configure redaction and minimal fields before logging; hiding in the UI does not delete data from the source store.
- Do not store full prompts, responses, retrieval documents, and tool arguments by default.
- If sampling is needed for quality/debugging, define the permitted purpose, minimal volume, duration, access audit, and deletion.
- Separate production data from eval/training sets; move data between them only with permission and quality control.
- Do not store secrets in the repository, examples, telemetry, trace labels, and URLs.

### Pre-release verification

Verify that there are no leaks between users/tenants, that log redaction works, that employee access is controlled, that retention/deletion is in place, and how backups behave and how a provider failure is handled. Test deletion on all derived copies: index, cache, analytics, and backups. Record the owner, deadline, and evidence of the check.

## AI incidents

Examples of events for planning incident response:

- disclosure of personal/secret data or a cross-user leak;
- prompt injection, access bypass, or an unexpected tool call with consequences;
- persistently harmful/incorrect responses or degradation of a critical group;
- data/index poisoning, a wrong model version, or a broken supply chain;
- runaway cost, DoS, compromised credentials, provider/serving failure;
- violation of the stated purpose or unexpected actions of the system.

## Runbook

### Preparation

- Appoint an incident commander and technical, privacy/security, and product contacts.
- Define severity levels, communication channels, external escalation requirements, and who may stop the system.
- Keep a verified kill switch for the model, tool, retrieval source, or integration; test it regularly.
- Prepare a safe fallback or manual process and a rollback procedure.

### Response

1. **Classify:** what happened, when it started, which versions/users/data are affected, and whether the event is ongoing.
2. **Contain:** stop or narrow the risky path, disable the tool/source, close access, or switch to the fallback. Do not wait for a full root cause if harm continues.
3. **Preserve minimal evidence:** timestamps, versions, request IDs, configuration, and sanitized traces; do not replicate sensitive payloads.
4. **Assess the impact:** scale, repeatability, data integrity and confidentiality, consequences for people, external systems, and finances.
5. **Escalate:** notify the designated security/privacy/product owners; carry out external notifications according to approved requirements and with a responsible specialist.
6. **Remediate and verify:** fix the cause, add regression tests, and repeat security/evaluation in a safe environment.
7. **Resume in a controlled way:** only after the owner's approval and an observed limited rollout.

### After the incident

Record the timeline, impact, root cause, detection, containment measures, failed controls, and open risks. Assign owners and deadlines for fixes. Do not return sensitive data to test examples, postmortems, or prompt logs.

## Readiness checklist

- [ ] Data flows and owners are documented.
- [ ] The processing purpose, access, and retention are defined and verified by a responsible specialist.
- [ ] Provider/tool terms and processing regions are clear.
- [ ] Log redaction and minimization have been tested on real formats.
- [ ] Deletion covers indexes, caches, backups, and derived data.
- [ ] There is a kill switch, a fallback, and a designated incident owner.
- [ ] The team has rehearsed detection, containment, escalation, and safe resumption.
- [ ] Changes in the data flow, provider, and purpose require a repeated privacy/security assessment.

Related procedures: [data governance](data-governance.md), [AI risk management](risk-management.md), [serving and operations](serving-and-operations.md).

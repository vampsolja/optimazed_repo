# Data for AI systems: preparation and governance

Data affects the system's capabilities and limitations at every stage: training, retrieval, eval, and production inference. This guide defines a process but does not replace checking legislation, contracts, and industry-specific requirements.

## 1. Before collection and import

Record for each dataset:

- purpose and use cases;
- source, owner, date obtained, and collection method;
- license, contractual restrictions, and permitted types of processing;
- presence of personal, sensitive, confidential, or regulated data;
- storage/processing geography, access scope, retention period, and deletion method;
- restrictions on transfer to providers, training, logging, and reuse.

If provenance, rights, or purpose are unclear, do not include the data in training, eval, prompt context, or the index until clarified. Public availability alone does not confirm permission for any reuse.

## 2. Minimization and security

- Collect only the fields needed for a defined use case; exclude secrets and unnecessary identifiers.
- Separate data by sensitivity level and grant access on the least privilege principle.
- Define a safe path for viewing, export, backup, and deletion.
- Do not treat masking or pseudonymization as a guarantee of anonymity: assess the re-identification risk in the context of available data.
- Restrict transfer to providers and external tools by policy, contract, and technical settings; do not put sensitive data in demos and test fixtures.
- Protect ingestion from malicious files and instructions inside content. Data from external sources is untrusted input.

For each use case, specify the decision owner and the procedure for handling a correction or deletion request, if applicable.

## 3. Quality and representativeness

Before use, check:

- schema, types, required fields, missing values, and unexpected values;
- duplicates, corrupted records, and transformation errors;
- label quality and consistency, including disputed examples;
- coverage of target use cases and important user groups;
- temporal relevance and shifts between the source and the target environment;
- the source of each record and the chain of transformations.

Define criteria for excluding and correcting records. Do not delete inconvenient examples just because they worsen a metric. If data is insufficient for a reliable conclusion on a segment, mark the uncertainty instead of generalizing.

## 4. Data splits and leaks

Split train, validation, and test before transformations that can transfer information between examples. For related records, group by entity or source; for temporal tasks, use time order. Do not let the same record, a near-duplicate, or a derived copy end up in both the train and held-out sets.

Keep the final test set separate from the parameter-tuning process. If test results influenced a decision or a setting, the set is no longer an independent final check: record this and prepare a new holdout for the next cycle.

For RAG and retrieval, separately verify that answers and citations in the eval are based on the corpus version allowed for that test, and were not accidentally peeked from reference answers.

## 5. Reproducibility and changes

Store metadata and pipeline code, not copies of closed data in Git:

- the dataset ID/version, source, and snapshot date;
- the schema and transformation version;
- sampling and split parameters, and the seed where applicable;
- the labeling version and known limitations;
- a checksum or another artifact identifier without disclosing content;
- quality check metrics and the responsible owner.

Version data changes separately from model and code changes so you can establish what exactly affected the result. After updating a dataset, rerun quality, leak, and eval checks; do not automatically reuse previous conclusions.

## 6. Operations

For input data and connected corpora, define expected ranges and schema checks. Monitor missing values, ingestion errors, distribution changes, source freshness, processing cost, and quality signals. The threshold, incident owner, and response must be defined in advance; automatic data updates do not mean automatic retraining or model publication.

## Readiness criteria

| Check | Condition to proceed |
|---|---|
| Provenance and purpose | The owner, source, and use case are clear |
| Rights and restrictions | Applicable licenses, contracts, and internal policies are verified |
| Privacy and security | Sensitivity, access, transfer, storage, and deletion are defined |
| Quality | Schema/data checks passed; limitations and questionable labels are noted |
| Splits | No known leak between train, validation, and test |
| Reproducibility | The data version and pipeline parameters are recorded |
| Operations | Monitoring, owner, and actions on deviations are assigned |

If the criteria are not met, limit use, gather the missing information, or stop using the dataset.

## Materials to verify

- Verify the content, versions, and status of the relevant primary sources directly with the vendors; open the primary sources and verify the rights for each dataset separately.

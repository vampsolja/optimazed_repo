# Predictive and classical ML

Not every AI task requires a generative model. For tabular classification, regression, ranking, forecasting, recommendations, and anomaly detection, compare a clear baseline with models that match the data and the cost of errors.

## 1. Task and target

Describe which decision uses the prediction, when it is available, and what the cost of each type of error is. Check:

- whether the target is defined unambiguously and is available at inference time;
- whether the target is a consequence of a future event or user action;
- what forecast horizon and update frequency are needed;
- how the system behaves under uncertainty, missing inputs, and new objects;
- whether a score/ranking, class, number, interval, or recommendation is required.

Compare with a simple baseline: frequency/mean, the current process, rule-based logic, or a simple model family. A more complex model must justify the cost of maintenance and errors.

## 2. Split and feature pipeline

- First define the event time, the feature availability time, the user/object, and the source.
- Split by the real usage scenario: chronologically for a future forecast, by groups for related objects/users, otherwise by an independent unit.
- Remove leakage: features that do not yet exist at decision time, derived copies of the target, and duplicates or related records across splits.
- Train all fit transformations (scaler, imputer, encoder, feature selection) only on train; apply the same pipeline to validation/test/production.
- Record the versions of the schema, features, sources, preprocessing, and split.

A temporal or group split may be more important than a random split; choose it by deployment scenario, not by habit.

## 3. Metrics by task

| Task | Possible metrics and checks |
|---|---|
| Classification | Confusion matrix, precision/recall, calibration, and a threshold matched to the cost of errors |
| Regression | MAE/RMSE or a domain metric, errors by range, and residuals |
| Ranking/search | NDCG/MAP/Recall@k, relevance, and results for important queries/segments |
| Forecasting | Error by horizon/season, comparison with a naive forecast, and a test on temporal shifts |
| Recommendation | Coverage, ranking/engagement with guardrails on diversity, safety, and unwanted feedback loops |
| Anomaly detection | Recall within an acceptable false-positive budget, detection speed, and reviewer load |

Do not choose a metric just because it is easy to maximize. The threshold, calibration, class imbalance, and the cost of false positives/negatives must match the product decision. For an automated action, define an abstention/human review path when confidence is insufficient.

## 4. Training and the rollout decision

Compare models against an unchanged baseline and an independent holdout. Analyze errors by time, important cohorts, sources, and range boundaries; the overall score may hide a systematic failure.

Record the training dataset/version, feature pipeline, code/environment, parameters, model artifact, selection criteria, and result. Change one factor at a time; account for variance and human review. Details of dataset management and training are described in [data governance](data-governance.md) and [training/adaptation](training-and-adaptation.md).

Before launch, confirm:

- input features are available and consistent across batch and online paths;
- serving latency/throughput and cost fit the budget;
- there is a fallback to the baseline or a manual process;
- thresholds and actions have passed risk review;
- rollout, rollback, an owner, and a review date are in place.

## 5. Monitoring and retraining

Monitor schema/missing values, pipeline latency and errors, changes in feature/score distributions, quality once ground truth appears, calibration, and the impact on the final outcome. A drift signal alone does not prove degradation and must not trigger retraining without verification.

Define clear triggers for investigation and retraining. Before a new release, repeat the metrics, safety/business constraints, segment analysis, and rollback test. Keep the link between the model version, data, feature pipeline, and deployment.

## Related materials

- [Problem framing and model choice](problem-framing-and-model-choice.md)
- [AI system evaluation](evaluation.md)
- [Training and adaptation](training-and-adaptation.md)
- [Serving and operations](serving-and-operations.md)

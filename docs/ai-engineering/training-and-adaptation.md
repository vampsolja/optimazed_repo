# Training and adapting models

Do not start with fine-tuning just because it is available. First determine what exactly the existing system lacks, then choose the least expensive way to close that gap.

## Choosing an approach

| Approach | Suits when | Main limitations |
|---|---|---|
| Prompting / in-context examples | Instructions, format, or behavior must change quickly without changing weights | Context is limited; the result is sensitive to wording and examples |
| Retrieval / RAG | The answer depends on changing, private, or citable knowledge | Requires maintaining the corpus, retrieval, and a separate evaluation of retrieval and generation |
| Fine-tuning | A repeated behavior pattern or task is poorly achieved by prompting, and high-quality representative examples exist | Requires rights to the data and the base model, training resources, eval, and version maintenance; updating facts does not automatically become reliable |
| Distillation | Verified behavior must be transferred into a smaller or cheaper model | Teacher errors may become entrenched; rights, coverage, and quality regression must be checked |
| Training from scratch | A special requirement cannot reasonably be met by adapting an existing model, and data, infrastructure, and team are available | The highest cost, duration, and expertise requirements; requires a separate model risk management plan |

Try prompting and retrieval first if the problem can be solved with instructions or current sources. Consider training weights when a measured baseline shows a persistent gap and a comparison confirms the expected benefit after accounting for data preparation, compute, eval, and operations.

## Adaptation levels

| Level | What changes | When justified | What to check |
|---|---|---|---|
| Prompt / in-context | Nothing in the weights | A format, tone, or set of rules is needed | Stability under paraphrasing, context length |
| RAG | An external corpus | Knowledge changes or requires citations | Retrieval eval separate from generation |
| PEFT (LoRA and other adapters) | A small set of additional parameters | Style, format, or domain behavior is needed under limited compute | Rank, target modules, impact on the base model, storage and versioning of adapters |
| Full fine-tuning | All weights | PEFT does not reach the goal in a measured comparison | Risk of forgetting, cost, reproducibility, rollback |
| Preference optimization | Answer policy based on pairwise preferences | Labeled better/worse pairs exist and behavior calibration is needed | Label quality, reward hacking, safety regression |
| Distillation | Behavior is transferred into a smaller model | A verified teacher exists and lower latency or inference cost is needed | Rights to the teacher's outputs, coverage, degradation at the edges |
| Training from scratch | Architecture and weights from scratch | The requirement cannot be met by adaptation | Data, infrastructure, team, the full risk lifecycle |

The levels do not form a mandatory ladder: PEFT is unnecessary if retrieval is enough, and preference optimization is meaningless without a clean SFT baseline.

## PEFT and LoRA

Parameter-Efficient Fine-Tuning changes a small subset of parameters instead of all weights. This lowers memory requirements and simplifies storage: one base checkpoint and several small adapters.

- **LoRA.** Low-rank matrices are added to the weights; rank, alpha, and the list of target modules are the main parameters that affect capacity and quality.
- **QLoRA and quantized bases.** The base model is stored at reduced precision, and adapters are trained on top. Verify that quantization has not degraded the target metrics or changed the answer format.
- **Adapters as artifacts.** An adapter is versioned separately from the base model; record the base checkpoint, tokenizer, chat template, and compatible runtime.
- **Serving.** Several adapters can be served on top of one base, but check tenant isolation, memory, and switching behavior.
- **Merge.** Merging an adapter into the base simplifies serving but complicates rollback and comparison; keep the original artifacts.

The minimum set of checks before accepting a PEFT result: comparison with full fine-tuning or a baseline on the same holdout, measurement of memory and latency during serving, and a check for degradation on data outside the target domain.

## Preference optimization and RLHF

Preference-based training changes the distribution of answers rather than adding facts. The typical order is SFT on high-quality examples, then preference optimization.

- **Reward model and RL.** The reward model is trained on better/worse pairs; the policy is optimized against it. The risk is optimizing against an imperfect reward rather than against real quality.
- **DPO and related offline methods.** They work on ready-made preference pairs without a separate generation loop; they are cheaper and easier to reproduce but sensitive to the quality and coverage of the pairs.
- **Online methods (for example, the GRPO family).** They require generation and scoring in a loop; they give a different stability and cost profile than the offline approach.
- **Labeling.** Preferences are subjective: record the annotator instructions, agreement, and the share of disputed pairs.
- **Safety regression.** Optimizing for "helpfulness" can degrade refusals and abuse protection; safety eval is mandatory and is not derived from the overall score.
- **Data from the product.** Logs and user votes are not a ready-made dataset: rights, consent, deduplication, and personal data protection are required.

Reward hacking is detected not by training loss but by the divergence between the reward metric and a blinded human evaluation on the holdout.

## Synthetic data

Synthetic data is useful when real examples are scarce or sensitive. It is not free in terms of quality and rights.

- Generate with an explicit schema, checks, and domain constraints; keep the prompt, the generating model, and the seed.
- Filter by rules, then review a sample manually; the rejection rate is a metric of the generator's quality.
- Look for duplicates and near-duplicates, including overlap with eval sets; synthetic data easily creates leakage.
- For tabular data, use synthetic table generators with validation of statistical properties and the risk of reconstructing records.
- Check the license of the generating model and whether its outputs may be used for training.
- Keep an admixture of real data and compare "real only" versus "real + synthetic" on the same holdout.

Synthetic data generated by the same model as the target reinforces that model's errors and style; this is a limitation, not an implementation detail.

## Distillation

Distillation transfers a teacher's behavior into a compact model. Distinguish transferring answers from transferring trajectories.

- **Answers.** The student trains on the teacher's outputs; cheaper, but it inherits errors and does not see the process.
- **Trajectories and reasoning.** Intermediate steps are transferred; they require checking that the steps are correct, not only the final answer.
- **On-policy variants.** The student generates, the teacher scores; more expensive, but it better covers the student's own errors.
- **Rights.** Check the terms of use for the teacher's outputs and the restrictions of its license.
- **Evaluation.** Compare the student with the teacher and with the baseline on the same tasks, separately on rare and hard cases.

Distillation does not replace eval: a smaller model may look comparable on the average score and be noticeably worse on critical segments.

## Speculative decoding

Speculative decoding speeds up inference, not training. A draft model proposes tokens and the target model verifies them in a batch; when the distributions match, the result remains equivalent to the target model.

- The gain depends on the share of accepted tokens, not on the size of the draft model.
- The draft model must be close enough in distribution and cheaper than the target.
- Check latency on a real request profile, including long answers and streaming.
- Do not confuse inference speedup with quality improvement: quality metrics must not change.
- Respect the licenses and usage restrictions of the additional model.

## Before training

1. Write down the scenario, target users, tolerable errors, quality criteria, and safety constraints.
2. Record the baseline on the current approach and an independent set of eval tasks.
3. Check the rights to the base model, the input/target data, teacher outputs, and the trained result.
4. Check data quality and provenance according to the [data governance](data-governance.md) procedure.
5. Split train, validation, and test before augmentation and other transformations; exclude duplicates and leakage of related examples.
6. Estimate the budget for GPU/CPU, time, checkpoint storage, reruns, serving, and monitoring; set an experiment limit in advance.
7. Define who approves the release, how the version is rolled back, and how the model's use is discontinued.

If the baseline already meets the criteria, if there is no lawful and safe dataset, or if the result cannot be evaluated independently, do not start training.

## Experiment design

- Change one substantive factor per run: model, data, method, parameters, or processing step.
- Keep the final holdout unchanged; do not tune the configuration on it.
- Maintain a small experiment matrix with the hypothesis, config, cost, metrics, failures, and decision.
- Analyze critical segments and error types separately; an overall score can hide a regression.
- For stochastic procedures, fix the seed where applicable and repeat the run if the variance affects the decision.
- Compare against the baseline on quality, safety, latency, inference cost, and full-cycle cost, including data creation and maintenance.

Training loss or a successful job run does not by itself prove an improvement on the target task.

## Reproducibility and artifacts

Keep enough metadata to repeat and audit the work:

- the identifier and exact version of the base model, tokenizer, and chat template;
- references to the approved versions of datasets, splits, and preprocessing;
- code and dependencies, configuration, seed, and environment;
- training and eval logs, the selected checkpoint, and the reason for the choice;
- the artifact version, license restrictions, and the responsible owner;
- measurements of quality, safety, cost, latency, and memory.

Do not put private data, credentials, or raw user requests into Git, logs, or model cards.

## Release and maintenance

Before going to production:

- repeat the eval on a protected holdout and test refusals, abuse, and critical scenarios;
- check the compatibility of the model, tokenizer/template, serving runtime, and required hardware;
- measure latency, throughput, memory, and full cost in the target environment;
- release in a limited scope, observe quality, and provide for fallback/rollback;
- set an owner, stopping conditions, a data review schedule, and a procedure for deleting or archiving the version.

After a change to the data, the base model, preprocessing, or serving stack, repeat the relevant evals. Do not treat a previous result as automatically valid for a new build.

## Success criterion

Accept an adaptation only if a repeatable improvement on pre-selected metrics justifies the additional cost and does not violate safety, data rights, or operational constraints. If the effect is small, unstable, or achieved only on training examples, keep the simpler baseline.

## Materials to verify

- Verify the content, versions, and status of the relevant primary sources directly with the vendors; check full texts and licenses against the primary sources.
- [Data governance](data-governance.md) — rights, quality, security, and leak prevention.
- [Evaluation of AI systems](evaluation.md) — offline/online eval, judges, and release gates for an adapted model.
- [Serving and operations](serving-and-operations.md) — latency, rollout, fallback, and post-release monitoring.
- [Evaluating coding agents](../agent-engineering/evaluation.md) — a general comparison methodology to be adapted for an ML experiment.

# LLM: practical foundations

A brief explanation of technical concepts for local and cloud language models: tokens, context, inference, compression and architecture. The choice of workflow, agent harness, task cost and permissions is covered separately in the [guide to coding agents](../agent-engineering/harnesses-and-costs.md). Deliberately absent here: rankings, prices, a list of current models and speed promises — this information ages quickly and depends on the specific provider, version and hardware.

## 1. Generation and tokens

A language model receives a sequence of tokens and computes the probabilities of the next token. Generation repeats this step, appending the chosen token to the sequence.

- **Token** — an element of a specific model's vocabulary. It can be part of a word, a word, a sign, or a space together with text.
- Different tokenizers encode the same text differently. That is why the number of tokens cannot be derived exactly from the number of words or characters.
- **Chat template** defines the representation of roles and special markers. An incompatible template can degrade model performance.
- Input and response are usually counted separately; the provider may also account separately for reused context and additional generation modes.

Practical conclusion: to estimate context, speed and cost, use the tokenizer and telemetry of the specific model, if they are available.

## 2. What the model knows and what it does not guarantee

During ordinary inference the model parameters are not updated. The model can take into account examples and instructions within the current context, but that does not mean long-term learning.

A plausible answer does not guarantee truth. The model can be confidently wrong, miss a requirement or misinterpret tool output. For facts, calculations and code changes, use independent verification: source data, tests, a calculator or a specialized tool.

## 3. Architecture in brief

Many language models use Transformer-like blocks:

- **Self-attention** links token representations within the available context.
- **Feed-forward network** transforms the representation inside each block.
- **Residual connections and normalization** help train and apply deep networks.
- **Causal mask** prevents an autoregressive model from using future tokens during generation.
- Positional mechanisms tell the model the order of elements.

Architectures and implementations differ. The terms on a model card do not replace a test on the task you need.

## 4. Training and adaptation

- **Pretraining** forms the base parameters on training data.
- **Post-training** adapts behavior to instructions, dialogues and preferences.
- **Inference** — using already trained parameters to produce an answer.
- **Fine-tuning** changes the model parameters; it is not the same as giving the model an instruction or connecting document retrieval.
- **In-context learning** — following examples in the current request without updating parameters.

Quality depends not only on model size but also on the data, training method, architecture, chat template, runtime and the specific task.

## 5. Context and inference memory

**Context window** — the number of tokens available to the model within a single request or session according to the model's capabilities and the runtime configuration. It is not long-term memory and not a guarantee that the model uses the whole volume equally well.

During generation the runtime often keeps a **KV cache** for tokens already processed. It reduces recomputation but consumes memory; the actual size depends on the architecture, context length, representation precision and implementation.

Simplified computation scheme:

1. **Prefill** processes the input context.
2. **Decode** generates the answer sequentially.
3. With parallel requests the server can group work into batches.

Long context increases memory consumption and can increase latency. Important constraints and data are better placed explicitly and structurally, rather than loading the whole project "just in case".

## 6. Choosing the next token

The model outputs a probability distribution, and the generation algorithm selects the next element:

- **Greedy** picks the most probable token.
- **Temperature** changes the degree of randomness of the distribution.
- **Top-k** restricts the choice to the most probable options.
- **Top-p** restricts the set of options by cumulative probability.

Settings affect reproducibility and diversity, but by themselves do not fix errors of knowledge and understanding. Behavior under identical settings may differ between runtimes and hardware environments.

## 7. Compression and model families

**Quantization** stores parameters in a lower-precision or smaller representation. It can reduce memory requirements and change speed, but the result depends on the format, hardware and runtime; lower precision can affect quality.

Approximate memory estimate for weights only:

```text
weight size ≈ number of parameters × average bits per parameter / 8
```

This is not a complete estimate of a deployment: memory is also needed for the KV cache, working buffers, the runtime and the operating system. For planning, use the size of the specific file and a measurement on the target environment.

In a **Mixture of Experts (MoE)** model, a router selects a subset of experts to process a token. The total number of parameters and the number of active parameters are different characteristics: the first relates to storing weights, the second to computation. The real savings depend on the implementation and the placement of the model.

## 8. How to evaluate a model or runtime

Compare on identical tasks, environment version, tool access and verification criteria. Record:

- the share of tasks completed at the required quality;
- tokens or cost by category, if available;
- time to first response and total task time;
- peak memory and hardware constraints;
- the number of tool calls, retries and human corrections;
- failures, refusals and violations of constraints.

An average public ranking does not replace a test on the team's tasks. Do not change the model, prompt, harness and permissions at the same time: otherwise it will be unclear what affected the result.

## 9. Brief glossary

| Term | Meaning |
|---|---|
| Inference | Using a trained model for generation |
| Tokenizer | Converter of text into model tokens and back |
| Context | The sequence of input and previously generated tokens available to the model |
| KV cache | Stored keys and values to speed up sequential generation |
| Quantization | Representing weights with lower precision or size |
| MoE | An architecture with several experts and a routing mechanism |
| Prefill / decode | Processing the input / step-by-step generation |
| Fine-tuning | Additional training of model parameters |

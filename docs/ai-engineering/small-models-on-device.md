# Small models and on-device inference

**Snapshot:** 11.12.2026. This material describes when a small model on the device is better than a cloud model, how to assess its suitability and what to check before release; verify concrete models, formats and runtime flags in the primary sources `ollama`, `onnxruntime`, `huggingface-transformers`.

A small language model (SLM) is a relative concept: a model that can run on the target device in acceptable time and with acceptable quality. The threshold is set by the task, the hardware and the budget, not by the parameter count alone.

## When on-device is justified

- Data must not leave the device or the region.
- Operation without a network is required: offline, in the field, in an isolated environment.
- Latency is critical, and a network round trip adds uncertainty.
- The load is high-volume and distributed: client-side inference relieves part of the server capacity.
- Predictable availability is needed without dependence on a third-party API.

Counter-cases: the task requires complex reasoning, long context, reliable tool use or rare languages; then a cloud model may be the only reasonable option even when a local one is available.

## What determines suitability

| Factor | What to check | Typical mistake |
|---|---|---|
| Memory | Peak consumption of weights, KV cache and runtime | Counting only the size of the model file |
| Quantization | Format (for example, 8- or 4-bit), quality loss on target tasks | Choosing the most aggressive format without eval |
| Device | CPU, GPU, NPU, unified memory, available accelerators | Testing only on the most powerful machine |
| Heat and power | Throttling, heating, battery drain during long runs | Measuring a single short request |
| Disk and updates | Delivery size, download speed, checksum, rollback | Downloading a model without verifying the source |
| Runtime | Architecture support, chat template, tokenizer | Expecting "any model with any runtime" compatibility |
| Context | Real limit and quality at that length | Confusing the maximum window with the working one |

Quantization reduces memory but changes the distribution of answers. Check not "did it get faster" but "did quality hold on the critical scenarios".

## Runtimes and packaging

- Local runtimes are convenient for a prototype and desktop scenarios, but they do not guarantee identical behavior on mobile platforms.
- Cross-platform runtimes provide execution providers for specific hardware; the choice of provider affects speed and operator compatibility.
- The model format and tokenizer must match what the runtime expects; the chat template is part of the contract, not a formatting detail.
- A model is an artifact with a version, a license and a checksum. Record the source and verify it on update.
- For mobile and embedded builds, the binary size and the set of operators matter, not just the weights.

A model from an untrusted source can be constructed to consume memory or compute. Verify the artifact before running it and test in an isolated environment.

## Privacy

"On the device" does not automatically mean "private":

- check the telemetry of the runtime and the application;
- make sure there is no silent fallback to the cloud;
- determine where logs, cache and request history are stored;
- check whether prompts and files are sent to third-party services;
- provide for deletion of local data at the user's request.

If cloud fallback is allowed, it must be explicit, with consent and with the same data restrictions as the primary path.

## On-device eval

- Quality: the same task set as for the cloud model, with separate critical segments.
- Latency: time to first token and the full response on the target device, not on a server.
- Memory: peak consumption at the maximum context length.
- Stability: a long session, repeated launches, recovery from out-of-memory.
- Heat and power: degradation after several minutes of load, battery drain.
- Cold start: model loading and the first response after an application restart.
- Failures: behavior on out-of-memory, unsupported input and a corrupted artifact.

Measurements on an emulator do not replace measurements on a real device: NPU, memory and throttling behave differently.

## Operation and updates

- Version the model and the runtime separately; record the compatible pair.
- A model update is a release: it needs eval, staged rollout and rollback.
- Do not delete the previous version before the new one is confirmed to work.
- Limit the download size and provide for resumption and integrity verification.
- For a fleet of devices, collect telemetry by version, errors and quality degradation.

## When to keep the cloud

- Maximum accuracy is needed on complex tasks.
- Long context or heavy tool use is required.
- Devices are too heterogeneous to support a single profile.
- Model updates must arrive instantly and centrally.
- There are no resources for eval across the device fleet.

A hybrid option is routing: simple requests locally, complex ones in the cloud with explicit consent. Such a scheme requires measurement, not an assumption about which requests are "simple".

## Launch checklist

1. The task and the target devices are fixed, including the minimum configuration.
2. The runtime and format are chosen, and tokenizer and chat template compatibility is verified.
3. Eval of the full and the quantized version has been run on the same set.
4. Latency, memory, cold start, heat and power are measured on a real device.
5. Privacy is verified: telemetry, logs, cache, fallback.
6. The model artifact has a checksum, a license and a verifiable source.
7. There is a staged rollout and a rollback to the previous version.
8. A fallback is defined: the cloud with consent or a safe refusal.

## Limitations

- Concrete models and their quality change quickly; this material contains no ratings and no prices.
- Runtime behavior differs by platform and version; test on the target build.
- A small model is usually weaker on long context, rare languages and multi-step tool use.
- On-device inference does not remove the need for legal and privacy review.

## Materials to check

- Local model runs and API compatibility — the `ollama` source.
- Cross-platform inference, execution providers and quantization — the `onnxruntime` source.
- Models, tokenizers and chat templates — the `huggingface-transformers` source.
- [Serving and operations](serving-and-operations.md) — rollout, fallback and observability.
- [Evaluating AI systems](evaluation.md) — task sets, metrics and release gates.
- [Cost and efficiency](cost-and-efficiency.md) — total expenditure, not just the price per call.

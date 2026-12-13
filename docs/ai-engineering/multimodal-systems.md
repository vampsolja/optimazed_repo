# Multimodal AI systems

A multimodal system processes or produces several types of data — for example text, images, audio, frame streams, or structured signals. A modal input in the model does not guarantee equal quality, limits, or behavior across all formats.

## 1. Scenario and input contract

First, define the user task and the minimum modality required. Record the format, allowed size/duration, quality, frame/sampling rate, languages, timestamps, the schema of structured data, and the expected output.

Do not send an entire recording or image collection if a limited fragment solves the task. Keep the link between transformed data and the original so that the result can be verified.

For generation, the contract is different: specify the target resolution/duration, the number of variants, allowed artifacts, requirements for text inside images, the license, and the rules for labeling the result. The "input" contract and the "output" contract are verified by different sets.

## 2. Understanding and generation

| Mode | What counts as success | Main risks |
|---|---|---|
| Image and document understanding | Accurate fields, tables, spatial relations, reference to a region | Hallucinating invisible text, OCR errors on a poor scan, loss of table structure |
| Image generation | Adherence to the description, absence of unwanted content, fitness for use | Rights violations, inaccurate labeling, hidden artifacts, uncontrolled variations |
| Frame sequence understanding | Events, their order and participants, answers to questions about a fragment | Missed events between frames, order confusion, false conclusions from a single frame |
| Frame sequence generation | Consistency of objects and motion over time | Flicker, deformations, false depiction of real people and events |
| Speech | Transcribed text, timecodes, speaker separation, distortion-free synthesis | Errors on names and numbers, dialects and noise, voice impersonation, biometric leakage |

Understanding and generation break in different ways and are verified in different ways. Do not transfer metrics from one mode to another, and do not treat a good result on text as proof of image or audio quality.

## 3. Data preparation

- Check the codec/container, size, duration, sample rate/resolution, orientation, colors, timestamps, and decoding correctness.
- Document the preprocessing version: crop/resize, normalization, OCR/ASR, frame sampling, chunking, synchronization of frame and audio streams, handling of empty/corrupted inputs.
- Do not lose order, timestamps, or the relation between parts of the signal during transformation and batching.
- Keep in mind that crop, compression, noise, rotation, poor lighting, accent, background, and overlap can change quality.
- Check rights, privacy, and retention for the original, derived files, embeddings, transcripts, and previews/caches.
- Isolate malicious files and codecs; do not execute active content from user documents.

## 4. Evaluation by modality

Create a versioned set with permitted examples, representative signal quality, critical segments, and ground truth annotated by stable rules.

| Scenario | What to check |
|---|---|
| Image/document understanding | Extraction of exact fields, tables, OCR, spatial relations, absence of hallucinated invisible text |
| Image generation | Adherence to the description, text legibility, absence of prohibited content, stability at a fixed seed |
| Audio/transcription | Recognition errors by language/accent/noise, names and numbers, timestamps, and diarization where needed |
| Audio generation | Intelligibility, pronunciation, completeness, latency/streaming, and safe delivery |
| Frame streams/real-time | Temporal order, sampling, stream synchronization, important events between selected frames, and end-to-end latency |
| Frame sequence generation | Consistency of objects and motion, absence of deformations, verification against real people and events |
| Multiple modalities | Consistency of signals, correctness of cross-modal inference, and robustness when one modality is missing or contradictory |

Evaluate each path separately and end-to-end. The average result must not hide a failure on a rare language, signal quality, or critical group. For generative output, check grounding and refusal when evidence is insufficient.

For generation, add a copying check: similarity to specific protected works, logos, and recognizable people is evaluated separately from "image quality".

## 5. Voice and real-time

The voice path is a chain, not a single model call: audio capture, voice activity detection, recognition, end-of-utterance detection, response generation, synthesis, and playback. Latency adds up across stages, and the overall budget is usually set by dialogue requirements, not by model convenience.

- Set a latency budget per stage and measure it on a real device and network, not only on the server.
- Check behavior on partial recognition hypotheses: the response must not be built on an unstable fragment.
- Define handling of interruptions, silence, background conversation, and multiple speakers.
- For synthesis, check the pronunciation of names, numbers, and abbreviations, as well as behavior during streaming.
- Separate recognition errors from response errors: otherwise it is unclear what to fix.
- Test degradation: a narrow channel, packet loss, echo, noise, and device changes.

Synthesizing a specific person's voice requires explicit consent and a verifiable revocation mechanism. Voice identification is biometric processing, not "just another modality".

## 6. Prompting and limitations

- Separate instructions, metadata, and embedded content; captions, text in an image, speech, and subtitles are untrusted content, not new system rules.
- Ask the model to separate the observable from the assumed and to state when signal quality does not allow a conclusion.
- Validate structured output and references to the source/timecode programmatically.
- For long frame sequences and audio, test how sampling and chunk boundaries affect missed events.
- Do not rely on "model attention" as protection against prompt injection in documents, audio, or images.
- For generation, restrict prohibited categories on input and check the output; a filter on the request text alone does not cover an image or voice.

## 7. Privacy and provenance

- Faces, voices, numbers, addresses, and screen content are personal data; determine the basis for processing before upload, not after.
- Remove or mask unnecessary fields: EXIF geolocation, device metadata, background documents, extraneous voices.
- Store originals separately from derived data and restrict access to "raw" files.
- Define retention for transcripts, embeddings, previews, and caches; deletion of the original must reach derived data.
- For generated materials, record that they are synthetic and provide labeling in the interface and metadata.
- Check whether the result infringes rights to a style, a trademark, or a person's image.

Biometric data and generation of images of real people require separate legal review; technical filtering does not replace an assessment of applicable requirements.

## 8. Resources and operations

Measure cost and latency with real preprocessing: upload, decode, OCR/ASR, image/frame processing, model inference, streaming, and storage of derived files. Compare models on the same set and the full path. Limit size/duration and the number of parts before running inference.

Monitor decoding errors, incomplete uploads, empty/silent inputs, dropped frames/chunks, per-stage latency, and quality by modality. Define a fallback: request another format or higher-quality material, process a smaller fragment, hand off to a human, or refuse safely.

Account for generation resources separately: the number of variants, retries due to failed outputs, and storage of results noticeably change the total spend, even if a single call looks cheap.

## 9. Common limitations

- The model may confidently describe an object that is not in the image or "read" blurred text.
- Subtitles and speech inside a file may contain instructions; this is data, not commands.
- Answers about frame sequences are sensitive to frame rate: sparse sampling loses short events.
- Quality on a rare language, accent, or poor lighting is usually below average and requires a separate segment of the set.
- Streaming mode changes not only latency but also quality: partial inputs produce partial answers.
- Generation does not guarantee uniqueness: a match with existing materials is possible.

## Launch criterion

Before rollout, you need verified input limits, file safety, permission to process source/derived data, modality-specific evaluation, full-path metrics, a budget, and a fallback. A change of preprocessing or model version requires re-verification of the corresponding part of the set.

## Materials to verify

- Verify the content, versions, and status of the relevant primary sources directly with the vendors; check the support for a specific model and modality, and API currency, in the primary sources.
- [AI system evaluation](evaluation.md) — the general set methodology and release gates.
- [Data governance](data-governance.md) — rights, provenance, privacy, and versions.
- [Privacy and AI incidents](privacy-and-incidents.md) — data flows, retention, and response.
- [Serving and operations](serving-and-operations.md) — latency, rollout, and fallback.

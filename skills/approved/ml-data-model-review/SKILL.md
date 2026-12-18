---
name: ml-data-model-review
description: Collect file-grounded review evidence for datasets, training and evaluation pipelines, model export, and inference integration.
---

# ML Data Model Review

Use for a requested review of machine-learning dataset quality, labels, split leakage, training or validation pipelines, metrics, model conversion, quantization, or inference integration. Do not classify an ordinary application bug as an ML defect without evidence.

Read relevant workspace files such as data manifests, label definitions, pipeline code, configuration, existing metric reports, export metadata, and inference code. Look for source-visible mismatches in class mappings, split grouping, preprocessing, postprocessing, tensor shape or dtype, evaluation support counts, and deployment assumptions. Distinguish recorded results from independently reproduced results. A metric in a report is evidence of a recorded value, not proof of generalization or target-device suitability.

This JARVIS route uses only read-only workspace tools and literal search when explicitly requested. It cannot download data, train or retrain models, run benchmarks, export or quantize models, call cloud jobs, execute target devices, or modify project files. Do not claim to have inspected a full dataset or verified numerical parity when only snippets or metadata were read.

In the final assistant content, return ONLY a JSON object with one key, `evidence`, containing a nonempty array of objects with exactly `path` and `quote`. Every quote must be an exact substring of a `read_file` result, at most 500 characters, and relevant to the requested ML scope. Do not add Markdown fences, metric conclusions, severity, or a deployment verdict. The host presents these excerpts as preliminary evidence for later human review.

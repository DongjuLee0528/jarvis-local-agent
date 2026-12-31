# Local model provenance

| Component | Source and revision | License evidence | Local status |
| --- | --- | --- | --- |
| Base model | [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B) | The model repository identifies Apache-2.0 and publishes a [LICENSE](https://huggingface.co/Qwen/Qwen3.6-27B/blob/main/LICENSE). | Weights are not copied into Git. |
| Quantized GGUF | [Unsloth Qwen3.6-27B-GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF), [file addition at `70d7dae92cd4a3536f2ccf3d9f7ee0e8a5554669`](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF/commit/70d7dae92cd4a3536f2ccf3d9f7ee0e8a5554669) | The Unsloth model repository identifies Apache-2.0. The [GGUF file page](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF/blob/main/Qwen3.6-27B-UD-Q8_K_XL.gguf) publishes the hash below. | `models/Qwen3.6-27B-UD-Q8_K_XL.gguf`, 35,325,163,744 bytes, SHA-256 verified locally: `19a2f4733a863088bc06665bf307dca95f7d4370b4d8690340cdff9992fe48c6`. Git-ignored. |
| Runtime | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp), local checkout `f7c9e791ea1695e3c3ae5912e387d707d37284d3` | Local `runtime/llama.cpp/LICENSE` is MIT. | Runtime directory is Git-ignored; no bundled binary is published. |

The local file hash matches the hash shown on the Unsloth file page and the earlier user terminal check. This verifies the installed file bytes against that published artifact. It does not certify model behavior, third-party conversion internals, or every runtime dependency. Recheck the applicable license and build dependencies before distributing weights or binaries.

# Optional report interpretation

Every public mission and mathematical calculation runs without a model. The Windows and Python notebook can send a selected saved report to a model you operate or a service you choose. The interpretation has its own label and timestamp. The model receives report evidence, which can contain user-imported research.

| Endpoint | Base URL example | Protocol |
|---|---|---|
| llama.cpp server or compatible local server | `http://127.0.0.1:8080/v1` | Compatible chat |
| Ollama | `http://127.0.0.1:11434` | Ollama chat |
| OpenAI | `https://api.openai.com/v1` | Compatible chat |
| Other hosted model | Operator's HTTPS base URL | Match its supported chat protocol |

Open the desktop notebook, run or select a saved report, expand **Optional AI interpretation**, enter the advertised model ID, and send. Enter credentials only for the endpoint you selected. The desktop UI clears the password field after the request. Remote providers require HTTPS.

For CLI operation supply a key through your process environment as `DRAGONHYDRA_AI_KEY` if your provider needs one. Run `dragonhydra interpret 1 --style ollama --endpoint http://127.0.0.1:11434 --model MODEL_NAME`. Use your installed model's actual name. A report is sent only when you invoke interpretation.

Obtain a model and inference runtime separately. Select a model whose memory requirements fit the device and follow its publisher's setup instructions. [llama.cpp](https://github.com/ggml-org/llama.cpp) · [Ollama](https://github.com/ollama/ollama)

The release tested both wire protocols with an isolated loopback service. Device speed, installed models, hosted accounts and live billable inference depend on the user. For optional Codex engineering, open a source checkout in your existing coding environment and follow [AGENTS.md](AGENTS.md). Codex credentials and automatic agent execution are outside the application.


# Leo-CLI (`leon`)

**LEON** is the local CLI companion for the **Leo-Book (nim-blog)** platform. It serves as an autonomous workspace companion tailored for Web3 builders and DevRel engineers. 

With `leon`, you can:
- **Chat** with multiple LLMs (Gemini, Claude, OpenAI, Ollama) directly from your terminal, injected automatically with your local project context.
- **Scaffold** protocol integrations fetched straight from the Leo-Book DaaS.
- **Manage** local context by parsing manifest files.
- **Publish** and **Pipeline** signals and updates instantly to your audience.

---

## 🚀 Installation

1. **Prerequisites**: Python >= 3.11
2. **Setup virtual environment**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. **Install the CLI**:
   ```bash
   pip install -e .
   ```

Verify installation:
```bash
leon --help
```

---

## ⚙️ Configuration

Copy the example environment variables and configure your `.env` file:
```bash
cp .env.example .env
```

| Environment Variable | Description | Default | Required? |
|----------------------|-------------|---------|-----------|
| `LEON_API_URL` | Fast API backend URL for Leo-Book | `http://localhost:8000` | No |
| `LEON_LLM_PROVIDER` | Default LLM to use (`gemini`, `anthropic`, `openai`, `ollama`) | `gemini` | No |
| `GEMINI_API_KEY` | Your Google Gemini API Key | — | If using Gemini |
| `ANTHROPIC_API_KEY` | Your Anthropic Claude API Key | — | If using Anthropic |
| `OPENAI_API_KEY` | Your OpenAI API Key | — | If using OpenAI |
| `ADMIN_API_KEY` | Key for triggering pipelines or publishing content | — | For `pipeline`/`publish` |

---

## 📖 Usage

### ✨ Interactive Chat
Engage in an interactive terminal chat with your chosen LLM. It automatically loads `.leon-context.md` from your directory to ground the LLM in your project.

```bash
leon chat
# Or focus on a specific protocol and change the provider:
leon chat --provider anthropic --protocol Ripple
```

**In-Chat Slash Commands:**
- `/context` — Show the currently loaded local project context.
- `/search [query]` — Query the Leo-Book Data-as-a-Service (DaaS) infrastructure for protocol info and inject it into the conversation history.
- `/memory save` — Summarize the current conversation's decisions/findings and save them back to `.leon-context.md`.
- `/quit` — Exit chat.

### 🧠 Context Generation
Auto-generate a memory context file (`.leon-context.md`) for your current project. It scans packages (`package.json`, `go.mod`, `pyproject.toml`, `Cargo.toml`), parses git information, and catalogs your directory tree.
```bash
leon context init
# To view the current context:
leon context show
```

### 🏗️ Integration Scaffolding
Instantly generate integration boilerplates into your local project workspace by querying the Leo-Book DaaS.
```bash
# Scaffold Ripple integration into the ./src directory
leon scaffold @Ripple --out ./src
```
`leon` will automatically detect your project framework (React, Next.js, Vue, Python, Go, Rust) and format the file with the appropriate extension.

### 🔄 Admin Pipelines
Trigger the full "scrape → triage → generate" cycle straight from the terminal. Admin token (`ADMIN_API_KEY`) is required.
```bash
leon pipeline run
# Or poll and watch for incoming signals every 10 seconds:
leon pipeline run --watch
```

### 📢 Content Publishing
Review unpublished draft content and launch it straight to Leo-Book subscribers.
```bash
# Publish updates interactively
leon publish updates

# Publish specific records directly by ID
leon publish docs --id 1234
```
Supported content types: `updates`, `docs`, `devhang`.

---

## 🏗️ Architecture

- **`main.py`**: Entrypoint for all Typer commands (`chat`, `context`, `scaffold`, `pipeline`, `publish`).
- **`api.py`**: `httpx` logic wrapping the `nim-blog` API endpoints.
- **`llm.py`**: A unified interface mapping instructions to Claude, Gemini, OpenAI, or a local Ollama model.
- **`memory.py`**: Auto-detects dependencies and structure to build `.leon-context.md`.
- **`config.py`**: Loads central configurations from the environment.

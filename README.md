# leo-cli

`leon` is a terminal companion for the [Leo-Book (nim-blog)](https://github.com/phamdat721101/leon-cli) platform. It connects your local project to Leo-Book's protocol data, LLM providers, and publishing pipeline.

Requires Python 3.11+.

---

## Install

**curl (recommended)**

```bash
curl -fsSL https://raw.githubusercontent.com/phamdat721101/leon-cli/main/install.sh | bash
```

The script checks for Python 3.11+, installs via `pipx` if available, and falls back to an isolated venv at `~/.leo-cli/`.

**pipx**

```bash
pipx install git+https://github.com/phamdat721101/leon-cli.git
```

**pip + venv**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install git+https://github.com/phamdat721101/leon-cli.git
```

Verify:

```bash
leon --help
```

---

## Configure

```bash
cp .env.example .env
# fill in your API keys
```

| Variable | Default | Required |
|---|---|---|
| `LEON_API_URL` | `http://localhost:8000` | No |
| `LEON_LLM_PROVIDER` | `gemini` | No |
| `GEMINI_API_KEY` | — | If provider=gemini |
| `ANTHROPIC_API_KEY` | — | If provider=anthropic |
| `OPENAI_API_KEY` | — | If provider=openai |
| `ADMIN_API_KEY` | — | For `pipeline` and `publish` |

---

## Commands

### chat

```bash
leon chat
leon chat --provider anthropic --protocol Ripple
```

Starts an interactive terminal chat. Loads `.leon-context.md` as project context. Use `--provider` to select the LLM (gemini, anthropic, openai, ollama) and `--protocol` to focus on a specific protocol.

In-chat commands:

| Command | Effect |
|---|---|
| `/context` | Print the loaded project context |
| `/search Q` | Query Leo-Book DaaS for Q; inject result into chat |
| `/memory save` | Summarize conversation and save to `.leon-context.md` |
| `/quit` | Exit |

### context

```bash
leon context init   # generate .leon-context.md from the current directory
leon context show   # print the context file
```

Scans manifest files (`package.json`, `go.mod`, `pyproject.toml`, `Cargo.toml`), git remote, and the directory tree to build a project context file.

### scaffold

```bash
leon scaffold @Ripple --out ./src
```

Queries Leo-Book DaaS for protocol integration boilerplate. Detects your framework from manifest files and writes a typed output file to the specified directory.

### pipeline

```bash
leon pipeline run
leon pipeline run --watch
```

Triggers the scrape → triage → generate pipeline. Requires `ADMIN_API_KEY`. `--watch` polls for new events every 10 seconds.

### publish

```bash
leon publish updates
leon publish docs --id <record-id>
```

Lists unpublished drafts and publishes selected records to Leo-Book subscribers. Requires `ADMIN_API_KEY`. Content types: `updates`, `docs`, `devhang`.

---

## Architecture

| File | Responsibility |
|---|---|
| `leon/config.py` | Loads env vars (single source of truth) |
| `leon/api.py` | httpx client for nim-blog API endpoints |
| `leon/llm.py` | LLMClient protocol + Gemini/Claude/OpenAI/Ollama impls |
| `leon/memory.py` | `.leon-context.md` read/write/generate |
| `leon/main.py` | All Typer commands |

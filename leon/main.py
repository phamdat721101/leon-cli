from __future__ import annotations
import os
import re
import time
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from leon import api, config, memory
from leon.llm import get_client

app = typer.Typer(
    name="leon",
    help="[bold green]LEON[/] — Leo-Book CLI. Autonomous workspace companion for Web3 builders & DevRel.",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
console = Console()

# ---------------------------------------------------------------------------
# context
# ---------------------------------------------------------------------------
context_app = typer.Typer(help="Manage the .leon-context.md memory file.", no_args_is_help=True)
app.add_typer(context_app, name="context")


@context_app.command("init")
def context_init(
    cwd: str = typer.Option("", help="Directory to scan (default: current dir)"),
):
    """Auto-generate .leon-context.md from the current project."""
    content = memory.generate_context(cwd or None)
    memory.save_context(content)
    console.print(Panel(content, title="[green].leon-context.md[/]", border_style="green"))
    console.print("[green]Saved[/] .leon-context.md")


@context_app.command("show")
def context_show():
    """Print the current .leon-context.md."""
    ctx = memory.load_context()
    if not ctx:
        console.print("[yellow]No .leon-context.md found. Run `leon context init` first.[/]")
        raise typer.Exit(1)
    console.print(Markdown(ctx))


# ---------------------------------------------------------------------------
# chat
# ---------------------------------------------------------------------------
_SYSTEM_BASE = (
    "You are LEON, an expert Web3 & AI developer assistant powered by Leo-Book. "
    "You have deep knowledge of smart contracts, SDKs, DeFi, and protocol integrations. "
    "Be concise, practical, and include code examples when relevant.\n\n"
    "Slash commands available to the user:\n"
    "  /context   — show local project context\n"
    "  /search Q  — query Leo-Book DaaS for protocol Q\n"
    "  /memory save — save conversation summary to .leon-context.md\n"
    "  /quit      — exit\n"
)


@app.command()
def chat(
    protocol: Optional[str] = typer.Option(None, "--protocol", "-p", help="Focus on a specific protocol (e.g. Ripple)"),
    provider: Optional[str] = typer.Option(None, "--provider", help="LLM provider: gemini|anthropic|openai|ollama"),
):
    """Interactive chat with LEO. Reads .leon-context.md for project context."""
    try:
        llm = get_client(provider)
    except ValueError as e:
        console.print(f"[red]{e}[/]")
        raise typer.Exit(1)

    ctx = memory.load_context()
    system = _SYSTEM_BASE
    if ctx:
        system += f"\n## Local Project Context:\n{ctx}"
    if protocol:
        system += f"\n\nFocus protocol: {protocol}"

    messages: list[dict] = [{"role": "system", "content": system}]
    console.print(Panel(
        f"[bold green]LEON[/] chat — provider: [cyan]{provider or config.LLM_PROVIDER}[/]"
        + (f", protocol: [yellow]{protocol}[/]" if protocol else "")
        + "\nType [bold]/quit[/] to exit.",
        border_style="green",
    ))

    while True:
        try:
            user_input = console.input("[bold green]>[/] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Bye.[/]")
            break

        if not user_input:
            continue

        # Slash command handling
        if user_input == "/quit":
            console.print("[dim]Bye.[/]")
            break

        if user_input == "/context":
            console.print(Markdown(memory.load_context() or "_No context file found._"))
            continue

        if user_input == "/memory save":
            summary_prompt = "Summarize this conversation as project context (bullet points, key decisions, current state)."
            messages.append({"role": "user", "content": summary_prompt})
            summary = llm.chat(messages)
            messages.pop()
            memory.save_context(summary)
            console.print("[green]Context saved to .leon-context.md[/]")
            continue

        if user_input.startswith("/search "):
            query = user_input[8:].strip()
            proto = protocol or query
            console.print(f"[dim]Querying DaaS for [yellow]{proto}[/]...[/]")
            try:
                result = api.daas_chat(proto, query)
                answer = result.get("answer", "")
                console.print(Panel(Markdown(answer), title=f"[yellow]DaaS: {proto}[/]", border_style="yellow"))
                # Inject into conversation
                messages.append({"role": "user", "content": f"[DaaS search result for '{query}']:\n{answer}"})
                messages.append({"role": "assistant", "content": "I've retrieved that information from the Leo-Book DaaS. How can I help you use it?"})
            except Exception as e:
                console.print(f"[red]DaaS error: {e}[/]")
            continue

        messages.append({"role": "user", "content": user_input})
        try:
            with console.status("[dim]Thinking...[/]"):
                response = llm.chat(messages)
            messages.append({"role": "assistant", "content": response})
            console.print(Markdown(response))
        except Exception as e:
            console.print(f"[red]LLM error: {e}[/]")
            messages.pop()  # remove failed user message


# ---------------------------------------------------------------------------
# scaffold
# ---------------------------------------------------------------------------
@app.command()
def scaffold(
    protocol: str = typer.Argument(..., help="Protocol name, e.g. @Ripple or Ripple"),
    out: str = typer.Option(".", "--out", "-o", help="Output directory"),
    provider: Optional[str] = typer.Option(None, "--provider", help="LLM provider"),
):
    """Scaffold protocol integration boilerplate into the local project."""
    protocol = protocol.lstrip("@")
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Detect local framework
    framework = _detect_framework()
    console.print(f"[dim]Detected framework: [cyan]{framework}[/][/]")

    # Query DaaS for integration boilerplate
    question = f"Generate a complete integration boilerplate for {protocol} in {framework}. Include install commands and a working code example."
    console.print(f"[dim]Querying Leo-Book DaaS for [yellow]{protocol}[/]...[/]")
    try:
        result = api.daas_chat(protocol, question)
        answer: str = result.get("answer", "")
        sources: list[dict] = result.get("sources", [])
    except Exception as e:
        console.print(f"[red]DaaS error: {e}. Falling back to LLM-only.[/]")
        answer = ""
        sources = []

    # If DaaS had no docs, fall back to LLM knowledge
    if not answer.strip():
        llm = get_client(provider)
        ctx = memory.load_context()
        system = f"You are an expert {protocol} integration engineer. Generate production-ready boilerplate."
        if ctx:
            system += f"\n\n## Local project context:\n{ctx}"
        with console.status("[dim]Generating boilerplate...[/]"):
            answer = llm.chat([{"role": "system", "content": system}, {"role": "user", "content": question}])

    # Detect file extension from code fences
    ext = _detect_ext(answer, framework)
    out_file = out_dir / f"{protocol.lower()}-integration{ext}"
    if ext == ".md":
        out_file.write_text(f"# {protocol} Integration\n\n{answer}")
    else:
        # Extract code block
        code = _extract_code(answer) or answer
        out_file.write_text(code)

    console.print(f"[green]Written:[/] {out_file}")
    if sources:
        console.print("[dim]Sources:[/]")
        for s in sources:
            console.print(f"  [blue]{s.get('url')}[/] (similarity: {s.get('similarity', 0):.2f})")


# ---------------------------------------------------------------------------
# pipeline
# ---------------------------------------------------------------------------
pipeline_app = typer.Typer(help="Leo-Book signal pipeline commands.", no_args_is_help=True)
app.add_typer(pipeline_app, name="pipeline")


@pipeline_app.command("run")
def pipeline_run(
    watch: bool = typer.Option(False, "--watch", "-w", help="Poll for new signals every 10s after triggering."),
):
    """Trigger the full scrape → triage → generate pipeline on Leo-Book."""
    if not config.ADMIN_API_KEY:
        console.print("[red]ADMIN_API_KEY not set. Add it to .env[/]")
        raise typer.Exit(1)
    try:
        result = api.run_pipeline()
        console.print(Panel(f"[green]{result.get('message', 'Pipeline started.')}[/]", border_style="green"))
    except Exception as e:
        console.print(f"[red]Pipeline error: {e}[/]")
        raise typer.Exit(1)

    if watch:
        console.print("[dim]Watching for new signals (Ctrl+C to stop)...[/]")
        seen: set[str] = set()
        try:
            while True:
                time.sleep(10)
                try:
                    events = api.get_events()
                    new = [e for e in events if e.get("id") not in seen]
                    for ev in new:
                        seen.add(ev["id"])
                        _print_event(ev)
                except Exception:
                    pass
        except KeyboardInterrupt:
            console.print("\n[dim]Stopped.[/]")


# ---------------------------------------------------------------------------
# publish
# ---------------------------------------------------------------------------
@app.command()
def publish(
    content_type: str = typer.Argument(..., help="Content type: updates | docs | devhang"),
    record_id: Optional[str] = typer.Option(None, "--id", help="Publish a specific record ID directly."),
):
    """Publish draft content to Leo-Book (notifies subscribers)."""
    valid = {"updates", "docs", "devhang"}
    if content_type not in valid:
        console.print(f"[red]Invalid type. Choose from: {', '.join(valid)}[/]")
        raise typer.Exit(1)
    if not config.ADMIN_API_KEY:
        console.print("[red]ADMIN_API_KEY not set. Add it to .env[/]")
        raise typer.Exit(1)

    table_map = {"updates": "content_updates", "docs": "doc_snippets", "devhang": "dev_hang_topics"}
    table = table_map[content_type]

    if record_id:
        ids = [record_id]
    else:
        # List unpublished records
        try:
            records = api.get_content(content_type, published_only=False)
            unpublished = [r for r in records if not r.get("is_published")]
        except Exception as e:
            console.print(f"[red]Failed to fetch records: {e}[/]")
            raise typer.Exit(1)

        if not unpublished:
            console.print("[yellow]No unpublished records found.[/]")
            raise typer.Exit()

        _print_records_table(unpublished, content_type)
        raw = console.input("\n[bold]Enter ID(s) to publish (comma-separated, or 'all'):[/] ").strip()
        if raw.lower() == "all":
            ids = [r["id"] for r in unpublished]
        else:
            ids = [x.strip() for x in raw.split(",") if x.strip()]

    published = []
    for rid in ids:
        try:
            result = api.publish_record(table, rid)
            published.append(result.get("record", {}))
            console.print(f"[green]Published[/] {rid} — notified {result.get('notified_count', 0)} subscriber(s)")
        except Exception as e:
            console.print(f"[red]Failed to publish {rid}: {e}[/]")

    if published:
        console.print(f"\n[bold green]{len(published)} record(s) published.[/]")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _detect_framework() -> str:
    cwd = Path.cwd()
    if (cwd / "package.json").exists():
        try:
            import json
            data = json.loads((cwd / "package.json").read_text())
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            if "next" in deps:
                return "Next.js"
            if "react" in deps:
                return "React"
            if "vue" in deps:
                return "Vue"
            return "Node.js"
        except Exception:
            return "Node.js"
    if (cwd / "go.mod").exists():
        return "Go"
    if (cwd / "pyproject.toml").exists() or (cwd / "requirements.txt").exists():
        return "Python"
    if (cwd / "Cargo.toml").exists():
        return "Rust"
    return "generic"


def _detect_ext(text: str, framework: str) -> str:
    lang_map = {
        "```typescript": ".ts", "```ts": ".ts",
        "```javascript": ".js", "```js": ".js",
        "```python": ".py", "```go": ".go", "```rust": ".rs",
    }
    for fence, ext in lang_map.items():
        if fence in text:
            return ext
    fw_map = {"Next.js": ".ts", "React": ".tsx", "Vue": ".vue", "Go": ".go", "Python": ".py", "Rust": ".rs"}
    return fw_map.get(framework, ".md")


def _extract_code(text: str) -> str:
    match = re.search(r"```[a-z]*\n(.*?)```", text, re.S)
    return match.group(1).strip() if match else ""


def _print_event(ev: dict) -> None:
    urgency_color = {1: "red", 2: "yellow", 3: "green"}.get(ev.get("urgency_tier", 3), "white")
    console.print(
        f"[{urgency_color}][T{ev.get('urgency_tier')}][/] "
        f"[bold]{ev.get('protocol')}[/] — {ev.get('title', '')}"
    )


def _print_records_table(records: list[dict], content_type: str) -> None:
    table = Table(title=f"Unpublished {content_type}", border_style="dim")
    table.add_column("ID", style="dim", max_width=36)
    table.add_column("Title / Protocol")
    table.add_column("Created", style="dim")
    for r in records:
        title = r.get("status_summary") or r.get("tool_name") or r.get("topic_title") or "—"
        protocol = r.get("protocol_name") or ""
        display = f"{protocol}: {title}" if protocol else title
        created = str(r.get("created_at", ""))[:10]
        table.add_row(str(r.get("id", "")), display, created)
    console.print(table)


if __name__ == "__main__":
    app()

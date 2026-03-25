#!/usr/bin/env bash
set -euo pipefail

# install.sh — Install leon (leo-cli)
# Usage: curl -fsSL https://raw.githubusercontent.com/phamdat721101/leon-cli/main/install.sh | bash

REPO_GIT="git+https://github.com/phamdat721101/leon-cli.git"
REPO_HTTPS="https://github.com/phamdat721101/leon-cli.git"
VENV_DIR="$HOME/.leo-cli"
BIN_DIR="$HOME/.local/bin"

die()  { echo "ERROR: $*" >&2; exit 1; }
info() { echo "==> $*"; }

# --- require Python 3.11+ ---
info "Checking Python..."
PYTHON=$(command -v python3 || command -v python || true)
[ -z "$PYTHON" ] && die "Python not found. Install Python 3.11+ and retry."

PY_VER=$("$PYTHON" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PY_MAJOR=$(echo "$PY_VER" | cut -d. -f1)
PY_MINOR=$(echo "$PY_VER" | cut -d. -f2)
{ [ "$PY_MAJOR" -ge 3 ] && [ "$PY_MINOR" -ge 11 ]; } || die "Python 3.11+ required. Found $PY_VER."
info "Python $PY_VER OK."

# --- pipx (preferred) ---
if command -v pipx &>/dev/null; then
    info "Installing via pipx..."
    pipx install "$REPO_GIT" --force
    info "Installed. Run: leon --help"
    exit 0
fi

# --- fallback: venv + wrapper ---
info "pipx not found. Installing into $VENV_DIR..."
"$PYTHON" -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install -q --upgrade pip
"$VENV_DIR/bin/pip" install -q "$REPO_GIT"

mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/leon" <<'EOF'
#!/usr/bin/env bash
exec "$HOME/.leo-cli/bin/leon" "$@"
EOF
chmod +x "$BIN_DIR/leon"

info "Done."
echo ""
echo "Add $BIN_DIR to PATH if not already present:"
echo '  export PATH="$HOME/.local/bin:$PATH"'
echo ""
echo "Then configure:"
echo "  cp .env.example .env  # add your API keys"
echo "  leon --help"

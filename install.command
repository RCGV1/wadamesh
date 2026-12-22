#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Finder opens .command files with a minimal PATH and a different working directory.
set -e
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
for candidate in python3.12 python3.13 python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null && "$candidate" -c 'import sys, venv; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    exec "$candidate" scripts/install.py "$@"
  fi
done
if command -v uv >/dev/null; then
  exec uv run --no-project --python 3.12 scripts/install.py "$@"
fi
echo "Install Python 3.10 or newer with venv and pip, then reopen this installer." >&2
exit 1

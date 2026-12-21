#!/usr/bin/env bash
# Helper script to push this sanitized framework repository to your GitHub account.
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <GITHUB_REPO_HTTPS_OR_SSH_URL>"
  echo "Example: $0 https://github.com/YOUR_USERNAME/r302-multi-ai-framework.git"
  exit 1
fi

REMOTE_URL="$1"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "$REMOTE_URL"
else
  git remote add origin "$REMOTE_URL"
fi

git branch -M main
echo "Pushing 'main' to $REMOTE_URL ..."
git push -u origin main
echo "Done! Your sanitized framework is now live on GitHub."

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

git init
git branch -M main
git remote remove origin 2>/dev/null || true
git remote add origin https://github.com/cccczzzz778-byte/103Ambulance.git
git add .

if ! git diff --cached --quiet; then
  git commit -m "Initial release: 103 Emergency Control v1.0"
fi

git push -u origin main

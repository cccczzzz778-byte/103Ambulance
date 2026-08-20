#!/usr/bin/env bash
set -euo pipefail

REPO="cccczzzz778-byte/103Ambulance"
echo "103 Ambulance GitHub Pages deploy boshlandi..."

# Run this script from the repo root.
if [ ! -d ".git" ]; then
  echo "XATO: Bu skript GitHub Codespace repository root ichida ishlatilishi kerak."
  exit 1
fi

git add docs/index.html

if ! git diff --cached --quiet; then
  git commit -m "Deploy 103 Ambulance frontend to GitHub Pages"
  git push origin main
else
  echo "Frontend faylida yangi o'zgarish yo'q."
fi

echo "GitHub Pages yoqilmoqda..."
if command -v gh >/dev/null 2>&1; then
  if gh api --method POST "repos/$REPO/pages" \
      -f "source[branch]=main" \
      -f "source[path]=/docs" >/dev/null 2>&1; then
    echo "GitHub Pages yaratildi."
  else
    gh api --method PUT "repos/$REPO/pages" \
      -f "source[branch]=main" \
      -f "source[path]=/docs" >/dev/null 2>&1 || true
    echo "GitHub Pages sozlamasi yangilandi yoki allaqachon faol."
  fi
else
  echo "gh CLI topilmadi. GitHub -> Settings -> Pages -> Deploy from a branch -> main /docs ni tanlang."
fi

echo
echo "TAYYOR:"
echo "https://cccczzzz778-byte.github.io/103Ambulance/"
echo
echo "GitHub Pages birinchi deploy 1-3 daqiqa olishi mumkin."

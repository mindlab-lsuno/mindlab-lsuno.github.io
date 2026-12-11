#!/usr/bin/env bash
# Build the site and publish _site/ to the gh-pages branch, which GitHub Pages serves.
# Usage: ./deploy.sh            (run from the repository root after committing your changes)
set -euo pipefail
cd "$(dirname "$0")"
python3 build.py
rev=$(git rev-parse --short HEAD)
tmp=$(mktemp -d)
cp -r _site/. "$tmp"
cd "$tmp"
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C "$OLDPWD" config user.name)" -c user.email="$(git -C "$OLDPWD" config user.email)" \
    commit -q -m "Deploy site from $rev"
git push -q -f "$(git -C "$OLDPWD" remote get-url origin)" gh-pages
cd "$OLDPWD" && rm -rf "$tmp"
echo "Deployed $rev to gh-pages."

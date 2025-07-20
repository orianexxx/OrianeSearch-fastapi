#!/usr/bin/env bash
set -euo pipefail

# Navigate to project root
cd "$(dirname "$0")/.."

SUBMODULE_PATH="extraction_sdk"
SUBMODULE_BRANCH="main"
GITMODULES_FILE=".gitmodules"

# 1) Ensure our .gitmodules is in git's config
git submodule sync --recursive

# 2) If the folder doesn't exist, clone it directly from the URL in .gitmodules
if [[ ! -d "$SUBMODULE_PATH" ]]; then
  echo "Directory '$SUBMODULE_PATH' missing; cloning from .gitmodules URL…"
  SDK_URL=$(git config --file "$GITMODULES_FILE" --get "submodule.${SUBMODULE_PATH}.url")
  if [[ -z "$SDK_URL" ]]; then
    echo "Error: no URL found in $GITMODULES_FILE for submodule.$SUBMODULE_PATH.url" >&2
    exit 1
  fi
  git clone -b "$SUBMODULE_BRANCH" "$SDK_URL" "$SUBMODULE_PATH"
else
  # 3) If it exists, make sure it's initialized and up-to-date
  echo "Directory '$SUBMODULE_PATH' exists; ensuring it's a proper submodule…"
  git submodule update --init --recursive "$SUBMODULE_PATH"
fi

# 4) Inside the SDK: fetch and fast‑forward pull main
(
  cd "$SUBMODULE_PATH"

  # Stash uncommitted work, if any
  if [[ -n "$(git status --porcelain)" ]]; then
    echo "Stashing local changes in $SUBMODULE_PATH…"
    git stash push -u -m "pre-sdk-update-$(date '+%Y%m%d%H%M%S')"
  fi

  echo "Checking out and pulling latest '$SUBMODULE_BRANCH'…"
  git fetch origin
  git checkout "$SUBMODULE_BRANCH"
  git pull --ff-only origin "$SUBMODULE_BRANCH"
)

# 5) Stage & commit the submodule pointer bump
git add "$SUBMODULE_PATH"
git commit -m "Update ${SUBMODULE_PATH} submodule (branch ${SUBMODULE_BRANCH}) to latest: $(date '+%Y-%m-%d %H:%M:%S')"

echo "✔ '${SUBMODULE_PATH}' is now cloned/initialized and up to date on '${SUBMODULE_BRANCH}'."

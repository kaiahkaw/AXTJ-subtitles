#!/usr/bin/env bash
# Git workflow for transcript pipeline
# Usage: ./git_flow.sh <prefix> <title>
# Creates: branch, commits transcript files, pushes, opens PR
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PREFIX="$1"
TITLE="${2:-"transcript: ${PREFIX}"}"

if [ -z "$PREFIX" ]; then
    echo "Usage: $0 <prefix> [title]"
    exit 1
fi

BRANCH="transcript/${PREFIX}"
cd "$PROJECT_DIR"

# Check for modified knowledge_base.yaml (new corrections from cleanup)
KB_MODIFIED=0
if git diff --name-only | grep -q "scripts/knowledge_base.yaml"; then
    KB_MODIFIED=1
fi

# Ensure we're on master and up to date
git fetch origin master 2>/dev/null || true

# Create branch from latest master
git checkout master 2>/dev/null
git pull origin master 2>/dev/null || true
git checkout -b "$BRANCH"

# Add transcript files and knowledge base updates
git add "transcripts/${PREFIX}_"*.json "transcripts/${PREFIX}_"*.txt 2>/dev/null || true
if [ "$KB_MODIFIED" -eq 1 ]; then
    git add scripts/knowledge_base.yaml
fi

# Commit
if git diff --cached --quiet; then
    echo "⚠️  No transcript files to commit for ${PREFIX}"
    git checkout master
    git branch -D "$BRANCH"
    exit 0
fi

git commit -m "$TITLE"
echo "✅ Committed on branch: $BRANCH"

# Push
git push -u origin "$BRANCH" 2>&1
echo "✅ Pushed: origin/$BRANCH"

# Open PR (non-interactive)
gh pr create \
    --title "$TITLE" \
    --body "## 📝 $TITLE

**Auto-generated transcript**

- Branch: \`$BRANCH\`
- Files: transcripts/${PREFIX}_*.json, .txt
- Knowledge base updated: $([ "$KB_MODIFIED" -eq 1 ] && echo "Yes" || echo "No")

👉 Review and merge to master when satisfied.
After merge, the system will auto-learn from any corrections." \
    --base master \
    --head "$BRANCH" \
    2>&1 || echo "⚠️  PR creation may have failed (perhaps no changes?)"

echo "✅ PR created: transcript/${PREFIX}"

# Switch back to master
git checkout master
echo "🏁 Done - back on master"

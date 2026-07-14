#!/usr/bin/env bash
# Business-to-Spec installer — deploy bundled skills to ~/.hermes/skills/.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Use Hermes plugin directory directly (no extra symlinks needed)
SOURCE_DIR="${REPO_ROOT}"

# All b2s skills (dir names under skills/)
B2S_SKILLS=(
  business-to-spec
  b2s-cafe
  b2s-evidence-audit
  b2s-fdd-grade-spec
  b2s-field-validation
  b2s-local-service
  b2s-refresh-monitor
  b2s-restaurant
  b2s-retail
)

echo "==> Deploying bundled skills to ~/.hermes/skills/research/"
HERMES_SKILLS_DIR="${HOME}/.hermes/skills/research"
mkdir -p "${HERMES_SKILLS_DIR}"
for skill in "${B2S_SKILLS[@]}"; do
  if [[ -d "${SOURCE_DIR}/skills/${skill}" ]]; then
    rm -rf "${HERMES_SKILLS_DIR}/${skill}"
    cp -r "${SOURCE_DIR}/skills/${skill}" "${HERMES_SKILLS_DIR}/${skill}"
    echo "    ${skill}: deployed"
  else
    echo "    ${skill}: SKIPPED (not found in plugin skills/)"
  fi
done

# Deploy sync-skills helper
HERMES_B2S_SCRIPTS_DIR="${HOME}/.hermes/scripts/b2s"
mkdir -p "${HERMES_B2S_SCRIPTS_DIR}"
cp "${SOURCE_DIR}/scripts/sync-skills.sh" "${HERMES_B2S_SCRIPTS_DIR}/sync-skills.sh"
chmod +x "${HERMES_B2S_SCRIPTS_DIR}/sync-skills.sh"
echo "    sync-skills.sh: deployed to ${HERMES_B2S_SCRIPTS_DIR}/"

if command -v hermes >/dev/null 2>&1; then
  echo "==> Enabling Hermes plugin"
  hermes plugins enable business-to-spec 2>/dev/null || true
fi

echo ""
echo "Business-to-Spec plugin skills deployed successfully."
echo ""
echo "  Skills in:  ${HERMES_SKILLS_DIR}/"
echo ""
echo "To sync agent improvements back to the plugin repo:"
echo "  bash ${HERMES_B2S_SCRIPTS_DIR}/sync-skills.sh"
echo ""

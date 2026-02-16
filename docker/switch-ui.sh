#!/usr/bin/env bash
# switch-ui.sh - Switch between custom Chinese UI and original English UI
#
# Usage:
#   ./switch-ui.sh custom    # Switch to Chinese UI (中國醫藥大學數位切片資料庫)
#   ./switch-ui.sh original  # Switch to original English UI (Digital Slide Archive)
#   ./switch-ui.sh status    # Show current UI setting
#
# This script updates the DSA_PROVISION_YAML in the .env file and restarts
# the girder service to apply the new branding.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/.env"

CUSTOM_PROVISION="/opt/digital_slide_archive/devops/dsa/provision.yaml"
ORIGINAL_PROVISION="/opt/digital_slide_archive/devops/dsa/provision.original.yaml"

usage() {
    echo "Usage: $0 {custom|original|status}"
    echo ""
    echo "  custom    - Switch to Chinese UI (中國醫藥大學數位切片資料庫)"
    echo "  original  - Switch to original English UI (Digital Slide Archive)"
    echo "  status    - Show the current UI setting"
    exit 1
}

ensure_env_file() {
    if [ ! -f "${ENV_FILE}" ]; then
        echo "Error: .env file not found at ${ENV_FILE}"
        echo "Please copy .env.example to .env first:"
        echo "  cp .env.example .env"
        exit 1
    fi
}

get_current_ui() {
    if [ ! -f "${ENV_FILE}" ]; then
        echo "unknown (.env file not found)"
        return
    fi
    local current
    current=$(grep -E "^DSA_PROVISION_YAML=" "${ENV_FILE}" 2>/dev/null | tail -1 | cut -d= -f2-)
    if [ -z "${current}" ]; then
        echo "custom (default)"
    elif [ "${current}" = "${ORIGINAL_PROVISION}" ]; then
        echo "original (English - Digital Slide Archive)"
    else
        echo "custom (Chinese - 中國醫藥大學數位切片資料庫)"
    fi
}

set_provision() {
    local provision_path="$1"
    local ui_name="$2"

    ensure_env_file

    # Remove existing DSA_PROVISION_YAML line(s) and add the new one
    local tmp_file
    tmp_file=$(mktemp)
    grep -v "^DSA_PROVISION_YAML=" "${ENV_FILE}" > "${tmp_file}" || true
    echo "DSA_PROVISION_YAML=${provision_path}" >> "${tmp_file}"
    mv "${tmp_file}" "${ENV_FILE}"

    echo "Switched to ${ui_name} UI."
    echo "Provision file: ${provision_path}"
    echo ""
    echo "Restarting girder service to apply changes..."
    cd "${SCRIPT_DIR}"
    docker compose up -d --force-recreate girder
    echo ""
    echo "Done. The DSA interface will be available shortly at the configured port."
}

if [ $# -lt 1 ]; then
    usage
fi

case "$1" in
    custom)
        set_provision "${CUSTOM_PROVISION}" "custom Chinese (中國醫藥大學數位切片資料庫)"
        ;;
    original)
        set_provision "${ORIGINAL_PROVISION}" "original English (Digital Slide Archive)"
        ;;
    status)
        echo "Current UI: $(get_current_ui)"
        ;;
    *)
        usage
        ;;
esac

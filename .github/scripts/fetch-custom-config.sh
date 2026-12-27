#!/bin/bash
set -euo pipefail

# Fetch custom client configuration from the console API.
# Usage: fetch-custom-config.sh <backend-url> <build-token> <output-dir>
# Outputs:
#   <output-dir>/custom.txt          - signed custom.txt content
#   <output-dir>/public-key.txt      - base64 public key for sed replacement
#   <output-dir>/logos/              - downloaded logo files

BACKEND_URL="${1:?backend-url required}"
CONFIG_URL="${BACKEND_URL}/config"
BUILD_TOKEN="${2:?build-token required}"
OUTPUT_DIR="${3:?output-dir required}"

mkdir -p "${OUTPUT_DIR}/logos"

# Fetch build config (custom.txt, public key, logo list)
CONFIG_RESPONSE=$(curl -fsS --connect-timeout 20 --max-time 60 --retry 3 --retry-all-errors --retry-delay 4 -H "X-Build-Token: ${BUILD_TOKEN}" "${CONFIG_URL}")

# A per-build snapshot must never fall back to a different customer.
if printf '%s' "$CONFIG_RESPONSE" | python3 -c 'import json,sys; sys.exit(0 if json.load(sys.stdin).get("profileAssets") else 1)'; then
  touch "$OUTPUT_DIR/profile-assets"
fi

# Extract custom.txt content
CUSTOM_TXT=$(echo "${CONFIG_RESPONSE}" | python3 -c "import json,sys; sys.stdout.write(json.load(sys.stdin).get('customTxt',''))")
if [ -n "${CUSTOM_TXT}" ]; then
  echo -n "${CUSTOM_TXT}" > "${OUTPUT_DIR}/custom.txt"
  echo "custom.txt written (${#CUSTOM_TXT} bytes)"
else
  echo "No custom.txt content received"
fi

# Extract public key
PUBLIC_KEY=$(echo "${CONFIG_RESPONSE}" | python3 -c "import json,sys; sys.stdout.write(json.load(sys.stdin).get('publicKey',''))")
if [ -n "${PUBLIC_KEY}" ]; then
  echo -n "${PUBLIC_KEY}" > "${OUTPUT_DIR}/public-key.txt"
  echo "Public key: ${PUBLIC_KEY}"
else
  echo "No public key received"
fi

NEED_ICO=1
case "${GITHUB_WORKFLOW_REF:-}" in
  */workflows/android-*.yml@*|*/workflows/macos-*.yml@*) NEED_ICO=0 ;;
esac
# Extract logo list and download each logo
LOGOS=$(echo "${CONFIG_RESPONSE}" | python3 -c "import json,sys; logos=json.load(sys.stdin).get('logos',[]); sys.stdout.write(' '.join(logos))")
if [ -n "${LOGOS}" ]; then
  for LOGO in ${LOGOS}; do
    if [[ ! "$LOGO" =~ ^[a-zA-Z0-9_-]+[.](png|ico)$ ]]; then exit 1; fi
    if [[ "$NEED_ICO" = 0 && "$LOGO" = icon.ico ]]; then continue; fi
    LOGO_URL="${BACKEND_URL}/logo/${LOGO}"
    curl -fsS --connect-timeout 20 --max-time 60 --retry 3 --retry-all-errors --retry-delay 4 -H "X-Build-Token: ${BUILD_TOKEN}" -o "${OUTPUT_DIR}/logos/${LOGO}" "${LOGO_URL}"
    echo "Downloaded logo: ${LOGO}"
  done
else
  echo "No logos to download"
fi
if [ -f "$OUTPUT_DIR/profile-assets" ]; then
  for f in icon.ico icon.png logo.png logo_dark.png logo_light.png; do
    if [[ "$NEED_ICO" = 0 && "$f" = icon.ico ]]; then continue; fi
    test -s "$OUTPUT_DIR/logos/$f" || { echo "Missing profile image: $f" >&2; exit 1; }
  done
fi

printf '%s' "$CONFIG_RESPONSE" | python3 -c 'import json,sys;json.dump(json.load(sys.stdin).get("update"),sys.stdout)' > "$OUTPUT_DIR/update.json"

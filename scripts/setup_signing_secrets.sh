#!/usr/bin/env bash
set -euo pipefail

# Generates a random release keystore & passwords automatically and stores them
# in GitHub Encrypted Secrets so future locus-release-apk builds keep your
# Room database, voice memos, and Whisper model across updates without you
# having to pick or memorize any passwords.

if ! command -v keytool >/dev/null 2>&1; then
  echo "Error: keytool not found. Install JDK 17+ first." >&2
  exit 1
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "Error: GitHub CLI (gh) not found." >&2
  exit 1
fi

# In GitHub Codespaces, the pre-injected GITHUB_TOKEN cannot write Actions secrets (HTTP 403).
# Unsetting GH_TOKEN and GITHUB_TOKEN only for gh lets you authorize gh via browser once
# without disturbing Codespaces' built-in git push credentials.
GH_CMD=(gh)
if [ "${CODESPACES:-}" = "true" ]; then
  GH_CMD=(env -u GH_TOKEN -u GITHUB_TOKEN gh)
  if ! "${GH_CMD[@]}" auth status >/dev/null 2>&1; then
    echo "One-time GitHub authorization needed to save encrypted secrets from Codespaces..."
    "${GH_CMD[@]}" auth login --hostname github.com --git-protocol https --web
  fi
fi

ORIGIN_URL="$(git remote get-url origin)"
REPO_SLUG="$(python3 -c '
import re, sys
m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", sys.argv[1].strip())
if not m:
    sys.exit(1)
print(m.group(1))
' "$ORIGIN_URL")"

TMP_KS="$(mktemp /tmp/locus-release.XXXXXX.jks)"
trap 'rm -f "$TMP_KS"' EXIT

ALIAS="locus_key"
STORE_PASS="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
KEY_PASS="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"

keytool -genkeypair \
  -v \
  -keystore "$TMP_KS" \
  -alias "$ALIAS" \
  -keyalg RSA \
  -keysize 2048 \
  -validity 10000 \
  -storepass "$STORE_PASS" \
  -keypass "$KEY_PASS" \
  -dname "CN=Locus User, OU=Personal, O=Locus, L=Ithaca, ST=NY, C=US"

KS_B64="$(python3 -c 'import base64, sys; print(base64.b64encode(open(sys.argv[1], "rb").read()).decode("ascii"))' "$TMP_KS")"

echo "Saving encrypted signing secrets to $REPO_SLUG..."
"${GH_CMD[@]}" secret set LOCUS_KEYSTORE_BASE64 --app actions --repo "$REPO_SLUG" --body "$KS_B64"
"${GH_CMD[@]}" secret set LOCUS_KEYSTORE_PASSWORD --app actions --repo "$REPO_SLUG" --body "$STORE_PASS"
"${GH_CMD[@]}" secret set LOCUS_KEY_ALIAS --app actions --repo "$REPO_SLUG" --body "$ALIAS"
"${GH_CMD[@]}" secret set LOCUS_KEY_PASSWORD --app actions --repo "$REPO_SLUG" --body "$KEY_PASS"

echo "Done! Permanent signing secrets are configured for $REPO_SLUG."
echo "Next: push to main (or re-run 'Build Locus APK' in GitHub Actions) and install locus-release-apk."

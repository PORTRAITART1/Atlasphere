#!/usr/bin/env bash
# Compare the current frontend build with the version served by a published domain.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DOMAIN="${1:-https://atlasphere.pub.atoms.world}"
DIST_DIR="${DIST_DIR:-$PROJECT_ROOT/app/frontend/dist}"
DOMAIN="${DOMAIN%/}"

fail() {
  printf '❌ DÉSYNCHRONISATION: %s\n' "$1" >&2
  exit 1
}

command -v curl >/dev/null 2>&1 || fail "curl est requis."
command -v sha256sum >/dev/null 2>&1 || fail "sha256sum est requis."

[[ -s "$DIST_DIR/index.html" ]] || fail "build courant absent ($DIST_DIR/index.html). Lancez pnpm --dir app/frontend run build."
[[ -s "$DIST_DIR/sw.js" ]] || fail "service worker courant absent ($DIST_DIR/sw.js)."

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

curl -fsSL -A 'Mozilla/5.0 Atlasphere deployment verifier' \
  -H 'Cache-Control: no-cache' \
  "$DOMAIN/?deployment-check=$(date +%s)" -o "$TMP_DIR/public-index.html" \
  || fail "impossible de télécharger $DOMAIN/."

curl -fsSL -A 'Mozilla/5.0 Atlasphere deployment verifier' \
  -H 'Cache-Control: no-cache' \
  "$DOMAIN/sw.js?deployment-check=$(date +%s)" -o "$TMP_DIR/public-sw.js" \
  || fail "impossible de télécharger $DOMAIN/sw.js."

extract_entry_bundle() {
  grep -oE 'assets/index-[A-Za-z0-9_-]+\.js' "$1" | head -n 1 || true
}

LOCAL_BUNDLE="$(extract_entry_bundle "$DIST_DIR/index.html")"
PUBLIC_BUNDLE="$(extract_entry_bundle "$TMP_DIR/public-index.html")"
[[ -n "$LOCAL_BUNDLE" ]] || fail "bundle d’entrée introuvable dans le build courant."
[[ -n "$PUBLIC_BUNDLE" ]] || fail "bundle d’entrée introuvable sur le domaine publié."

LOCAL_SW_SHA="$(sha256sum "$DIST_DIR/sw.js" | awk '{print $1}')"
PUBLIC_SW_SHA="$(sha256sum "$TMP_DIR/public-sw.js" | awk '{print $1}')"

printf 'Domaine             : %s\n' "$DOMAIN"
printf 'Bundle courant      : %s\n' "$LOCAL_BUNDLE"
printf 'Bundle publié       : %s\n' "$PUBLIC_BUNDLE"
printf 'Service worker local: %s\n' "$LOCAL_SW_SHA"
printf 'Service worker publié: %s\n' "$PUBLIC_SW_SHA"

MISMATCHES=()
[[ "$LOCAL_BUNDLE" == "$PUBLIC_BUNDLE" ]] \
  || MISMATCHES+=("bundle publié obsolète ($PUBLIC_BUNDLE au lieu de $LOCAL_BUNDLE)")
[[ "$LOCAL_SW_SHA" == "$PUBLIC_SW_SHA" ]] \
  || MISMATCHES+=("service worker publié différent du build courant")

if (( ${#MISMATCHES[@]} > 0 )); then
  printf '\n❌ VERSION DÉSYNCHRONISÉE DÉTECTÉE\n' >&2
  for mismatch in "${MISMATCHES[@]}"; do
    printf '  - %s\n' "$mismatch" >&2
  done
  printf 'Action requise: forcer le redéploiement du build courant et purger le cache CDN/service worker.\n' >&2
  exit 1
fi

printf '\n✅ VERSION SYNCHRONISÉE: le bundle et le service worker publiés correspondent au build courant.\n'

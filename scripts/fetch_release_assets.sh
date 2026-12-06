#!/usr/bin/env bash
# Fetch large data assets from GitHub Releases and unpack them into ./data and ./results.
#
# Usage:
#   bash scripts/fetch_release_assets.sh              # all assets
#   bash scripts/fetch_release_assets.sh core         # core assets only (no bp3 / hfc)
#   bash scripts/fetch_release_assets.sh bp3          # only the BepiPred residue cache
#   bash scripts/fetch_release_assets.sh hfc          # only the HFC embeddings
#
# Requires: gh (authenticated) or curl. If gh is unavailable, set GH_TOKEN and install gh.
set -euo pipefail

REPO="${REPO:-SHENTongfei/EpiCENSUS-revision}"
TAG="${TAG:-v1.0-revision}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$ROOT/.assets_tmp"
mkdir -p "$TMP"

MODE="${1:-all}"

ASSETS_CORE=(
  "embeddings-peds.tar"
  "embeddings-vrc2.tar"
  "embeddings-myimm.tar"
  "embeddings-vrc.tar"
  "interp-shap.tar"
  "raw-large.tar"
)
ASSETS_EXTRA=(
  "embeddings-extra.tar"
  "baselines-repo.tar"
)

download() {
  local name="$1"
  echo "==> $name"
  gh release download "$TAG" --repo "$REPO" --pattern "$name" --dir "$TMP" --clobber
}

unpack() {
  local name="$1"
  echo "    unpack $name"
  tar -xf "$TMP/$name" -C "$ROOT"
}

# Download all parts matching a prefix, concatenate, unpack.
fetch_parts() {
  local prefix="$1"      # e.g. bp3-residue.tar.part-
  local outfile="$2"     # e.g. bp3-residue.tar
  local pdir="$TMP/${prefix%%.*}_parts"
  mkdir -p "$pdir"
  echo "==> $prefix* (split asset)"
  mapfile -t PARTS < <(gh release view "$TAG" --repo "$REPO" --json assets \
    --jq '.assets[].name' | grep "^${prefix}" | sort)
  if [ ${#PARTS[@]} -eq 0 ]; then
    echo "    no parts found for $prefix" >&2
    return 1
  fi
  for p in "${PARTS[@]}"; do
    gh release download "$TAG" --repo "$REPO" --pattern "$p" --dir "$pdir" --clobber
  done
  cat "$pdir"/${prefix}* > "$TMP/$outfile"
  tar -xf "$TMP/$outfile" -C "$ROOT"
  echo "    reassembled and unpacked $outfile"
}

case "$MODE" in
  all)
    for a in "${ASSETS_CORE[@]}" "${ASSETS_EXTRA[@]}"; do download "$a"; done
    do_bp3=1; do_hfc=1 ;;
  core)
    for a in "${ASSETS_CORE[@]}" "${ASSETS_EXTRA[@]}"; do download "$a"; done
    do_bp3=0; do_hfc=0 ;;
  bp3)
    do_bp3=1; do_hfc=0 ;;
  hfc)
    do_bp3=0; do_hfc=1 ;;
  *)
    echo "unknown mode: $MODE (use all|core|bp3|hfc)" >&2; exit 1 ;;
esac

if [ "${do_hfc:-0}" = "1" ]; then
  fetch_parts "embeddings-hfc.tar.part-" "embeddings-hfc.tar" || true
fi
if [ "${do_bp3:-0}" = "1" ]; then
  fetch_parts "bp3-residue.tar.part-" "bp3-residue.tar" || true
fi

for a in "${ASSETS_CORE[@]:-}"; do
  [ -f "$TMP/$a" ] && unpack "$a"
done
for a in "${ASSETS_EXTRA[@]:-}"; do
  [ -f "$TMP/$a" ] && unpack "$a"
done

echo
echo "Done. Verifying checksums..."
python "$ROOT/scripts/verify_checksums.py" --manifest "$ROOT/docs/checksums_release.txt" --optional || \
  echo "WARNING: checksum manifest missing or verification failed."

#!/usr/bin/env bash
# Fetch large data assets from GitHub Releases and unpack them into ./data and ./results.
#
# Usage:
#   bash scripts/fetch_release_assets.sh              # all assets
#   bash scripts/fetch_release_assets.sh core         # core assets only (no bp3 / hfc)
#   bash scripts/fetch_release_assets.sh bp3          # only the BepiPred cache
#
# Requires: gh (authenticated) or curl. If gh is unavailable, set GH_TOKEN.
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
  "embeddings-hfc.tar"
  "embeddings-extra.tar"
  "baselines-repo.tar"
)

download() {
  local name="$1"
  echo "==> $name"
  if command -v gh >/dev/null 2>&1; then
    gh release download "$TAG" --repo "$REPO" --pattern "$name" --dir "$TMP" --clobber
  else
    curl -fL --retry 3 -o "$TMP/$name" \
      "https://github.com/$REPO/releases/download/$TAG/$name"
  fi
}

unpack() {
  local name="$1"
  local target="$2"
  echo "    unpack -> $target"
  tar -xf "$TMP/$name" -C "$target"
}

case "$MODE" in
  all)
    for a in "${ASSETS_CORE[@]}" "${ASSETS_EXTRA[@]}"; do download "$a"; done
    download_bp3=1
    ;;
  core)
    for a in "${ASSETS_CORE[@]}"; do download "$a"; done
    download_bp3=0
    ;;
  bp3)
    download_bp3=1
    ;;
  *)
    echo "unknown mode: $MODE (use all|core|bp3)" >&2; exit 1
    ;;
esac

# ---- BepiPred residue cache: split parts ----
if [ "${download_bp3:-0}" = "1" ]; then
  echo "==> bp3 residue cache (split parts)"
  mkdir -p "$TMP/bp3_parts"
  # list parts dynamically from the release
  if command -v gh >/dev/null 2>&1; then
    mapfile -t PARTS < <(gh release view "$TAG" --repo "$REPO" --json assets \
      --jq '.assets[].name' | grep '^bp3-residue\.tar\.part-' | sort)
  else
    echo "    gh not found; cannot enumerate parts. Download parts manually." >&2
    PARTS=()
  fi
  if [ ${#PARTS[@]} -gt 0 ]; then
    for p in "${PARTS[@]}"; do
      gh release download "$TAG" --repo "$REPO" --pattern "$p" --dir "$TMP/bp3_parts" --clobber
    done
    cat "$TMP"/bp3_parts/bp3-residue.tar.part-* > "$TMP/bp3-residue.tar"
    tar -xf "$TMP/bp3-residue.tar" -C "$ROOT"
    echo "    bp3 restored to data/bp3_residue/"
  fi
fi

# ---- unpack core / extra ----
for a in "${ASSETS_CORE[@]:-}"; do
  [ -f "$TMP/$a" ] && unpack "$a" "$ROOT"
done
for a in "${ASSETS_EXTRA[@]:-}"; do
  [ -f "$TMP/$a" ] && unpack "$a" "$ROOT"
done

echo
echo "Done. Verifying checksums..."
python "$ROOT/scripts/verify_checksums.py" --manifest "$ROOT/docs/checksums_release.txt" || \
  echo "WARNING: checksum manifest missing or verification failed."

#!/usr/bin/env bash
# Build Hangi Mono into dist/.
#
#   ./build.sh               full build: TTF, WOFF2, Nerd Font, zips, specimen
#   SKIP_NERD=1 ./build.sh   skip the Nerd Font step (no fontforge needed)
#
# Needs git, Node.js 20+, Python 3, ttfautohint, and fontforge for the Nerd Font.
# On macOS: brew install ttfautohint fontforge
set -euo pipefail
cd "$(dirname "$0")"

ROOT=$PWD
PLAN=HangiMono
IOSEVKA_VERSION=v34.9.2
NERD_FONTS_VERSION=v3.4.0
CACHE=$ROOT/.cache
IOSEVKA=$CACHE/iosevka-$IOSEVKA_VERSION
PATCHER=$CACHE/font-patcher-$NERD_FONTS_VERSION
VENV=$CACHE/venv
DIST=$ROOT/dist
# HANGI_VERSION overrides the version in build-plans.toml; the release workflow sets it.
VERSION=${HANGI_VERSION:-$(sed -n 's/^version = "\(.*\)"/\1/p' build-plans.toml)}

need() { command -v "$1" >/dev/null || { echo "build.sh: $1 not found. $2" >&2; exit 1; }; }
need git ""
need node "Install Node.js 20 or newer."
need python3 ""
need ttfautohint "Run: brew install ttfautohint"
[ "${SKIP_NERD:-0}" = 1 ] || need fontforge "Run: brew install fontforge, or set SKIP_NERD=1."

echo "==> Iosevka $IOSEVKA_VERSION"
if [ ! -d "$IOSEVKA/node_modules" ]; then
  rm -rf "$IOSEVKA"
  git clone --quiet --depth 1 --branch "$IOSEVKA_VERSION" https://github.com/be5invis/Iosevka.git "$IOSEVKA"
  (cd "$IOSEVKA" && npm ci --no-audit --no-fund --loglevel=error)
fi
sed "s/^version = \".*\"/version = \"$VERSION\"/" build-plans.toml > "$IOSEVKA/private-build-plans.toml"
(cd "$IOSEVKA" && npm run build --silent -- "ttf-unhinted::$PLAN")

if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install --quiet --disable-pip-version-check -r requirements.txt
fi
PY="$VENV/bin/python"

echo "==> Brush italic, hint, WOFF2"
rm -rf "$DIST"
mkdir -p "$DIST/ttf-unhinted" "$DIST/ttf" "$DIST/woff2"
for src in "$IOSEVKA/dist/$PLAN/TTF-Unhinted/"*.ttf; do
  name=$(basename "$src" .ttf)
  case "$name" in
    *Italic) "$PY" scripts/brush.py "$src" "$DIST/ttf-unhinted/$name.ttf" ;;
    *) cp "$src" "$DIST/ttf-unhinted/$name.ttf" ;;   # upright stays plain, for legibility
  esac
  controls="$IOSEVKA/build/TTF/$PLAN/$name.ttfa.txt"
  if [ -s "$controls" ]; then
    ttfautohint -m "$controls" "$DIST/ttf-unhinted/$name.ttf" "$DIST/ttf/$name.ttf"
  else
    ttfautohint "$DIST/ttf-unhinted/$name.ttf" "$DIST/ttf/$name.ttf"
  fi
done
"$PY" scripts/fix_flags.py "$DIST/ttf/"*.ttf "$DIST/ttf-unhinted/"*.ttf
for f in "$DIST/ttf/"*.ttf; do
  "$PY" -m fontTools.ttLib.woff2 compress -o "$DIST/woff2/$(basename "$f" .ttf).woff2" "$f"
done

if [ "${SKIP_NERD:-0}" != 1 ]; then
  echo "==> Nerd Font $NERD_FONTS_VERSION"
  if [ ! -f "$PATCHER/font-patcher" ]; then
    mkdir -p "$PATCHER"
    curl -fsSL -o "$PATCHER.zip" "https://github.com/ryanoasis/nerd-fonts/releases/download/$NERD_FONTS_VERSION/FontPatcher.zip"
    unzip -q -o "$PATCHER.zip" -d "$PATCHER"
  fi
  mkdir -p "$DIST/nerd-font"
  for f in "$DIST/ttf/"*.ttf; do
    # fontforge prints hundreds of harmless glyph-name warnings; keep them in a log
    fontforge -quiet -script "$PATCHER/font-patcher" --complete --quiet --no-progressbars \
      --outputdir "$DIST/nerd-font" "$f" >"$CACHE/nerd-font.log" 2>&1 \
      || { cat "$CACHE/nerd-font.log" >&2; exit 1; }
  done
fi

echo "==> Specimen and zips"
"$PY" scripts/specimen.py "$DIST" "$IOSEVKA/dist/$PLAN/TTF-Unhinted"
for kind in ttf woff2 nerd-font; do
  [ -d "$DIST/$kind" ] || continue
  (cd "$DIST" && cp ../OFL.txt "$kind/" && zip -qr "$PLAN-$kind-$VERSION.zip" "$kind")
done
ls -1 "$DIST"

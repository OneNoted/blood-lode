#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=../engine/report/assets.blood
constant() {
  printf '\npub const %s: str = r###"' "$1"
  shift
  cat "$@"
  printf '"###\n'
}
{
  echo 'namespace report'
  constant PAGE page.html
  constant STYLE style.css
  constant SCRIPT base.js strata.js history.js code.js app.js
} > "$out"

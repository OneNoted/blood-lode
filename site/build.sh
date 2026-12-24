#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
out=build/site
base=https://onenoted.github.io/blood-lode
rm -rf "$out"
mkdir -p "$out/reader"
umask 022

[ -d build/hearth.git ] ||
    git clone -q --bare --single-branch --branch v0.10.0 https://github.com/OneNoted/blood-hearth build/hearth.git

blood build -o build/lode
blood build wasm --target wasm32-unknown-unknown --emit cdylib --opt z -o "$out/lode.wasm"

cp site/*.js site/*.css site/*.woff2 site/*.svg site/*.png site/*.webp site/sitemap.xml web/lode.js "$out"
reader=$(cat ui/base.js ui/strata.js ui/history.js ui/code.js ui/app.js | openssl dgst -sha256 -binary | base64)
sed "s|{{reader}}|$reader|" site/index.html > "$out/index.html"
{ cat ui/strata.js; echo 'export { NOTHING_YET, newestVersion, strataBetween, strataOf }'; } > "$out/strata.js"

build/lode -C build/hearth.git explore v0.10.0 --title Hearth --path src/main.blood --json -o "$out/hearth.json"
title='Hearth: 96 commits of a Git repository, read with Lode'
about='The whole Git history of a WebAssembly debugger on one page: 10 releases, every commit, change and file, the commit behind each line, and a search.'
build/lode -C build/hearth.git explore v0.10.0 --title Hearth -o - |
    awk -v title="$title" -v about="$about" -v base="$base" '
    /^<title>/ && !done {
        done = 1
        print "<title>" title "</title>"
        print "<meta name=\"description\" content=\"" about "\">"
        print "<link rel=\"canonical\" href=\"" base "/reader/\">"
        print "<meta name=\"theme-color\" content=\"#ffffff\">"
        print "<meta property=\"og:type\" content=\"website\">"
        print "<meta property=\"og:site_name\" content=\"Lode\">"
        print "<meta property=\"og:title\" content=\"" title "\">"
        print "<meta property=\"og:description\" content=\"" about "\">"
        print "<meta property=\"og:url\" content=\"" base "/reader/\">"
        print "<meta property=\"og:image\" content=\"" base "/card.png\">"
        print "<meta property=\"og:image:width\" content=\"1200\">"
        print "<meta property=\"og:image:height\" content=\"630\">"
        print "<meta property=\"og:image:alt\" content=\"Coloured layers of a file growing from left to right and spreading into its lines of code\">"
        print "<meta name=\"twitter:card\" content=\"summary_large_image\">"
        print "<link rel=\"icon\" href=\"../mark.svg\" type=\"image/svg+xml\">"
        print "<link rel=\"apple-touch-icon\" href=\"../touch.png\">"
        print "<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"WebPage\",\"name\":\"" title "\",\"url\":\"" base "/reader/\",\"about\":{\"@id\":\"" base "/#program\"}}</script>"
        next
    }
    /^<div class="brand">/ { sub(/<div/, "<a href=\"../\" title=\"About Lode\" style=\"color: inherit; text-decoration: none\""); brand = 1 }
    brand && /^<\/div>/ { print "</a>"; brand = 0; next }
    { sub(/img-src data:;/, "img-src data: \x27self\x27;"); print }
    ' > "$out/reader/index.html"
chmod -R u=rwX,go=rX "$out"

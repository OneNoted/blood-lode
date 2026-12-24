# Lode

[![CI](https://github.com/OneNoted/blood-lode/actions/workflows/ci.yml/badge.svg)](https://github.com/OneNoted/blood-lode/actions/workflows/ci.yml)

Lode is a Git history viewer for the browser and the terminal. It shows how a file grew, which commit wrote each line, and saves a whole repository as one HTML page to read offline. It does not need Git.

[**Try it on your own repository**](https://onenoted.github.io/blood-lode/) · [Guides](docs) · [Downloads](https://github.com/OneNoted/blood-lode/releases/latest)

[![The 18 versions of a source file as coloured layers, one colour for each commit. They grow from left to right and spread into the lines of the newest version](docs/lode.webp)](https://onenoted.github.io/blood-lode/)

## What you can do with it

- **Watch a file grow.** [Open the page](https://onenoted.github.io/blood-lode/), choose the folder of a project and drag through its history. The repository is not uploaded.
- **Take a history with you.** `lode explore` writes [one HTML page](https://onenoted.github.io/blood-lode/reader/) with releases, commits, changes and the source of each release. See [The history as one page](docs/pages.md).
- **Find the commit behind a line,** through renames: `lode blame src/gauge.blood -L 3,5`
- **Find a text that is gone:** `lode pickaxe 'value*24' --lines` lists every commit that added or removed it.
- **Ask when a change was released:** `lode trace daily-chart` names the merge and the first tag that has a branch.
- **Compare branches:** `lode review main topic` makes a page for two of them.

## Install

**In the browser:** open <https://onenoted.github.io/blood-lode/>.

**As a program:** download it from the [latest release](https://github.com/OneNoted/blood-lode/releases/latest) for Linux (`lode-linux-x86_64.tar.gz`, `lode-linux-arm64.tar.gz`) or macOS (`lode-macos-arm64.tar.gz`), and unpack it. It is a single file.

**From source:** install [Blood](https://blood-lang.org), which needs Clang 16 or newer.

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/OneNoted/blood-lode
cd blood-lode
blood pkg update
mkdir -p build
blood build -o build/lode
export PATH="$PWD/build:$PATH"
```

## A first session

Three small repositories come with Lode. This is the station:

```
$ lode -C examples/station.git graph
◆    5746e48db08c  v2 main      Merge measurements
├─╮
│ ●  8a3f878bd358  field/notes  Add sample readings
● │  36afcc3e4ae5  v1           Read two millimeters
╰─┤
  ●  5db01ecf0751  start        Start a station
```

The rain gauge was renamed twice. Its older lines still carry the name of the file they were written in:

```
$ lode -C examples/rainfall.git blame src/gauge.blood -L 3,8
f23f03ff  3  3  station.blood    fn wet(tenths: u64) -> bool {
1c211563  4  4  src/gauge.blood      tenths >= 5
f23f03ff  5  5  station.blood    }
f23f03ff  6  6  station.blood
f23f03ff  7  7  station.blood    fn depth(tenths: u64) -> u64 {
a79dd25f  8  8  src/gauge.blood      (tenths+5)/10
```

And this makes a page of the third, a rain journal:

```
$ lode -C examples/cloudbank.git explore
Wrote cloudbank-history.html: 8 of 8 releases, 26 of 26 commits, 168 KB
```

In a project of your own, `lode explore` is enough. A terminal gets short names and dates, a pipe gets full ones between tabs. [Which command answers what](docs/questions.md) goes through all 26 commands.

## How it works

| Folder | What is in it |
|---|---|
| [engine](engine) | The library: `repo` reads objects, `tree` compares folders, `lines` compares texts, `history` walks commits, `report` builds the page |
| [cli](cli) | The program. Its commands are types, so `cli` writes the parser and the help |
| [wasm](wasm), [web](web) | The same engine for the browser, and 50 lines of JavaScript that call it |
| [ui](ui) | The page that `lode explore` writes |
| [site](site) | The project page |

If you came to read [Blood](https://blood-lang.org), start with [revision.blood](engine/repo/revision.blood), where a name such as `v2^2~1:src` becomes steps, then [follow.blood](engine/history/follow.blood). Steps, changes and sides are enums, and a wrong name fails with a `Fault` that carries what the message needs. A function that reads files says so in its signature, and its caller decides what the files are. The program gives it the disk, the tests and the browser a file system in memory, and the engine does not know the difference.

Blood's own `git` package reads packs and references. Lode hashes each object again before it believes it, and does the rest: names, renames, blame, releases, search and pages.

`mise run test` runs the tests, `mise run oracle` compares 2,207 answers with Git, and `mise run site` builds the page into `build/site`.

## Limits

- Lode only reads. It has no commands that change a repository.
- `blame` differs from Git on about 2 of 100 lines, mostly repeated ones. [Compared with Git](docs/git.md) lists all differences.
- Pages hold the newest 12 releases and 2,000 commits unless you ask for more, and at most 16 MB of source. Large projects make pages of 30 MB.
- Reftables, split and sparse indexes and file names that are not UTF-8 are refused.
- Declarations are found in Blood source only.
- Blood is pre-alpha, and Lode is as young.

## More

- [Changelog](CHANGELOG.md)
- [Lantern](https://github.com/OneNoted/blood-lantern) searches a folder as it is today, Lode what it used to be.
- [Hearth](https://github.com/OneNoted/blood-hearth) steps through WebAssembly. Its command line is the file in the picture.
- [All projects of this collection](https://github.com/OneNoted/blood-transfusions-boogaloo)

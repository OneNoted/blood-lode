# Lode

An offline Git history reader written in Blood. Explore releases, follow changes and inspect the objects behind a project.

## Build

Lode needs [Blood](https://github.com/anomalyco/blood) and nothing else.

```sh
blood pkg update
mkdir -p build
blood build -o build/lode
```

## Explore offline

```sh
build/lode -C examples/cloudbank.git explore
```

Open `cloudbank-history.html` in your browser. The example follows eight versions of a Blood rain journal. Read the release notes in the Notes tab, then follow a change from the explanation to its code.

| Question | Where to look |
| --- | --- |
| What changed in the chart? | Choose Split under Changes and follow a line number into either version. |
| Where did the width change? | Press / and search for `~-value*24` to find removed formulas. |
| Which release first included a side branch? | Open a commit's Details, or run `build/lode -C examples/cloudbank.git trace daily-chart`. |
| How did a function signature evolve? | Open Symbols, or search for `@bar` in the selected tree. |

Inside your own repository, `lode explore` writes the page for it. `lode review main topic` compares two branches the same way, and `lode changelog` writes the releases as Markdown. Each page holds source code, also lines that were removed long ago: look through it before you share it. `--redact` hides lines with mail addresses and paths in home folders.

## Read a history

```sh
build/lode -C examples/station.git graph
build/lode -C examples/station.git diff v1 v2
build/lode -C examples/rainfall.git follow src/gauge.blood
build/lode -C examples/rainfall.git blame src/gauge.blood -L 3,8
```

## Commands

Lode reads the repository around the current folder, or the one named with `-C PATH`. `lode COMMAND --help` lists all options.

| Command | Result |
| --- | --- |
| `explore [REV] [-n N] [--path PATH] [--json] [-o FILE]` | The history as one HTML page, or its data as JSON |
| `review LEFT RIGHT [--merge-base] [--json] [-o FILE]` | Two branches as one HTML page |
| `changelog [REV] [-n N] [-o FILE]` | Releases, notes and versions as Markdown |
| `log [REV] [-n N]` | First-parent commits: ID, time in Unix seconds, subject |
| `walk [REV\|RANGE] [--all] [-n N]` | Every commit with its parents, children first |
| `graph [REV\|RANGE] [--all] [-n N]` | The same commits as a drawing |
| `releases [REV]` | Tagged commits on the first-parent line, their base, time, commit count and names |
| `trace COMMIT [TIP] [--json]` | How a commit got into its first release |
| `contains COMMIT [--tags\|--branches] [--first-parent]` | References that contain a commit |
| `describe [REV] [--tags] [--long] [--always] [--exact-match] [--abbrev N]` | The nearest tag, the distance and a short ID |
| `count LEFT RIGHT` | How many commits only one side has |
| `bases LEFT RIGHT` | Best common ancestors |
| `diff OLD NEW [PATH] [-f patch\|words\|stats\|names\|raw\|symbols]` | Changes between two versions |
| `follow PATH [REV]` | Commits that changed a file, through renames |
| `blame PATH [REV] [-L FIRST,LAST]` | The commit, the original line and the original path of each line |
| `grep TEXT [REV] [-i] [-w] [-c\|-l] [--path PATH]` | Matching lines, counts or files |
| `pickaxe TEXT [REV\|RANGE] [--all] [--lines] [--commits]` | Commits that add or remove a text |
| `symbols [REV] [PATH]` | Declarations in Blood source files |
| `tree [REV] [-r] [-z]` | Files and folders |
| `cat OBJECT`, `info OBJECT`, `rev OBJECT` | Content, type and size, full ID |
| `refs`, `tags [--annotated]` | References, and tags with their notes |
| `index [--flags] [--unmerged] [-z]` | Files in the index |
| `staged [REV] [-f FORMAT]` | Changes between a version and the index |

`REV` is a branch, a tag, an ID or its first digits, followed by steps such as `~2`, `^2` or `^{tree}`. `REV:PATH` names a file, `:PATH` the file in the index and `:2:PATH` one side of a merge conflict.

## Scope

Lode never runs Git, checks out a path, runs hooks or writes to a repository. It reads loose and packed objects through Blood's `git` package and compares every object with its name before it believes it. Split and sparse indexes, reftables and file names that are not UTF-8 are refused. `python3 tests/oracle/git.py PATH...` compares Lode with Git on repositories of your choice.

# Lode

An offline Git history reader written in Blood. Explore releases, follow changes and inspect the objects behind a project.

## Build

Install [mise](https://mise.jdx.dev/) and review [mise.toml](mise.toml). Mise builds the pinned [Transfusion](https://github.com/AfkaraLP/transfusion) interpreter once and shares it between projects.

```sh
mise trust
mise install
mise run test
mise run run -- --help
```

## Explore offline

```sh
mise run gallery
```

Open `build/cloudbank.html` in your browser. The example follows eight executable versions of a Blood rain journal. Create the fixture just once. Read [the release notes](docs/releases/v0.12.0.md) in the Notes tab, then follow a change from the original explanation to its code.

| Question | Where to look |
| --- | --- |
| What changed in the chart? | Choose [Split](docs/releases/v0.13.0.md) under Changes and follow a line number into either version. |
| Where did the width change? | Press / and search for [`~-value*24`](docs/releases/v0.15.0.md) to find removed formulas. |
| Which release first included a side branch? | Open a commit’s Details or [trace](docs/releases/v0.14.0.md) it with `mise run run -- trace build/cloudbank daily-chart`. |
| How did a function signature evolve? | Open [Symbols](docs/releases/v0.9.0.md) or search for `@bar` in the selected tree. |

### Create your own report

```sh
mise run explore -- build/cloudbank HEAD 8 Cloudbank > build/cloudbank.html
mise run review -- build/cloudbank v0.6.0 v0.8.0 Cloudbank > build/review.html
mise run run -- changelog build/cloudbank HEAD 3 Cloudbank > build/changes.md
```

Substitute a trusted public repository for `build/cloudbank` and choose your own title. The [release explorer](docs/releases/v0.7.0.md) and [branch review](docs/releases/v0.10.0.md) are standalone HTML files. Review each export before sharing, including historical source and removed lines.

### Follow a rename

```sh
mise run rainfall
mise run explore -- build/rainfall HEAD 4 Rainfall > build/rainfall.html
```

Open `build/rainfall.html`. In Source, choose `src/gauge.blood`, select Blame and follow the commit on line 8. [File history](docs/releases/v0.8.0.md) follows exact moves and likely edited renames.

**Limit a report to one path.** Add `--path src/chart.blood` to the Cloudbank export. The [path guide](docs/releases/v0.16.0.md) explains how activity and graph navigation work when only some commits touch that file.

## Walk a small history

```sh
mise run demo
mise run run -- refs build/station
mise run run -- log build/station
mise run run -- tree build/station v2 -r
mise run run -- info build/station v1
mise run run -- cat build/station v1:src/rain.blood
```

The demo creates a disposable repository with four commits, two annotated releases, a merge, nested paths and a mix of loose and packed references. Reuse it across commands. Its working directory is empty. All the files shown by Lode come from committed trees.

## Trace both sides of a merge

```sh
mise run run -- walk build/station v1..v2
mise run run -- count build/station v1 field/notes
mise run run -- bases build/station v1 field/notes
mise run run -- rev build/station 'v2^2~1'
```

The [revision guide](docs/releases/v0.3.0.md) covers parent selection, range filtering and graph limits. Run `mise run test-graph` to check the results against Git.

## Compare releases

```sh
mise run run -- changes build/station v1 v2
mise run run -- stats build/station v1 v2
mise run run -- diff build/station v1 v2 "daily notes"
```

[Snapshot comparison](docs/releases/v0.4.0.md) covers exact renames, raw names, binary summaries and text limits. Run `mise run test-diff` for Git patch round trips in disposable repositories.

## Follow a file

```sh
mise run run -- follow build/rainfall HEAD src/gauge.blood
mise run run -- blame build/rainfall HEAD src/gauge.blood 3 8
mise run run -- diff build/rainfall v2 v3 --similar
```

[Rainfall](docs/releases/v0.5.0.md) follows one instrument across versions, including an edited rename. Run `mise run test-lineage` for direct comparison with Git.

## Package a release history

```sh
mise run run -- releases build/rainfall
mise run run -- catalog build/rainfall HEAD 4 Rainfall > build/rainfall.json
```

[The release catalog](docs/releases/v0.6.0.md) contains source snapshots and replayable edits, including historical file versions. Use public inputs and review before sharing. Run `mise run test-catalog` to validate release membership and content against Git.

## Inspect the staging index

```sh
mise run workbench
mise run run -- staged build/workbench --patch
mise run run -- index build/workbench --flags
mise run run -- stage-cat build/workbench README
```

The [staging guide](docs/releases/v0.11.0.md) covers conflict stages and linked worktrees. Run `mise run test-staging` for checks against Git. These commands can expose uncommitted content. HTML reports continue to use committed snapshots.

## Commands

Use `mise run run -- COMMAND ...` or `mise exec -- transfusion run -- COMMAND ...`. REPO can point at the root of a normal checkout, a standalone Git directory or a bare repository. REV can be HEAD, a local or remote branch, a tag, a fully qualified ref or a full hexadecimal object ID. Qualify ambiguous names such as `refs/tags/start`.

| Command | Result |
| --- | --- |
| `packs REPO [objects]` | Pack identifiers, object counts and file sizes. Add objects for offsets, stored lengths and decimal CRC32 values |
| `refs REPO` | Sorted object names and references, including HEAD when it exists |
| `tags REPO [--annotated]` | Peeled target ID and type, tag kind, outer timestamp and subject |
| `describe REPO [REV] [--tags] [--first-parent] [--long] [--always] [--exact-match] [--abbrev=N]` | Nearest eligible tag, commit distance and unique suffix |
| `contains REPO REV [--tags\|--branches] [--first-parent]` | Sorted full refs containing a commit |
| `trace REPO REV [TIP] [--json]` | Earliest integration, release and ancestry expression |
| `rev REPO REV[:PATH]` | Resolve a ref, ancestry expression, full name, unique prefix or path to a full ID |
| `graph REPO [REV [COUNT]]` | Labeled Unicode graph over the same revisions and ranges as walk |
| `review REPO LEFT RIGHT [TITLE] [--merge-base] [--json] [--path PATH]` | Offline comparison of two snapshots and their unique commits |
| `walk REPO [REV [COUNT]]` | Child-before-parent walk with parent IDs, committer timestamp and subject. Use --all or a two- or three-dot range in place of REV |
| `count REPO LEFT RIGHT` | Count commits unique to each endpoint |
| `bases REPO LEFT RIGHT` | Full IDs of all best common ancestors |
| `changes REPO OLD NEW [--raw] [-z] [--no-renames\|--similar]` | Sorted change records, optionally with full names and modes or NUL-delimited paths |
| `stats REPO OLD NEW [--similar] [PATH]` | Lines added, lines removed, change code and paths |
| `diff REPO OLD NEW [--similar] [PATH]` | Unified text patch with three context lines and binary summaries |
| `word-diff REPO OLD NEW [--similar] [PATH]` | Matched lines with inline edits and original line numbers |
| `follow REPO REV PATH [--exact]` | First-parent changes affecting a file, following renames |
| `blame REPO REV PATH [FIRST LAST] [--exact]` | Introducing commit, original line, final line, original path and source |
| `releases REPO [REV]` | First-parent tag boundaries, bases, dates, new commit counts and names |
| `explore REPO [REV [COUNT [TITLE]]] [--path PATH]` | Offline HTML explorer with releases, commits, patches and source |
| `catalog REPO [REV [COUNT [TITLE]]] [--path PATH]` | Portable release JSON with deduplicated and filtered source |
| `changelog REPO [REV [COUNT [TITLE]]] [--path PATH]` | Markdown release history, package versions and change counts |
| `log REPO [REV [COUNT]]` | Up to 30 first-parent commits by default. Columns are ID, committer time in Unix seconds and first message line, separated by tabs |
| `symbols REPO REV [PATH]` | Blood file paths, line ranges, declaration kinds, names and signatures |
| `symbol-diff REPO OLD NEW [PATH]` | Declaration changes and both source locations |
| `tree REPO [REV] [-r\|-z\|-rz]` | Snapshot entries in Git order. Use -r to recurse and -z for raw NUL-delimited names |
| `grep REPO TERM [REV] [--path PATH] [-i] [-w] [-c\|-l]` | Matching lines, counts or paths in a tree |
| `pickaxe REPO TERM [REV\|RANGE\|--all] [--first-parent] [--path PATH] [-i] [-w] [--lines] [--commits]` | Changed occurrence counts or added and removed lines across history |
| `index REPO [--flags] [--unmerged] [-z]` | Modes, full IDs, stages and paths in the selected checkout |
| `stage-cat REPO PATH [STAGE]` | Exact staged blob at stage 0 or a conflict stage |
| `staged REPO [REV] [--patch\|--stats\|--raw] [-z] [--similar\|--no-renames]` | Changes between a committed tree and the staging index |
| `info REPO REV[:PATH]` | Object type and uncompressed payload size |
| `cat REPO REV[:PATH]` | Exact payload, including any binary data. Redirect it for binary objects |
| `loose FILE [body]` | Inspect an individual loose object file or output its payload |

Paths after the colon are relative to the selected tree. `:README` starts at HEAD. An annotated tag is itself an object, so `cat REPO v1` returns the tag. History and snapshot commands follow its target.

## Scope

The reader uses Blood and the bundled ZIP inflater. It never invokes Git, checks out a path, runs hooks or writes to repository files. The demo and independent tests use Git to construct fixtures under build/. Run `mise run oracle` to compare against Git on SHA-1 and SHA-256 repositories.

Lode reads loose and [packed objects](docs/releases/v0.2.0.md) with a 16 MiB limit per inflated record. It checks zlib integrity, framing and packed record CRCs, trusting the object filename or pack index for identity. Run `mise run test-packs` for direct comparison with Git. It handles files-based references and UTF-8 paths, follows up to 24 nested tags and lists at most 10,000 first-parent or 50,000 graph commits. Linked worktrees are supported. Version 1 pack indexes, alternate stores, split indexes and sparse directory entries are outside this release. Use trusted local repositories. Raw payloads may contain identity information and terminal control characters.

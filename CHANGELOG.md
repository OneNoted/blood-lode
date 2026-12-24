# Changelog

## 0.17.0

Lode builds with [Blood](https://blood-lang.org) itself, and it runs in a [web page](https://onenoted.github.io/blood-lode/) as well as in a terminal.

New:

- The web page opens a repository from your disk and draws any file as layers, one colour for each commit. Nothing is uploaded.
- The same layers in the pages that `explore` writes, under Source and History.
- `explore` works on any repository and names the file after it. A long history shows its newest part and says how much is left out. It used to be refused.
- On a terminal, commands print aligned columns with short names and dates. In a pipe they print what they did before.
- Help for every command, and `-C PATH` or the current folder instead of a repository argument.
- Every object is hashed again and compared with its name.
- The engine as a WebAssembly file for your own pages.
- Programs for Linux and macOS.

Changed:

- `diff -f names`, `raw`, `stats`, `words` and `symbols` replace `changes`, `stats`, `word-diff` and `symbol-diff`. `explore --json` replaces `catalog`, and `cat :PATH` and `cat :2:PATH` replace `stage-cat`.
- `:README` means the file in the index, as in Git. It used to mean the one in HEAD.
- `diff`, `follow`, `blame` and pages find renames with edits by default. `--renames exact` and `--renames none` turn that off.
- Pages show every line. The filter for mail addresses and home folders is now `--redact`, because it also hid harmless lines.
- Renames, searches and subjects agree with Git on links, binary files, line ends and leading spaces.
- `follow` goes on when a file becomes a link.
- A page is called after the folder of the repository unless you give `--title`.
- A repository without an index counts as one with an empty index, as in Git. `index` and `staged` used to refuse it.
- The exit status is 1 for something that could not be read or found. It used to be 2, which now means a wrong command.

Gone:

- `loose` and `packs`, which looked at storage files.

## Earlier versions

- 0.16.0: pages for one path of a large history, and faster file history
- 0.15.0: search what commits added and removed
- 0.14.0: find the first release with a change, name commits after tags
- 0.13.0: changes side by side with the changed words marked
- 0.12.0: release notes and package versions on the page
- 0.11.0: read the index and what is staged
- 0.10.0: compare two branches, draw the commit graph
- 0.9.0: compare declarations in Blood source
- 0.8.0: the commit behind each line on the page
- 0.7.0: releases, commits and source as one HTML page
- 0.6.0: releases, and all data as JSON
- 0.5.0: follow a file through renames, blame
- 0.4.0: compare versions, print patches
- 0.3.0: walk merges, ranges and common ancestors
- 0.2.0: read packs
- 0.1.0: list commits and files, print objects

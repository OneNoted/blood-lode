# The history as one page

```sh
lode explore
```

This writes `NAME-history.html` for the repository you are in. The file needs no server, no connection and no Lode. [The page of Hearth](https://onenoted.github.io/blood-lode/reader/) is such a file.

| Option | Effect |
|---|---|
| `lode explore v2` | Ends at a tag, a branch or a commit |
| `-n 40` | The newest 40 releases, 12 if left out. A release is a tag on the main line |
| `--commits 5000` | At most this many commits in all, 2,000 if left out |
| `--path src/chart.blood` | Only one file or folder |
| `--title "Rain journal"` | The name on the page |
| `-o FILE` | Where to write it, `-` for standard output |
| `--redact` | Hides lines with mail addresses or paths in home folders |
| `--json` | The data without the page, see [Embedding](embedding.md#the-data) |

## What is on it

- **Changes** shows a release against the one before, or one commit against its parent. *Split* puts old and new lines side by side and marks the words that differ. A click on a line number opens the whole file at that line.
- **Commits** draws the branches of a release. The details of a commit say how it got to the main line.
- **Source** has every file of the release. *Blame* puts the commit beside each line, *History* draws the file as layers, one colour for each commit, and lists its versions through renames.
- **Symbols** compares declarations, for Blood source.
- **Notes** shows the notes of the release. Lode looks for `docs/releases/TAG.md`, `releases/TAG.md` and a heading with the tag in a changelog. Without any, it lists the commits.

## Search

Press `/` and type. The first character chooses what is searched:

| Typed | Finds |
|---|---|
| `chart` | Releases, commits and file names |
| `:width` | Lines in the source of the chosen release |
| `@bar` | Declarations in Blood source |
| `~value*24` | Lines that any commit added or removed |
| `~-value*24`, `~+width` | Only removed or only added lines |

`j` and `k` go through the list of files, Escape leaves the wide view. Every view has its own address after the `#`, so the back button works and a copied address opens the same place.

## Two branches

```sh
lode review main topic
lode review main topic --merge-base
```

The first compares the branches with each other. With `--merge-base` each is compared with the commit where they parted, so you see only what that side did.

## Release notes

`lode changelog` writes the releases with their notes and numbers as Markdown, `-n 3` only the newest three.

## Before you share a page

It holds the source, also lines and files that were removed long ago. If a password was ever committed, it is in there. Names and mail addresses of authors are left out, but what stands in the files, the commit messages and the file names is not. `--redact` hides whole lines that look like mail addresses or home folders. It is a coarse sieve: it misses some and hides harmless ones such as `pkg@1.2.3`.

## Limits

The source on one page is limited to 16 MB, and a single file to 512 KB. Older or larger files are listed without their text. `--path` leaves more room for the part you need. A page of a large project can reach 30 MB, which a browser opens in a second or two.

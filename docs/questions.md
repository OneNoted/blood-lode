# Which command answers what

All examples run on two small repositories that come with Lode. In a terminal, from the folder of this repository:

```sh
export PATH="$PWD/build:$PATH"
alias gauge='lode -C examples/rainfall.git'
alias journal='lode -C examples/cloudbank.git'
```

`-C PATH` names a repository or any folder inside it. Without it, Lode reads the one you are in. `lode COMMAND --help` lists the options of a command.

## Which commit wrote this line?

```
$ gauge blame src/gauge.blood -L 3,5
f23f03ff  3  3  station.blood    fn wet(tenths: u64) -> bool {
1c211563  4  4  src/gauge.blood      tenths >= 5
f23f03ff  5  5  station.blood    }
```

The columns are the commit, the line in that commit, the line today, the name the file had, and the text. Without `-L` you get the whole file. A second argument asks about another version: `blame src/gauge.blood v2`.

## What happened to this file?

```
$ gauge follow src/gauge.blood
eaadfa32  2024-01-07  M     src/gauge.blood                   Report dry days
a79dd25f  2024-01-06  M     src/gauge.blood                   Round to the nearest millimeter
4c8d8945  2024-01-05  M     src/gauge.blood                   Make the gauge executable
1c211563  2024-01-04  R085  src/rain.blood → src/gauge.blood  Rename the gauge and count light rain
4d0dbda0  2024-01-03  R100  station.blood → src/rain.blood    Put readings in src
f23f03ff  2024-01-01  A     station.blood                     Classify rain by depth
```

`R085` means renamed, with 85 % of the content kept. To see the same history as a picture, open the file on the [web page](https://onenoted.github.io/blood-lode/), or under Source and History in a [saved page](pages.md).

## Which release has this change?

```
$ journal trace daily-chart
commit   bfd0890b
entry    56194f69
release  70a2a4ea  v0.4.0
path     70a2a4ea34fcbda98ac492227ba3b6eb88736ed0~1^2
```

`entry` is the merge that brought the commit to the main line, and `release` the first tag after it. A change that is not released yet has `pending` there. The path leads from the release back to the commit, and every command takes it as a name.

- `contains COMMIT` lists all branches and tags that have the commit, `--tags` or `--branches` only those.
- `describe` names a commit after the nearest tag: `v0.7.0-3-g2a4c64e` is three commits after v0.7.0. Only annotated tags count, unless you add `--tags`.
- `releases` lists the tags on the main line with the release before, the date and the number of commits.

## Where did this text go?

`grep` searches one version, `pickaxe` what commits added and removed. Both take the text as it is, not as a pattern.

```
$ journal pickaxe 'value*24' --lines
f320d637  -5  src/chart.blood      let cells = (value*24+high/2)/high
0b034f7c  -5  src/chart.blood      let cells = value*24/high
0b034f7c  +5  src/chart.blood      let cells = (value*24+high/2)/high
56194f69  +5  src/chart.blood      let cells = value*24/high
bfd0890b  +5  src/chart.blood      let cells = value*24/high
```

Without `--lines` it prints how often the text occurs before and after each commit, and `--commits` only the commits. `-i` ignores the case of A to Z, `-w` matches whole words, `--path src` stays in a folder.

## What changed between two versions?

```
$ journal diff v0.7.0 v0.8.0 src/chart.blood -f words
M src/chart.blood
3:3  fn bar(value: u64, high: u64{+, width: u64+}) -> str {
4:4      if high == 0 {+|| value == 0 || width == 0 +}{ return "" }
5:5      let cells = (value*[-24-]{+width+}+high/2)/high
+:6      if cells == 0 { return "·" }
14:15          let marks = bar(days[i],high{+,24+})
```

| `-f` | You get |
|---|---|
| `patch` | A patch that `git apply` takes. This is the default |
| `words` | Old and new lines side by side in one, with `[-removed-]` and `{+added+}` words |
| `stats` | Lines added and removed in each file |
| `names`, `raw` | The changed files, `raw` with modes and object names |
| `symbols` | Declarations in Blood source: `A` added, `D` removed, `M` body changed, `S` signature changed, `R` moved |

`-` stands for nothing, so `diff - v0.1.0` shows all of the first release. Renames are found when half of a file stayed the same. `--renames exact` finds only files that moved without an edit, `--renames none` no renames.

`symbols` alone lists the declarations of a version: `journal symbols v0.8.0 src/chart.blood`.

## How do the branches run?

```
$ lode -C examples/station.git graph
◆    5746e48db08c  v2 main      Merge measurements
├─╮
│ ●  8a3f878bd358  field/notes  Add sample readings
● │  36afcc3e4ae5  v1           Read two millimeters
╰─┤
  ●  5db01ecf0751  start        Start a station
```

- `log` follows the main line, `walk` lists every commit with its parents.
- Both `walk` and `graph` take a range: `v1..v2` is what v2 has and v1 has not, `v1...field/notes` what only one of the two has.
- `count LEFT RIGHT` counts the commits only one side has, `bases LEFT RIGHT` prints where the two parted.
- `-n 100` shows more than the first 30 commits, `--all` starts from every branch and tag.

## What is in the index?

`index` lists the files that are staged, `staged` what a commit would change. `staged -f patch` shows it as a patch. During a merge conflict `index --unmerged` lists the sides, and `cat :2:PATH` and `cat :3:PATH` print ours and theirs.

## What is this object?

`cat` prints a commit, a tag or a file, `info` its type and size, `rev` its full name. `tree` lists a folder, `tree -r` all files. `refs` lists branches and tags, `tags` the tags with their date and first line.

## Names of versions

A branch, a tag, a commit or its first digits, then as many steps as you like:

| Written | Means |
|---|---|
| `main~2` | Two commits before main |
| `main^2` | The second parent of a merge |
| `v0.4.0:src/chart.blood` | A file in a version |
| `:src/chart.blood` | A file in the index |
| `v0.4.0^{tree}` | The folder behind a tag |

If a branch and a tag have the same name and point to different commits, Lode asks for the full name, such as `refs/tags/v2`.

## In scripts

On a terminal the commands line up their columns, shorten names of commits and write dates. In a pipe or a file they print tabs between columns, full names and seconds since 1970, so nothing has to be parsed twice:

```sh
lode log -n 100 | cut -f1
```

`-z` ends file names with a zero byte. `explore`, `review` and `trace` have `--json`. The exit status is 0, 1 for something that could not be read or found, and 2 for a wrong command.

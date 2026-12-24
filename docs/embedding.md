# In your own page or script

## In a web page

The engine is one WebAssembly file, and `web/lode.js` calls it. Build it with `mise run wasm`, which is

```sh
blood build wasm --target wasm32-unknown-unknown --emit cdylib --opt z -o build/lode.wasm
```

It takes the files of a `.git` folder and gives back the page that `lode explore` writes, or its data:

```js
import { isNeeded, load } from "./lode.js"

const explore = await load(fetch("lode.wasm"))
const files = [...input.files]
  .map(file => ({ file, path: file.webkitRelativePath.split("/").slice(1).join("/") }))
  .filter(({ path }) => isNeeded(path))
const folder = await Promise.all(files.map(async ({ file, path }) => ({ path, data: new Uint8Array(await file.arrayBuffer()) })))

const html = explore(folder, { title: "My project" })
const data = JSON.parse(explore(folder, { title: "My project", json: true, path: "src/main.js" }))
```

`input` is an `<input type="file" webkitdirectory>`. Paths begin with `.git/`, and `isNeeded` leaves out hooks, logs and everything else Lode does not read.

| Wish | Meaning | If left out |
|---|---|---|
| `title` | Name on the page | Has to be given |
| `rev` | Branch, tag or commit to end at | `HEAD` |
| `path` | Only this file or folder | Everything |
| `releases`, `commits` | How many at most | 12 and 2,000 |
| `redact` | Hide lines with mail addresses and home folders | `false` |
| `json` | Data instead of a page | `false` |

What goes wrong is thrown as an `Error` with a message for people, for example `no branch, tag or commit is called nowhere`. Call it in a worker: a repository of 200 MB takes a few seconds. [site/reader.js](../site/reader.js) does that for the project page.

## The data

`lode explore --json` and `json: true` give the same object:

| Field | What it holds |
|---|---|
| `releases` | Newest first: `id`, `tags`, `time`, `files`, `changes` against the release before, and `commits` with the changes of each |
| `bodies` | The text of every version of every file, once. `source`, `from` and `to` in files and changes are positions in this list, and 0 is nothing |
| `history` | `versions[release][file]` is the newest entry of a file in `nodes`. An entry has its `previous` one and `stripes`: runs of lines with the entry that wrote them |
| `outlines`, `symbols` | Declarations in Blood source, and how they changed |
| `notes` | Release notes as blocks |
| `activity` | Added and removed lines for the small chart |

`status` of a body says why a text is missing: `binary`, `large`, `capacity` when the page is full, or `module` for a submodule. [ui/strata.js](../ui/strata.js) turns `history` into the layers you see on the project page.

## From another program

`lode explore --json -o -` writes the data to standard output, and the other commands print columns that are easy to split, see [In scripts](questions.md#in-scripts).

The engine is a package of its own in [engine](../engine), but only inside this repository. Its namespaces are short, such as `repo` and `history`, and Blood asks a package from outside to put everything below its own name.

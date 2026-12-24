import { execFileSync } from "node:child_process"
import { readFileSync } from "node:fs"
import { join, resolve } from "node:path"

const root = resolve(import.meta.dirname, "..")
const source = readFileSync(join(root, "ui/strata.js"), "utf8")
const { NOTHING_YET, newestVersion, strataBetween, strataOf } =
  new Function(`${source}; return { NOTHING_YET, newestVersion, strataBetween, strataOf }`)()

const examples = ["cloudbank", "rainfall", "station"].map(name => join(root, "examples", `${name}.git`))

for (const repository of process.argv.slice(2).length ? process.argv.slice(2) : examples) {
  const args = ["-C", repository, "explore", "-n", "1000", "--json", "-o", "-"]
  const report = JSON.parse(execFileSync(join(root, "build/lode"), args, { maxBuffer: 2 ** 30, encoding: "utf8" }))
  let files = 0, checked = 0
  for (const { path } of report.releases[0].files) {
    const versions = strataOf(report, newestVersion(report, path))
    files += versions.length ? 1 : 0
    versions.forEach((version, i) => {
      const older = versions[i - 1] ?? NOTHING_YET
      const broken = what => { throw new Error(`${repository}: ${what} in version ${i + 1} of ${path}`) }
      let a = 0, b = 0
      for (const piece of strataBetween(older, version)) {
        if (piece.a[0] !== a || piece.b[0] !== b) broken("a gap between two layers")
        a = piece.a[1]
        b = piece.b[1]
        if (piece.a[0] === a || piece.b[0] === b) continue
        const before = older.lines.slice(...piece.a), after = version.lines.slice(...piece.b)
        if (before.join("\n") !== after.join("\n")) broken("a layer whose text changed")
      }
      if (a !== older.size || b !== version.size || version.lines.length !== version.size) broken("a line without a layer")
      checked++
    })
  }
  console.log(`${repository}: ${files} files, ${checked} versions, every line is in one layer`)
}

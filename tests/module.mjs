import { execFileSync } from "node:child_process"
import { readFileSync, readdirSync } from "node:fs"
import { basename, join, resolve } from "node:path"
import { isNeeded, load } from "../web/lode.js"

const root = resolve(import.meta.dirname, "..")
const explore = await load(new WebAssembly.Module(readFileSync(join(root, "build/lode.wasm"))))

function gathered(folder) {
  return readdirSync(folder, { recursive: true, withFileTypes: true })
    .filter(entry => entry.isFile())
    .map(entry => join(entry.parentPath, entry.name).slice(folder.length + 1))
    .filter(isNeeded)
    .map(path => ({ path: ".git/" + path, data: readFileSync(join(folder, path)) }))
}

for (const repository of process.argv.slice(2).length ? process.argv.slice(2) : [root]) {
  const files = gathered(join(repository, ".git"))
  const title = basename(resolve(repository))
  for (const json of [true, false]) {
    const start = performance.now()
    const ours = explore(files, { title, json })
    const time = Math.round(performance.now() - start)
    const args = ["-C", repository, "explore", "--title", title, "-o", "-", ...(json ? ["--json"] : [])]
    const theirs = execFileSync(join(root, "build/lode"), args, { maxBuffer: 2 ** 30, encoding: "utf8" })
    if (ours !== theirs) throw new Error(`${title}: the module and the program disagree`)
    console.log(`${title}: ${json ? "data" : "page"} of ${ours.length} characters is the same, ${time} ms`)
  }
}

for (const [files, wish, message] of [
  [[], { title: "x" }, "is not in a Git repository"],
  [[{ path: "../x", data: new Uint8Array() }], { title: "x" }, "is not a path inside a repository"],
  [gathered(join(root, ".git")), { title: "x", rev: "nowhere" }, "no branch, tag or commit is called nowhere"],
  [gathered(join(root, ".git")), { title: 5 }, "the request makes no sense"],
]) {
  try {
    explore(files, wish)
  } catch (error) {
    if (error.message.includes(message)) continue
    throw error
  }
  throw new Error(`expected: ${message}`)
}
console.log("mistakes are answered with a message")

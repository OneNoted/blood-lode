import { isNeeded, load } from "./lode.js"
import { newestVersion, strataOf } from "./strata.js"

const LARGEST = 700 * 2 ** 20
const WINDOW = { releases: 40, commits: 2000 }
const PROSE = new Set(["Other", "Markdown", "JSON", "YAML", "TOML"])

let report, again

const isReadable = body => body.status === "text" || body.status === "empty"

function bodyOf({ releases, bodies }, { release, commit, change }) {
  return bodies[releases[release].commits[commit].changes.files[change].to]
}

function filesOf(report) {
  const { releases, bodies, history } = report
  const depth = [0]
  history.nodes.forEach(({ previous }, i) => { if (i) depth[i] = previous ? depth[previous] + 1 : 1 })
  return releases[0].files
    .map(({ path, lang, source }, i) => ({ path, lang, node: history.versions[0][i], lines: bodies[source].lines, readable: bodies[source].status === "text" }))
    .filter(file => file.node && file.readable && file.lines)
    .map(({ path, lang, node, lines }) => ({ path, lang, lines, versions: depth[node] }))
    .sort((a, b) => b.versions - a.versions || a.path.localeCompare(b.path))
}

function best(files) {
  const score = ({ lang, lines, versions }) => Math.min(versions, 40) * Math.min(1, lines / 80) * Math.min(1, 900 / lines) * (PROSE.has(lang) ? .3 : 1)
  return files.reduce((top, file) => score(file) > score(top) ? file : top, files[0])?.path
}

function read(page) {
  const mark = '<script id="data" type="application/json">'
  const start = page.indexOf(mark) + mark.length
  report = JSON.parse(page.slice(start, page.indexOf("</script>", start)))
  const files = filesOf(report)
  return { title: report.title, files, best: best(files), releases: report.releases.length, commits: report.releases.reduce((sum, release) => sum + release.commits.length, 0), allCommits: report.total_commits }
}

async function open(title, entries) {
  const needed = entries.filter(({ path }) => isNeeded(path))
  const size = needed.reduce((sum, { file }) => sum + file.size, 0)
  if (size > LARGEST) throw new Error(`This repository has ${Math.round(size / 2 ** 20).toLocaleString("en-US")} MB of history. A browser tab can hold about 700. The program for the command line has no such limit.`)
  const [explore, ...files] = await Promise.all([
    load(fetch(new URL("lode.wasm", import.meta.url))),
    ...needed.map(async ({ path, file }) => ({ path, data: new Uint8Array(await file.arrayBuffer()) })),
  ])
  const page = explore(files, { title, ...WINDOW })
  again = path => JSON.parse(explore(files, { title, path, releases: 2000, commits: WINDOW.commits, json: true }))
  return { ...read(page), page: new Blob([page], { type: "text/html" }) }
}

function strata(path) {
  const node = newestVersion(report, path)
  let oldest = node
  while (oldest && isReadable(bodyOf(report, report.history.nodes[oldest]))) oldest = report.history.nodes[oldest].previous
  const known = strataOf(report, node)
  if (!oldest || !again) return known
  const whole = again(path), more = strataOf(whole, newestVersion(whole, path))
  return more.length > known.length ? more : known
}

const answers = {
  open: ({ title, entries }) => open(title, entries),
  fetch: async ({ url }) => read(await (await fetch(url)).text()),
  strata: ({ path }) => strata(path),
}

onmessage = async ({ data: { id, kind, ...wish } }) => {
  try {
    postMessage({ id, result: await answers[kind](wish) })
  } catch (error) {
    postMessage({ id, error: error instanceof WebAssembly.RuntimeError || error instanceof RangeError ? "This history is damaged or does not fit into a browser tab. The program for the command line can tell." : error.message })
  }
}

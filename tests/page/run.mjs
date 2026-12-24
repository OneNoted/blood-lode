import { execFileSync } from "node:child_process"
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join, resolve } from "node:path"
import { pathToFileURL } from "node:url"

const root = resolve(import.meta.dirname, "../..")
const lode = join(root, process.platform === "win32" ? "build/lode.exe" : "build/lode")
const folder = mkdtempSync(join(tmpdir(), "lode-"))
const example = name => join(root, "examples", name + ".git")
const quiet = { ...process.env, GIT_CONFIG_GLOBAL: "/dev/null", GIT_CONFIG_NOSYSTEM: "1" }

function page(repository, ...args) {
  const [command, ...rest] = args.length ? args : ["explore"]
  return execFileSync(lode, ["-C", repository, command, ...rest, "-o", "-"], { encoding: "utf8", maxBuffer: 2 ** 30 })
}

function made(name, commits) {
  const path = join(folder, name)
  const stream = commits.map(({ message, files, tag }, i) => {
    const data = text => `data ${Buffer.byteLength(text)}\n${text}\n`
    const entries = Object.entries(files).map(([file, text]) => `M 100644 inline "${file}"\n${data(text)}`).join("")
    const who = `River Lane <river@example.invalid> ${1704067200 + i * 86400} +0000`
    return `commit refs/heads/main\nmark :${i + 1}\ncommitter ${who}\n${data(message)}deleteall\n${entries}\n` + (tag ? `reset refs/tags/${tag}\nfrom :${i + 1}\n\n` : "")
  }).join("")
  execFileSync("git", ["init", "-q", "--bare", "-b", "main", path], { env: quiet })
  execFileSync("git", ["-C", path, "fast-import", "--quiet"], { input: stream, env: quiet })
  return path
}

const helpers = `
const one=s=>document.querySelector(s)
const all=s=>[...document.querySelectorAll(s)]
const check=(ok,name)=>{ if (!ok) throw new Error(name) }
const step=run=>new Promise(resolve=>{
  window.addEventListener("hashchange",()=>setTimeout(resolve),{once:true})
  typeof run==="function"?run():run.click()
})
const lookFor=text=>{
  one("#find").click()
  one("#search").value=text
  one("#search").dispatchEvent(new Event("input"))
}
const verify=run=>run().then(()=>document.body.textContent="PASS",error=>document.body.textContent="FAIL "+error.stack)
`

function visit(name, html, script, size = "1280,860") {
  const file = join(folder, "page.html")
  writeFileSync(file, html.replace("</body>", () => `<script>${helpers}${script}</script></body>`))
  const output = execFileSync(process.env.CHROMIUM ?? "chromium", [
    "--headless=new", "--disable-extensions", "--disable-gpu", "--no-first-run", "--disable-background-networking",
    `--user-data-dir=${join(folder, "profile")}`, `--window-size=${size}`, "--virtual-time-budget=5000", "--dump-dom", pathToFileURL(file).href,
  ], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], maxBuffer: 2 ** 30, env: { ...process.env, TMPDIR: folder } })
  const said = output.match(/<body[^>]*>((?:PASS|FAIL)[^<]*)/)?.[1] ?? "the check did not finish"
  if (said.trim() !== "PASS") throw new Error(`${name} at ${size}: ${said}`)
  console.log(`${name} at ${size}: ok`)
}

const hostile = "</script><script>window.injected=1</script>"
const day = (change, n) => Object.assign([...Array(160)].map((_, i) => `measure(${i}, café, 12)\n`), change).join("") + n

try {
  const rainfall = page(example("rainfall"), "explore", "--title", "<Rainfall>")
  for (const size of ["1440,940", "500,895"]) visit("explore, compare and follow", rainfall, readFileSync(join(import.meta.dirname, "explorer.js"), "utf8"), size)

  visit("walk the graph", page(example("station")), `verify(async()=>{
    await step(all(".tab")[1])
    check(all(".track").length===2 && all(".track")[0].querySelector("[stroke-dasharray]"),"open edge")
    await step(one(".parents button:nth-of-type(2)"))
    check(one(".commitView h2").textContent.includes("sample"),"second parent")
    await step(one(".parents + .parents button"))
    check(one(".commitView h2").textContent.includes("Merge"),"child")
  })`)

  visit("review two branches", page(example("station"), "review", "v1", "field/notes", "--merge-base"), `verify(async()=>{
    check(all(".path").length===5 && one("#overview").textContent.includes("From merge base"),"first side")
    await step(all(".endpoint")[1])
    check(one(".tag").textContent==="v1" && all(".path").length===1 && one(".addition").textContent.includes("fn read"),"second side")
  })`)

  visit("search edits and source", page(example("cloudbank")), `verify(async()=>{
    lookFor("~-value*24")
    check(all(".patchHit").length===2 && !one(".patchHit.added"),"removed lines")
    await step(one(".patchHit"))
    check(one(".target").textContent.includes("value*24") && one(".side.chosen").textContent==="Before","line before")
    lookFor("~+high,24")
    await step(one(".patchHit"))
    check(one(".target").textContent.includes("high,24") && one(".side.chosen").textContent==="After","line after")
    await step(all(".tab")[4])
    check(one(".releaseNotes h2") && one(".package").textContent.includes("cloudbank"),"notes")
  })`)

  visit("stay on one path", page(example("cloudbank"), "explore", "--path", "src/chart.blood"), `verify(async()=>{
    check(one(".limitedPath").textContent==="src/chart.blood" && all(".release.untouched").length>0,"scope")
    await step(one(".release.untouched"))
    check(one(".pathState") && all(".pathState .link").length>0,"quiet release")
    await step(all(".pathState .link").at(-1))
    check(one(".addition,.deletion"),"nearest edit")
  })`)

  const words = made("words", [
    { message: "Before", tag: "v1", files: { "log.blood": day({}, "") } },
    { message: "After", files: { "log.blood": day({ 0: "measure(0, 茶, 13)\ndaybreak()\n", 1: "measure(1, café, 16)\n", 119: "measure(119, café, 12)\r\n", 121: "measure(121, café, 15)\n" }, "").trimEnd() } },
  ])
  visit("mark changed words", page(words), `verify(async()=>{
    check(all(".addition mark").map(n=>n.textContent).join(" ")==="茶 13 16 15","new words")
    check(all(".deletion mark").map(n=>n.textContent).join(" ")==="café 12 12 12","old words")
    await step(all(".side").at(-1))
    const rows=all(".parallel")
    check(rows[1].firstChild.className==="blank" && one(".parallel .token").textContent==="measure(0, café, 12)","side by side")
    one(".gap").click()
    check(all(".parallel").length===rows.length+80,"unfolded lines")
  })`)

  visit("keep hostile text as text", page(made("hostile", [{ message: hostile, files: { "<img>": hostile } }])), `verify(async()=>{
    check(!window.injected && !document.querySelector("img"),"markup")
    check(one("#subject").textContent.includes("</"+"script>") && one(".token").textContent.includes("window.injected=1"),"text")
  })`)

  const files = Object.fromEntries([...Array(510)].map((_, i) => [`site-${String(i).padStart(3, "0")}.txt`, "Rainfall\n"]))
  visit("page through many files", page(made("large", [{ message: "Survey sites", files }])), `verify(async()=>{
    check(all(".path").length<=200,"one page")
    one(".pageLink").click()
    await step(one(".path"))
    check(one(".filePath").textContent.includes("180"),"second page")
    await step(()=>document.dispatchEvent(new KeyboardEvent("keydown",{key:"k"})))
    check(one(".filePath").textContent.includes("179"),"previous file")
    one("#filter").value="site-50"
    one("#filter").dispatchEvent(new Event("input"))
    check(all(".path").length===10,"filter")
  })`)
} finally {
  rmSync(folder, { recursive: true, force: true })
}

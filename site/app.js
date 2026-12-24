import { chosen, dropped } from "./folder.js"
import { Ground } from "./ground.js"
import { newestVersion, strataOf } from "./strata.js"
import { Text } from "./text.js"

const $ = id => document.getElementById(id)
const stage = $("stage"), canvas = $("ground"), time = $("time"), play = $("play"), tip = $("tip")
const still = matchMedia("(prefers-reduced-motion: reduce)")
const counted = (n, word) => `${n.toLocaleString("en-US")} ${word}${n === 1 ? "" : "s"}`
const day = seconds => new Date(seconds * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })

const ground = new Ground(canvas)
const text = new Text($("text"), born => ground.color(born))
const last = () => ground.versions.length - 1

let motion = 0, playing = false, hovered = null

function draw() {
  if (text.version) ground.window = text.window
  ground.draw()
}

function place(at, line = null) {
  ground.at = Math.max(0, Math.min(last(), at))
  if (ground.shown !== text.index || line !== null) turn(ground.shown, line)
  draw()
}

function turn(index, line = null) {
  const version = ground.versions[index]
  text.show(version, index, line === null ? null : text.centered(line))
  time.value = index
  time.setAttribute("aria-valuetext", `Version ${index + 1} of ${ground.versions.length}: ${version.subject}`)
  $("subject").textContent = version.subject || "No message"
  const release = version.tag ? `, first in ${version.tag}` : ""
  $("facts").textContent = `Version ${index + 1} of ${ground.versions.length}, ${day(version.time)}, commit ${version.id.slice(0, 8)}${release}`
  const moved = version.prior !== version.path ? `Renamed from ${version.prior}. ` : ""
  $("volume").textContent = `${moved}${counted(version.added, "line")} added, ${version.removed.toLocaleString("en-US")} removed`
  $("back").disabled = index === 0
  $("forward").disabled = index === last()
  reach()
}

function reach() {
  for (const mark of $("releases").children) mark.classList.toggle("reached", Number(mark.dataset.at) <= text.index)
}

function halt() {
  cancelAnimationFrame(motion)
  playing = false
  play.textContent = "Play"
}

function glide(target, { line = null, length = 280, ease = x => 1 - (1 - x) ** 3, done } = {}) {
  halt()
  const start = ground.at, began = performance.now()
  if (still.matches || start === target) {
    place(target, line)
    done?.()
    return
  }
  const step = now => {
    const part = Math.min(1, (now - began) / length)
    const arrived = part === 1
    place(arrived ? target : start + (target - start) * ease(part), arrived ? line : null)
    if (arrived) done?.()
    else motion = requestAnimationFrame(step)
  }
  motion = requestAnimationFrame(step)
}

function run(length) {
  const from = ground.at >= last() ? 0 : ground.at
  ground.at = from
  glide(last(), { length: length * (last() - from) / Math.max(1, last()), ease: x => x, done: halt })
  if (still.matches) return
  playing = true
  play.textContent = "Pause"
}

const pace = () => Math.min(16000, last() * 460)

function markReleases() {
  const box = $("releases")
  box.replaceChildren()
  const { versions } = ground
  versions.forEach(({ tag }, i) => {
    if (!tag || versions[i + 1]?.tag === tag) return
    const mark = document.createElement("span")
    mark.textContent = tag
    mark.dataset.at = i
    mark.style.setProperty("--at", last() ? i / last() : 1)
    box.append(mark)
  })
  let edge = Infinity
  for (const mark of [...box.children].reverse()) {
    const { left, right } = mark.getBoundingClientRect()
    if (right + 8 > edge) mark.hidden = true
    else edge = left
  }
  reach()
}

function show(versions, path) {
  halt()
  ground.show(versions)
  text.version = null
  text.index = null
  time.max = last()
  $("path").textContent = path
  ground.at = last()
  turn(last())
  $("text").scrollTop = 0
  text.fill()
  markReleases()
  draw()
}

function forget() {
  hovered = null
  ground.focus = null
  tip.hidden = true
  canvas.classList.remove("on-layer")
  draw()
}

function point(born, x, y) {
  const version = ground.versions[born]
  const title = document.createElement("b")
  title.textContent = version ? version.subject || "No message" : "Older than the commits that were read"
  tip.replaceChildren(title, version ? `Version ${born + 1}, ${day(version.time)}` : "")
  tip.hidden = false
  const box = stage.getBoundingClientRect()
  tip.style.left = `${Math.max(8, Math.min(x - box.left + 16, box.width - tip.offsetWidth - 8))}px`
  tip.style.top = `${Math.max(8, y - box.top - tip.offsetHeight - 14)}px`
  canvas.classList.toggle("on-layer", Boolean(version))
  if (hovered === born) return
  hovered = born
  ground.focus = born
  draw()
}

let drag = null
canvas.onpointerdown = event => {
  if (event.button) return
  halt()
  drag = { x: event.clientX, at: ground.at, moved: false }
  canvas.setPointerCapture(event.pointerId)
}
canvas.onpointermove = event => {
  const box = canvas.getBoundingClientRect()
  if (drag) {
    const distance = event.clientX - drag.x
    if (!drag.moved && Math.abs(distance) < 5) return
    if (!drag.moved) forget()
    drag.moved = true
    canvas.classList.add("dragging")
    place(drag.at - distance / ground.step)
  } else if (event.pointerType === "mouse" && !playing) {
    const layer = ground.layerAt(event.clientX - box.left, event.clientY - box.top)
    if (layer) point(layer.born, event.clientX, event.clientY)
    else if (hovered !== null) forget()
  }
}
canvas.onpointerup = event => {
  const box = canvas.getBoundingClientRect()
  const was = drag
  drag = null
  canvas.classList.remove("dragging")
  if (was?.moved) glide(Math.round(ground.at), { length: 160 })
  else if (was) {
    const layer = ground.layerAt(event.clientX - box.left, event.clientY - box.top)
    if (layer?.born >= 0) goToBirth(layer.born)
  }
}
canvas.onpointercancel = () => { drag = null; canvas.classList.remove("dragging") }
canvas.onpointerleave = () => { if (!drag) forget() }

function goToBirth(born, line = null) {
  forget()
  const { bands } = ground.versions[born]
  const own = line === null ? null : bands.find(band => band.born === born && line >= band.line && line < band.line + band.count)
  glide(born, { length: Math.min(900, 220 + Math.abs(born - ground.at) * 40), line: own ? own.at + line - own.line : null })
}

const pane = $("text")
pane.onscroll = () => { text.fill(); draw() }
pane.onclick = event => {
  const row = event.target.closest(".row")
  if (row && !getSelection().toString()) follow(Number(row.dataset.line))
}
pane.onpointerover = event => {
  const row = event.target.closest(".row")
  if (!row || event.pointerType !== "mouse" || playing) return
  const born = Number(row.dataset.born)
  if (born === ground.focus) return
  ground.focus = born
  hovered = born
  draw()
}
pane.onpointerleave = forget
pane.onkeydown = event => {
  const page = Math.floor(pane.clientHeight / 20) - 1
  const to = { ArrowDown: 1, ArrowUp: -1, PageDown: page, PageUp: -page, Home: -Infinity, End: Infinity }[event.key]
  if (to) {
    event.preventDefault()
    text.select(text.current < 0 ? Math.ceil(pane.scrollTop / 20) : text.current + to)
    ground.focus = text.bornAt(text.current)
    draw()
  } else if (event.key === "Enter" && text.current >= 0) follow(text.current)
}
pane.onblur = forget

function follow(line) {
  const { bands } = text.version
  const band = bands.find(band => line >= band.at && line < band.at + band.count)
  if (band.born < 0) return
  goToBirth(band.born, band.line + line - band.at)
}

time.oninput = () => glide(Number(time.value))
time.onpointerdown = halt
play.onclick = () => playing ? (halt(), glide(Math.round(ground.at), { length: 120 })) : run(pace())
$("back").onclick = () => glide(Math.max(0, Math.ceil(ground.at) - 1))
$("forward").onclick = () => glide(Math.min(last(), Math.floor(ground.at) + 1))

const say = (message, wrong = false) => {
  $("news").textContent = message
  $("news").classList.toggle("wrong", wrong)
}

const reader = { worker: null, calls: new Map(), next: 0 }
function ask(kind, wish = {}) {
  if (!reader.worker) {
    reader.worker = new Worker("reader.js", { type: "module" })
    reader.worker.onmessage = ({ data: { id, result, error } }) => {
      const { resolve, reject } = reader.calls.get(id)
      reader.calls.delete(id)
      if (error === undefined) resolve(result)
      else reject(new Error(error))
    }
    reader.worker.onerror = () => {
      for (const { reject } of reader.calls.values()) reject(new Error("This browser could not start the reader. It needs WebAssembly and module workers."))
      reader.calls.clear()
    }
  }
  return new Promise((resolve, reject) => {
    const id = reader.next++
    reader.calls.set(id, { resolve, reject })
    reader.worker.postMessage({ id, kind, ...wish })
  })
}

let library = null
const catalog = $("files"), filter = $("filter")

function listFiles() {
  const wanted = filter.value.trim().toLowerCase()
  const found = library.files.filter(({ path }) => path.toLowerCase().includes(wanted))
  $("found").replaceChildren(...found.slice(0, 200).map(({ path, versions }) => {
    const choice = document.createElement("button")
    choice.type = "button"
    const name = document.createElement("span"), count = document.createElement("small")
    name.textContent = path
    count.textContent = counted(versions, "version")
    choice.append(name, count)
    choice.onclick = () => { catalog.close(); openFile(path) }
    return choice
  }))
  $("many").textContent = found.length > 200 ? `The first 200 of ${counted(found.length, "file")}` : found.length ? "" : "No file has that in its name."
}

$("choose").onclick = async () => {
  filter.value = ""
  catalog.showModal()
  if (!library) {
    $("many").textContent = "Reading the history of Hearth"
    try {
      library = await ask("fetch", { url: new URL("reader/", location.href).href })
    } catch {
      $("many").textContent = "The history could not be loaded. Try again when you are online."
      return
    }
  }
  listFiles()
}
filter.oninput = () => library && listFiles()
catalog.onclick = event => { if (event.target === catalog) catalog.close() }

async function openFile(path) {
  const before = $("news").textContent
  const slow = setTimeout(() => say(`Reading the history of ${path}`), 200)
  let versions
  try {
    versions = await ask("strata", { path })
    if ($("news").textContent !== before) say(before)
  } catch (error) {
    return say(error.message, true)
  } finally {
    clearTimeout(slow)
  }
  document.body.classList.add("own")
  measure()
  show(versions, path)
}

let addresses = []
async function openRepository(get) {
  try {
    const folder = await get()
    if (!folder) return
    say(`Reading ${counted(folder.entries.length, "file")} of ${folder.title || "the repository"}`)
    const opened = await ask("open", folder)
    if (!opened.best) throw new Error("There is no text file with a history in the newest version.")
    library = opened
    addresses.forEach(URL.revokeObjectURL)
    const address = URL.createObjectURL(opened.page)
    addresses = [address]
    document.querySelector("h1").textContent = opened.title || "Your repository"
    $("whole").href = $("save").href = address
    $("whole").target = "_blank"
    $("whole").textContent = "Read all of it"
    $("save").download = `${opened.title.replace(/[^\p{L}\p{N}._-]+/gu, "-") || "repository"}-history.html`
    $("save").hidden = false
    $("open").textContent = "Open another"
    await openFile(opened.best)
    const all = opened.commits === opened.allCommits
    say(all ? `${counted(opened.commits, "commit")} in ${counted(opened.releases, "release")}. Nothing was uploaded.` : `The newest ${opened.commits.toLocaleString("en-US")} of ${counted(opened.allCommits, "commit")}. Nothing was uploaded.`)
    run(Math.min(2600, pace()))
  } catch (error) {
    say(error.message.replace(/^./, first => first.toUpperCase()), true)
  }
}

$("open").onclick = () => openRepository(() => chosen($("folder")))
let depth = 0
const carriesFiles = event => [...event.dataTransfer?.types ?? []].includes("Files")
document.ondragenter = event => { if (carriesFiles(event)) { depth++; document.body.classList.add("dropping") } }
document.ondragleave = event => { if (carriesFiles(event) && --depth <= 0) { depth = 0; document.body.classList.remove("dropping") } }
document.ondragover = event => { if (carriesFiles(event)) event.preventDefault() }
document.ondrop = event => {
  if (!carriesFiles(event)) return
  event.preventDefault()
  depth = 0
  document.body.classList.remove("dropping")
  const folder = dropped(event.dataTransfer.items)
  openRepository(() => folder)
}

function measure() {
  const beside = pane.getBoundingClientRect().top < canvas.getBoundingClientRect().bottom
  ground.repaint()
  ground.measure({ lens: beside ? Math.min(150, canvas.clientWidth * .16) : 0, headroom: beside ? 40 : 12 })
}

new ResizeObserver(() => {
  if (!ground.versions.length) return
  measure()
  text.fill()
  markReleases()
  draw()
}).observe(stage)
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  measure()
  const { scrollTop } = pane
  text.show(text.version, text.index, scrollTop)
  draw()
})

measure()
const first = await (await fetch("hearth.json")).json()
const path = first.scope
show(strataOf(first, newestVersion(first, path)), path)
stage.classList.add("ready")
if (!still.matches && document.visibilityState === "visible") {
  $("text").scrollTop = 0
  run(2400)
}

const ROW = 20
const SPARE = 6

export class Text {
  version = null
  current = -1
  rows = new Map()

  constructor(pane, colorOf) {
    this.pane = pane
    this.colorOf = colorOf
    this.sheet = document.createElement("div")
    this.sheet.className = "sheet"
    pane.replaceChildren(this.sheet)
  }

  show(version, index, line = null) {
    const kept = line ?? this.changed(version, index) ?? this.matching(version)
    this.version = version
    this.index = index
    this.current = -1
    this.sheet.style.height = `${version.size * ROW}px`
    this.sheet.style.setProperty("--digits", String(version.size).length)
    this.rows.clear()
    this.sheet.replaceChildren()
    if (kept !== null) this.pane.scrollTop = kept
    this.pane.scrollLeft = 0
    this.fill()
  }

  changed(version, index) {
    const { bands } = version
    const fresh = bands.filter(band => band.born === index)
    if (!fresh.length || this.version === null) return null
    const largest = fresh.reduce((best, band) => band.count > best.count ? band : best)
    return this.centered(largest.at, largest.count)
  }

  centered(line, count = 1) {
    return Math.max(0, (line + Math.min(count, this.pane.clientHeight / ROW) / 2) * ROW - this.pane.clientHeight / 2)
  }

  matching(version) {
    if (!this.version) return 0
    const line = Math.floor(this.pane.scrollTop / ROW)
    const band = this.version.bands.find(band => line < band.at + band.count)
    const now = band && version.bands.find(other => other.born === band.born && other.line + other.count > band.line)
    return now ? this.pane.scrollTop + (now.at + Math.max(0, band.line - now.line) - band.at) * ROW : this.pane.scrollTop
  }

  get window() {
    const { scrollTop, clientHeight, offsetTop } = this.pane
    const from = Math.floor(scrollTop / ROW)
    return {
      from, to: Math.min(this.version.size, Math.ceil((scrollTop + clientHeight) / ROW)),
      y: line => offsetTop + Math.min(clientHeight, Math.max(0, line * ROW - scrollTop)),
    }
  }

  fill() {
    const { from, to } = this.window
    const first = Math.max(0, from - SPARE), last = Math.min(this.version.size, to + SPARE)
    for (const [line, row] of this.rows) if (line < first || line >= last) { row.remove(); this.rows.delete(line) }
    for (const band of this.version.bands) {
      for (let line = Math.max(first, band.at); line < Math.min(last, band.at + band.count); line++) {
        if (!this.rows.has(line)) this.rows.set(line, this.sheet.appendChild(this.row(line, band)))
      }
    }
  }

  row(line, { born }) {
    const row = document.createElement("div")
    row.className = born === this.index ? "row fresh" : "row"
    row.id = `line-${line}`
    row.setAttribute("role", "option")
    row.setAttribute("aria-selected", line === this.current)
    row.dataset.line = line
    row.dataset.born = born
    row.style.setProperty("--layer", this.colorOf(born))
    row.style.top = `${line * ROW}px`
    const number = document.createElement("span")
    number.textContent = line + 1
    const code = document.createElement("code")
    code.textContent = this.version.lines[line].slice(0, 2000)
    row.append(number, code)
    return row
  }

  bornAt(line) {
    return this.version.bands.find(band => line >= band.at && line < band.at + band.count)?.born
  }

  select(line) {
    this.rows.get(this.current)?.setAttribute("aria-selected", false)
    this.current = Math.max(0, Math.min(this.version.size - 1, line))
    const top = this.current * ROW, { scrollTop, clientHeight } = this.pane
    if (top < scrollTop) this.pane.scrollTop = top
    if (top + ROW > scrollTop + clientHeight) this.pane.scrollTop = top + ROW - clientHeight
    this.fill()
    this.rows.get(this.current).setAttribute("aria-selected", true)
    this.pane.setAttribute("aria-activedescendant", `line-${this.current}`)
  }
}

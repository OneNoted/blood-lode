import { NOTHING_YET, strataBetween } from "./strata.js"

const COLORS = 11
const NARROWEST_STEP = 13
const LONGEST_FOLD = 92
const TALLEST_LINE = 11

function eased(x) {
  let low = 0, high = 1
  for (let i = 0; i < 18; i++) {
    const t = (low + high) / 2
    if (1.5 * t * (1 - t) + t ** 3 < x) low = t
    else high = t
  }
  return low * low * (3 - 2 * low)
}

export class Ground {
  versions = []
  at = 0
  focus = null
  folds = new Map()
  window = { from: 0, to: 0, y: () => 0 }

  constructor(canvas) {
    this.canvas = canvas
    this.pen = canvas.getContext("2d")
    this.repaint()
  }

  show(versions) {
    this.versions = versions
    this.folds.clear()
    this.tallest = Math.max(1, ...versions.map(version => version.size))
    this.shift = versions[0].size > this.tallest / 2 ? 2 : 0
    this.measure()
  }

  repaint() {
    const style = getComputedStyle(this.canvas)
    this.colors = Array.from({ length: COLORS }, (_, i) => style.getPropertyValue(`--layer-${i}`).trim())
    this.old = style.getPropertyValue("--layer-old").trim()
  }

  measure({ lens = this.lens ?? 0, headroom = this.headroom ?? 0 } = {}) {
    const { clientWidth, clientHeight } = this.canvas
    const ratio = Math.min(devicePixelRatio || 1, 2)
    if (this.canvas.width !== Math.round(clientWidth * ratio)) this.canvas.width = Math.round(clientWidth * ratio)
    if (this.canvas.height !== Math.round(clientHeight * ratio)) this.canvas.height = Math.round(clientHeight * ratio)
    this.pen.setTransform(ratio, 0, 0, ratio, 0, 0)
    Object.assign(this, { lens, headroom, width: clientWidth, height: clientHeight, edge: Math.round((clientWidth - lens) * ratio) / ratio })
    if (!this.versions.length) return
    this.step = Math.max(NARROWEST_STEP, this.edge / this.versions.length)
    this.fold = Math.min(1, LONGEST_FOLD / this.step)
    this.scale = Math.min(TALLEST_LINE, (clientHeight - headroom) / this.tallest)
  }

  color(born) {
    return born < 0 ? this.old : this.colors[(born + this.shift) % COLORS]
  }

  piecesInto(i) {
    if (!this.folds.has(i)) this.folds.set(i, strataBetween(this.versions[i - 1] ?? NOTHING_YET, this.versions[i]))
    return this.folds.get(i)
  }

  heightsAt(i) {
    const older = this.versions[i - 1]?.size ?? 0, newer = this.versions[i].size
    return { older: line => this.height - (older - line) * this.scale, newer: line => this.height - (newer - line) * this.scale }
  }

  edgeFold() {
    const time = Math.min(this.at + 1, this.versions.length) - 1e-6
    const i = Math.floor(time)
    return { i, part: eased(Math.min(1, (time - i) / this.fold)) }
  }

  get shown() {
    const { i, part } = this.edgeFold()
    return part >= .5 ? i : Math.max(0, i - 1)
  }

  draw() {
    const { pen, width, height, edge, step, fold } = this
    if (!this.versions.length) return
    pen.clearRect(0, 0, width, height)
    const paths = new Map()
    const pathOf = born => {
      const key = this.focus === null ? this.color(born) : born === this.focus
      if (!paths.has(key)) paths.set(key, new Path2D())
      return paths.get(key)
    }
    const end = this.at + 1
    const first = Math.max(0, Math.floor(end - edge / step)), last = Math.min(this.versions.length - 1, Math.ceil(end) - 1)
    pen.save()
    pen.beginPath()
    pen.rect(0, 0, edge, height)
    pen.clip()
    for (let i = first; i <= last; i++) {
      const x = edge - (end - i) * step, bend = x + step * fold, stop = x + step + 1
      const { older, newer } = this.heightsAt(i)
      for (const { born, a, b } of this.piecesInto(i)) {
        const path = pathOf(born)
        const [top, bottom, topAfter, bottomAfter] = [older(a[0]), older(a[1]), newer(b[0]), newer(b[1])]
        const middle = (x + bend) / 2
        path.moveTo(x, top)
        path.bezierCurveTo(middle, top, middle, topAfter, bend, topAfter)
        path.lineTo(stop, topAfter)
        path.lineTo(stop, bottomAfter)
        path.lineTo(bend, bottomAfter)
        path.bezierCurveTo(middle, bottomAfter, middle, bottom, x, bottom)
        path.closePath()
      }
    }
    this.fill(paths)
    pen.restore()
    if (edge < width) this.drawLens()
  }

  fill(paths) {
    for (const [key, path] of paths) {
      this.pen.globalAlpha = key === false ? .2 : 1
      this.pen.fillStyle = typeof key === "string" ? key : key ? this.color(this.focus) : this.colors[0]
      this.pen.fill(path)
    }
    this.pen.globalAlpha = 1
  }

  drawLens() {
    const { pen, width, edge } = this
    const { i, part } = this.edgeFold()
    const { older, newer } = this.heightsAt(i)
    const after = part >= .5
    const paths = new Map()
    const { from, to, y, top, bottom } = this.window
    for (const { born, a, b } of this.piecesInto(i)) {
      const [start, stop] = after ? b : a
      const first = Math.max(start, from), last = Math.min(stop, to)
      if (first >= last) continue
      const place = line => {
        const inside = (line - start) / (stop - start)
        const before = older(a[0] + inside * (a[1] - a[0])), now = newer(b[0] + inside * (b[1] - b[0]))
        return before + (now - before) * part
      }
      const key = this.focus === null ? this.color(born) : born === this.focus
      if (!paths.has(key)) paths.set(key, new Path2D())
      const path = paths.get(key), middle = (edge + width) / 2
      path.moveTo(edge, place(first))
      path.bezierCurveTo(middle, place(first), middle, y(first), width, y(first))
      path.lineTo(width, y(last))
      path.bezierCurveTo(middle, y(last), middle, place(last), edge, place(last))
      path.closePath()
    }
    pen.save()
    pen.beginPath()
    pen.rect(edge, 0, width - edge, this.height)
    pen.clip()
    this.fill(paths)
    pen.restore()
  }

  versionAt(x) {
    const i = Math.floor(this.at + 1 - (this.edge - x) / this.step)
    return i >= 0 && i < this.versions.length && x <= this.edge ? i : null
  }

  layerAt(x, y) {
    const i = this.versionAt(x)
    if (i === null) return null
    const inside = (x - (this.edge - (this.at + 1 - i) * this.step)) / this.step
    const part = eased(Math.min(1, inside / this.fold))
    const { older, newer } = this.heightsAt(i)
    for (const { born, a, b } of this.piecesInto(i)) {
      const top = older(a[0]) + (newer(b[0]) - older(a[0])) * part
      const bottom = older(a[1]) + (newer(b[1]) - older(a[1])) * part
      if (y >= top && y < bottom) return { version: i, born, line: Math.floor(b[0] + (y - top) / (bottom - top) * (b[1] - b[0])) }
    }
    return null
  }
}

const NOTHING_YET = { size: 0, bands: [], lines: [] }

function newestVersion({ releases, history }, path) {
  return releases.map((release, r) => history.versions[r][release.files.findIndex(file => file.path === path)]).find(Boolean)
}

function strataOf({ releases, bodies, history }, node) {
  const bodyOf = ({ release, commit, change }) => bodies[releases[release].commits[commit].changes.files[change].to]
  const chain = []
  for (let at = node; at && ["text", "empty"].includes(bodyOf(history.nodes[at]).status); at = history.nodes[at].previous) chain.unshift(at)
  const place = new Map(chain.map((node, i) => [node, i]))
  return chain.map(index => {
    const { release, commit, change, stripes } = history.nodes[index]
    const { id, subject, time, changes } = releases[release].commits[commit]
    const file = changes.files[change]
    const body = bodyOf(history.nodes[index])
    const known = stripes.length ? stripes : [{ revision: 0, line: 0, count: body.lines }]
    let size = 0
    const bands = known.map(({ revision, line, count }) => {
      size += count
      return { born: place.get(revision) ?? -1, line, count, at: size - count }
    })
    return {
      node: index, id, subject, time, bands, size,
      tag: releases[release].tags[0] ?? "", path: file.path, prior: file.prior ?? file.path,
      added: file.added, removed: file.removed, lines: body.text.replace(/\r?\n$/, "").split(/\r?\n/).slice(0, size),
    }
  })
}

function strataBetween(older, newer) {
  const pieces = []
  const sources = new Map()
  for (const band of newer.bands) sources.set(band.born, [...sources.get(band.born) ?? [], band])
  let a = 0, b = 0
  const gap = (toA, toB) => {
    for (const band of older.bands) {
      const from = Math.max(band.at, a), to = Math.min(band.at + band.count, toA)
      if (from < to) pieces.push({ born: band.born, a: [from, to], b: [b, b] })
    }
    for (const band of newer.bands) {
      const from = Math.max(band.at, b), to = Math.min(band.at + band.count, toB)
      if (from < to) pieces.push({ born: band.born, a: [toA, toA], b: [from, to] })
    }
  }
  for (const old of older.bands) {
    for (const now of sources.get(old.born) ?? []) {
      const first = Math.max(old.line, now.line), stop = Math.min(old.line + old.count, now.line + now.count)
      const atA = old.at + first - old.line, atB = now.at + first - now.line
      if (first >= stop || atA < a || atB < b) continue
      gap(atA, atB)
      a = atA + stop - first
      b = atB + stop - first
      pieces.push({ born: old.born, a: [atA, a], b: [atB, b] })
    }
  }
  gap(older.size, newer.size)
  return pieces
}

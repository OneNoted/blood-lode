const NEEDED = /^(HEAD|config|packed-refs|shallow|commondir|refs\/.+|objects\/(?:[0-9a-f]{2}\/[0-9a-f]+|pack\/[^/]+\.(?:idx|pack)|info\/alternates))$/

export const isNeeded = path => NEEDED.test(path.replace(/^(?:.*\/)?\.git\//, ""))

export async function load(source) {
  const module = source instanceof WebAssembly.Module ? source : await WebAssembly.compileStreaming(source)
  const { exports } = await WebAssembly.instantiate(module, {})
  const bytes = (address, length) => new Uint8Array(exports.memory.buffer, address, length)

  function withBytes(length, use) {
    const address = length < 2 ** 32 ? exports.blood_alloc(Math.max(length, 1), 16) >>> 0 : 0
    if (!address) throw new Error("not enough memory")
    try {
      return use(address)
    } finally {
      exports.blood_free(address, Math.max(length, 1))
    }
  }

  function pack(files, address) {
    const view = new DataView(exports.memory.buffer)
    let at = address
    for (const { name, data } of files) {
      view.setUint32(at, name.length, true)
      view.setUint32(at + 4, data.length, true)
      bytes(at + 8, name.length).set(name)
      bytes(at + 8 + name.length, data.length).set(data)
      at += 8 + name.length + data.length
    }
  }

  return function explore(files, { rev = "HEAD", json = false, ...window }) {
    const text = new TextEncoder()
    const packed = files.map(({ path, data }) => ({ name: text.encode(path), data }))
    const size = packed.reduce((sum, { name, data }) => sum + 8 + name.length + data.length, 0)
    const wish = text.encode(JSON.stringify({ rev, json, window }))
    const handle = withBytes(size, address => {
      pack(packed, address)
      return withBytes(wish.length, wishAt => {
        bytes(wishAt, wish.length).set(wish)
        return exports.lode_explore(address, size, wishAt, wish.length)
      })
    })
    const length = exports.lode_size(handle) >>> 0
    return withBytes(length, address => {
      const good = exports.lode_take(handle, address, length)
      const answer = new TextDecoder().decode(bytes(address, length))
      if (!good) throw new Error(answer)
      return answer
    })
  }
}

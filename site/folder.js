const NO_REPOSITORY = "There is no .git folder in there. Choose the top folder of a project you cloned with Git."
const WORKTREE = "This folder is a linked worktree or a submodule, and its history is kept somewhere else. Choose the main folder of the repository."

async function walkHandles(folder, prefix, found) {
  for await (const [name, handle] of folder) {
    if (handle.kind === "file") found.push({ path: prefix + name, file: await handle.getFile() })
    else await walkHandles(handle, `${prefix}${name}/`, found)
  }
  return found
}

const child = async (folder, name, kind) => {
  try { return kind === "file" ? await folder.getFileHandle(name) : await folder.getDirectoryHandle(name) } catch { return null }
}

async function fromHandle(folder) {
  const inside = await child(folder, ".git", "directory")
  const bare = !inside && await child(folder, "HEAD", "file") && await child(folder, "objects", "directory")
  if (!inside && !bare) throw new Error(await child(folder, ".git", "file") ? WORKTREE : NO_REPOSITORY)
  return { title: folder.name.replace(/\.git$/, ""), entries: await walkGit(inside ?? folder) }
}

async function walkGit(git) {
  const found = []
  for (const name of ["HEAD", "config", "packed-refs", "shallow", "commondir"]) {
    const handle = await child(git, name, "file")
    if (handle) found.push({ path: `.git/${name}`, file: await handle.getFile() })
  }
  for (const name of ["refs", "objects"]) {
    const handle = await child(git, name, "directory")
    if (handle) await walkHandles(handle, `.git/${name}/`, found)
  }
  return found
}

const entriesOf = async folder => {
  const reader = folder.createReader(), all = []
  for (;;) {
    const some = await new Promise((resolve, reject) => reader.readEntries(resolve, reject))
    if (!some.length) return all
    all.push(...some)
  }
}

const fileOf = entry => new Promise((resolve, reject) => entry.file(resolve, reject))

async function walkEntries(folder, prefix, found) {
  for (const entry of await entriesOf(folder)) {
    if (entry.isFile) found.push({ path: prefix + entry.name, file: await fileOf(entry) })
    else await walkEntries(entry, `${prefix}${entry.name}/`, found)
  }
  return found
}

export async function dropped(items) {
  const [entry] = [...items].map(item => item.webkitGetAsEntry?.()).filter(Boolean)
  if (!entry?.isDirectory) throw new Error("Drop the folder of a Git repository, not a file.")
  const inside = await entriesOf(entry)
  const git = inside.find(({ name }) => name === ".git")
  if (git?.isFile) throw new Error(WORKTREE)
  if (!git && !["HEAD", "objects"].every(name => inside.some(entry => entry.name === name))) throw new Error(NO_REPOSITORY)
  return { title: entry.name.replace(/\.git$/, ""), entries: await walkEntries(git ?? entry, ".git/", []) }
}

export async function chosen(input) {
  if (window.showDirectoryPicker) {
    try {
      return await fromHandle(await showDirectoryPicker({ id: "repository" }))
    } catch (error) {
      if (error.name === "AbortError") return null
      throw error
    }
  }
  const files = await new Promise(resolve => {
    input.value = ""
    input.onchange = () => resolve([...input.files])
    input.oncancel = () => resolve(null)
    input.click()
  })
  if (!files) return null
  const parts = files.map(file => ({ file, path: file.webkitRelativePath.split("/").slice(1).join("/") }))
  const title = files[0]?.webkitRelativePath.split("/")[0] ?? ""
  if (parts.some(({ path }) => path === ".git")) throw new Error(WORKTREE)
  const inside = parts.filter(({ path }) => path.startsWith(".git/"))
  const bare = ["HEAD", "objects/"].every(name => parts.some(({ path }) => path.startsWith(name)))
  if (!inside.length && !bare) throw new Error(`${NO_REPOSITORY} If it is there and this browser hides it, drop the folder on this page.`)
  return { title: title.replace(/\.git$/, ""), entries: inside.length ? inside : parts.map(({ path, file }) => ({ path: `.git/${path}`, file })) }
}

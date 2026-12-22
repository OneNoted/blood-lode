"use strict"
const report = JSON.parse(document.getElementById("data").textContent)
const {releases,bodies,comparison} = report
const reviewing=Boolean(comparison.mode)
const addresses=new Map(),children=new Map()
releases.forEach((group,r)=>group.commits.forEach((item,c)=>{
  addresses.set(item.id,{r,c,item})
  for (const id of item.parents) {
    if (!children.has(id)) children.set(id,[])
    children.get(id).push(item.id)
  }
}))
const $ = id => document.getElementById(id)
const put = (tag, cls, text) => {
  const node = document.createElement(tag)
  if (cls) node.className = cls
  if (text !== undefined) node.textContent = text
  return node
}
const shapes = {
  clock:"M3 11a9 9 0 1 1 2 7M3 4v7h7M12 7v5l4 2",
  menu:"M3 5h18M3 12h18M3 19h18",
  moon:"M19 15A9 9 0 0 1 9 4a9 9 0 1 0 10 11z",
  sun:"M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
  info:"M2 12a10 10 0 1 0 20 0 10 10 0 1 0-20 0M12 11v5m0-9v.5",
  search:"M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0M15 15l6 6",
  close:"M5 5l14 14M5 19 19 5",
  commit:"M1 12h6m10 0h6M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0",
  tag:"M3 3h10l9 9-10 10-9-9zM8 7a1 1 0 1 0 0 2 1 1 0 1 0 0-2",
  copy:"M9 9h12v12H9zM15 6V3H3v12h3",
  file:"M5 2h9l5 5v15H5zM14 2v6h5",
  diff:"M3 3h18v18H3zM9 7h6M12 5v4M9 16h6",
  code:"M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
  disk:"M3 3h18v13l-6 5H3zM3 14h18M7 17h2",
  expand:"M3 9V3h6M15 3h6v6M3 15v6h6M15 21h6v-6",
  shrink:"M3 9h6V3M15 3v6h6M3 15h6v6M15 21v-6h6",
  back:"M20 12H4l6-6M4 12l6 6"
}
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg")
  const path = document.createElementNS(svg.namespaceURI,"path")
  for (const [k,v] of Object.entries({viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","aria-hidden":"true","stroke-width":1.8,"stroke-linejoin":"round","stroke-linecap":"round"})) svg.setAttribute(k,v)
  path.setAttribute("d",shapes[name])
  svg.append(path)
  return svg
}
function action(cls,label,run,glyph) {
  const button = put("button",cls,label)
  if (glyph) button.prepend(icon(glyph))
  button.onclick = run
  return button
}
function control(label,run,glyph) {
  const b = action("icon","",run,glyph)
  b.setAttribute("aria-label",label)
  b.title = label
  return b
}
const count = n => n.toLocaleString("en-US")
const unit = (n,word) => count(n)+" "+word+(n===1?"":"s")
const short = id => id.slice(0,8)
const label = r => reviewing?comparison.sides[releases.indexOf(r)].name:r.tags.join(" · ") || "Unreleased"
const stamp = (r,year=true) => {
  const d = new Date(r.time*1000)
  return Number.isNaN(d.getTime()) ? "Unknown date" : d.toLocaleDateString("en-GB",{month:"short",day:"numeric",year:year?"numeric":undefined,timeZone:"UTC"})
}
function volume(r) {
  const node = put("span","volume")
  node.append(put("span","plus","+"+count(r.added)),put("span","minus","−"+count(r.removed)))
  return node
}
let toastTimer
function toast(message) {
  $("toast").textContent=message
  $("toast").hidden=false
  clearTimeout(toastTimer)
  toastTimer=setTimeout(()=>$("toast").hidden=true,2100)
}
function copy(id) {
  const b = action("copy",short(id),async()=>{
    try {
      await navigator.clipboard.writeText(id)
      toast("Copied object ID")
    } catch {
      window.prompt("Copy object ID",id)
    }
  })
  b.append(icon("copy"))
  b.title="Copy "+id
  return b
}
const modes = ["Changes","Commits","Source","Symbols","Notes"]
let state, language="", expanded=false
const entry = () => releases[state.r]
const commit = () => entry().commits[state.c]
const scope = () => state.tab==="Changes" && commit() || entry()
function items() {
  if (state.tab==="Notes") return report.notes[state.r].blocks
  if (state.tab==="Source") return entry().files
  if (state.tab==="Commits") return entry().commits
  if (state.tab==="Symbols") return report.symbols[state.r].events
  return scope().changes.files
}
function navigate(r,tab="Changes",c=-1,f="",side="diff",line=0) {
  const hash="#"+[r,tab,c,f,side,line].join("/")
  if (location.hash===hash) draw()
  else location.hash=hash
}
function selectFile(i) {
  navigate(state.r,state.tab,state.c,i,state.side==="split"?"split":"diff")
}
function openCommit(r,c) {
  navigate(r,"Changes",c)
}
function readState() {
  const [r,t,c,f,s,n] = location.hash.slice(1).split("/")
  const index = (x,list,d=0) => /^\d+$/.test(x) && Number(x)<list.length ? Number(x) : d
  const release=index(r,releases)
  const tab=modes.includes(t)?t:"Changes"
  const id=tab==="Changes"?index(c,releases[release].commits,-1):-1
  const side=tab==="Source" && ["history","blame"].includes(s)?s:tab==="Changes" && ["before","after","split"].includes(s)?s:"diff"
  state={r:release,tab,c:id,side,line:/^\d+$/.test(n)?Number(n):0}
  const files=items()
  const primary=tab==="Changes" && !f ? files.findIndex(file=>
    file.lang==="Blood" && file.path!=="package.blood" && !file.path.endsWith("_tests.blood") && file.hunks.length
  ) : -1
  state.f=index(f,files,Math.max(0,primary))
}

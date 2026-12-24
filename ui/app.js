function drawer(show) {
  document.body.classList.toggle("drawer",show)
  $("menu").setAttribute("aria-expanded",String(show))
  $("scrim").hidden=!show
}
function patchResults(query,box,result) {
  const sign=["+","-"].includes(query[0])?query[0]:""
  if (sign) query=query.slice(1).trim()
  if (!query) {
    box.append(put("p","quiet","Search changed lines across commits. Prefix text with ~+ for additions or ~- for removals."))
    return
  }
  const versions=new Map()
  function matches(id) {
    if (versions.has(id)) return versions.get(id)
    const body=bodies[id]
    const hits=[]
    if (body.text.toLowerCase().includes(query)) {
      const content=lines(body)
      for (let i=0;i<content.length;i++) {
        const pos=content[i].toLowerCase().indexOf(query)
        if (pos>=0) hits.push({line:i,excerpt:content[i].slice(Math.max(0,pos-40),pos+85).trim()})
      }
    }
    versions.set(id,hits)
    return hits
  }
  for (const [r,release] of releases.entries()) {
    for (const [c,commit] of release.commits.entries()) {
      for (const [i,file] of commit.changes.files.entries()) {
        if (!file.spans.length) continue
        for (const before of [true,false]) {
          if (sign===(before?"+":"-")) continue
          const id=before?file.from:file.to
          if (!id) continue
          const hits=matches(id)
          if (!hits.length) continue
          let j=0
          for (const span of file.spans) {
            const start=before?span.a:span.b
            const stop=start+(before?span.drop:span.add)
            while (j<hits.length && hits[j].line<start) j++
            while (j<hits.length && hits[j].line<stop) {
              const {line,excerpt}=hits[j++]
              const path=before?file.prior:file.path
              const tip=label(release)+" · "+short(commit.id)
              const row=result("diff",excerpt,tip,()=>navigate(r,"Changes",c,i,before?"before":"after",line+1))
              row.classList.add("patchHit",before?"removed":"added")
              row.title=commit.subject
              row.querySelector(".matchTitle").prepend(put("strong","",(before?"− ":"+ ")+path+" · "+(line+1)))
              if (box.childElementCount>=100) return
            }
          }
        }
      }
    }
  }
}
function find() {
  const box=$("matches")
  box.replaceChildren()
  const q=$("search").value.trim().toLowerCase()
  const scope=q.startsWith("@")?1:q.startsWith(":")?2:q.startsWith("~")?3:0
  document.querySelectorAll(".scope").forEach((b,i)=>b.classList.toggle("chosen",i===scope))
  $("searchLabel").textContent=scope===1 || scope===2?label(entry()):reviewing?"Both sides":"All releases"
  function result(type,title,extra,run) {
    const b=action("match","",()=>{
      $("searchBox").close()
      run()
    },type)
    b.append(put("span","matchTitle",title),put("small","",extra))
    box.append(b)
    return b
  }
  if (scope===3) patchResults(q.slice(1).trim(),box,result)
  else if (q.startsWith("@") || q.startsWith(":")) {
    const query=q.slice(1).trim()
    const files=entry().files
    const seen=new Set()
    for (let i=0;i<files.length && box.childElementCount<100;i++) {
      const f=files[i]
      if (q.startsWith("@")) {
        if (f.lang!=="Blood") continue
        for (const d of report.outlines[f.source]?.items??[]) {
          if (!d.name.toLowerCase().includes(query)) continue
          result("code",d.kind+" "+d.name,f.path+" · "+d.line,()=>navigate(state.r,"Source",-1,i,"diff",d.line))
          if (box.childElementCount>=100) break
        }
      } else {
        if (!query) break
        const body=bodies[f.source]
        if (seen.has(f.source)) continue
        if (!body.text.toLowerCase().includes(query)) {
          seen.add(f.source)
          continue
        }
        const text=lines(body)
        for (let j=0;j<text.length && box.childElementCount<100;j++) {
          const at=text[j].toLowerCase().indexOf(query)
          if (at<0) continue
          const part=text[j].slice(Math.max(0,at-45),at+95).trim()
          result("file",part,f.path+" · "+(j+1),()=>navigate(state.r,"Source",-1,i,"diff",j+1))
        }
      }
    }
  } else for (let i=0;i<releases.length;i++) {
    const r=releases[i]
    if ([label(r),r.subject,r.id].join(" ").toLowerCase().includes(q)) result("tag",label(r)+" · "+r.subject,stamp(r),()=>navigate(i))
    if (!q) continue
    for (let j=0;j<r.commits.length && box.childElementCount<100;j++) {
      const c=r.commits[j]
      if ([c.id,c.subject].join(" ").toLowerCase().includes(q)) result("commit",c.subject,label(r)+" · "+short(c.id),()=>openCommit(i,j))
    }
    for (let k=0;k<r.files.length && box.childElementCount<100;k++) {
      const f=r.files[k]
      if (f.path.toLowerCase().includes(q)) result("file",f.path,label(r),()=>navigate(i,"Source",-1,k))
    }
    if (box.childElementCount>=100) break
  }
  if (box.childElementCount>=100) box.append(put("p","quiet","Showing the first 100 matches. Type more to narrow the results."))
  if (!box.childElementCount) box.append(put("p","quiet",q===":"?"Type a source fragment after the colon.":"No matches."))
}
function search(prefix="") {
  $("search").value=prefix
  find()
  $("searchBox").showModal()
  $("search").focus()
}
function about() {
  const included=releases.reduce((n,r)=>n+r.commits.length,0)
  const content=$("about")
  content.replaceChildren()
  for (const text of [
    reviewing?report.title+" compares "+label(releases[1])+" and "+label(releases[0])+". The lists contain only commits unique to each endpoint. Shared history is outside the line attribution window. Dates use UTC.":report.title+" includes "+count(releases.length)+" of "+unit(report.total_releases,"release")+" and "+count(included)+" of "+unit(report.total_commits,"commit")+". Dates use UTC."+(report.shallow?" History ends at a shallow boundary.":""),
    reviewing?(comparison.mode==="direct"?"Each patch compares the selected tip with the opposite tip.":"Each patch compares the selected tip with their unique merge base."): "Releases follow first-parent tags. A release diff compares its tree with the previous release. A commit diff compares with its first parent, including for merges.",
    reviewing?"Choose an endpoint to see its complete tree and the changes leading to it. Individual commit patches always use the first parent.":"Chart columns show additions above and removals below the baseline on square-root scales. Wide histories combine adjacent commits within each release. The chart follows graph order from older to newer.",
    (report.redacted?unit(report.redacted,"line")+" hidden. ":"")+(report.omitted?unit(report.omitted,"file")+" too large or not text. ":"")+"This page holds source code, also lines that were removed long ago. Look through it before you share it.",
    "Press / to search, J or K to step through filtered results and Esc to leave focus mode. Use the browser back and forward buttons to revisit views. All data lives in this page."
  ]) content.append(put("p","",text))
  if (report.scope) content.prepend(put("p","","Showing files under "+report.scope+". Commit subjects and graph links cover the whole selected history."))
  $("details").showModal()
}
function draw() {
  const old=state
  readState()
  if (!old || old.r!==state.r || old.c!==state.c || old.tab!==state.tab) {
    language=""
    $("filter").value=""
    if (expanded) focusFile()
  }
  drawer(false)
  historyRail()
  overview()
  filters()
  details()
}
$("project").textContent=report.title
if (reviewing) {
  document.body.classList.add("reviewing")
  document.querySelector(".railTitle h2").textContent="Endpoints"
  $("timeline").setAttribute("aria-label","Review endpoints")
  $("menu").setAttribute("aria-label","Show endpoints")
  $("find").querySelector(".hint").textContent="Search commits and files"
}
for (const [id,glyph] of Object.entries({menu:"menu",theme:"moon",info:"info",glass:"search",searchIcon:"search",offline:"disk"})) $(id).prepend(icon(glyph))
$("find").firstElementChild.append(icon("search"))
$("menu").onclick=()=>drawer($("scrim").hidden)
$("scrim").onclick=()=>drawer(false)
$("theme").onclick=()=>{
  const dark=document.body.classList.toggle("dark")
  $("theme").replaceChildren(icon(dark?"sun":"moon"))
  $("theme").setAttribute("aria-pressed",String(dark))
}
$("info").onclick=$("offline").onclick=about
$("find").onclick=()=>search()
for (const [prefix,name] of [["","History"],["@","@ Symbols"],[":",": Source"],["~","~ Edits"]]) {
  const b=action("scope",name,()=>{
    $("search").value=prefix+$("search").value.replace(/^(?:[@:]|~[+-]?)/,"")
    find()
    $("search").focus()
  })
  $("searchScopes").append(b)
}
$("search").oninput=find
$("filter").oninput=()=>paths()
document.querySelectorAll(".close").forEach(b=>{
  b.append(icon("close"))
  b.onclick=()=>b.closest("dialog").close()
})
document.addEventListener("keydown",event=>{
  if (event.altKey || event.ctrlKey || event.metaKey) return
  if ($("searchBox").open) {
    const results=[...$("matches").querySelectorAll("button")]
    const i=results.indexOf(document.activeElement)
    if (event.key==="Enter" && event.target===$("search")) results[0]?.click()
    if (event.key==="ArrowDown" || event.key==="ArrowUp") {
      event.preventDefault()
      const next=i+(event.key==="ArrowDown"?1:-1)
      if (next<0) $("search").focus()
      else results[next]?.focus()
    }
    return
  }
  if ($("details").open) return
  if (event.key==="Escape") {
    drawer(false)
    if (expanded) focusFile()
  }
  if (event.target.matches?.("input,select,textarea")) return
  if (event.key==="j" || event.key==="k") {
    event.preventDefault()
    stepPath(event.key==="j"?1:-1)
  }
  if (event.key==="/") {
    event.preventDefault()
    search()
  }
})
window.addEventListener("hashchange",draw)
draw()

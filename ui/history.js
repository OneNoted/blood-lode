function scopeIndices(release) {
  return release.focus?release.focus.members:release.commits.map((_,i)=>i)
}
function historyRail() {
  const nav=$("timeline")
  nav.replaceChildren()
  $("coverage").textContent=reviewing?"":count(releases.length)+" of "+count(report.total_releases)
  releases.forEach((r,i)=>{
    const row=put("div","stone")
    const current=i===state.r
    const btn=action("release"+(current?" current":""),"",()=>navigate(i,state.tab==="Notes"?"Notes":"Changes"))
    btn.append(put("b","",label(r)),put("time","",stamp(r,false)))
    btn.title=label(r)+" · "+stamp(r)+" · "+r.subject
    const relevant=scopeIndices(r)
    if (report.scope) {
      btn.classList.toggle("untouched",!relevant.length)
      btn.title+=" · "+unit(relevant.length,"commit")+" affecting "+report.scope
    }
    if (current) btn.setAttribute("aria-current","true")
    row.append(btn)
    nav.append(row)
    if (!current) return
    const box=put("div","steps")
    const active=state.tab==="Commits"?state.f:state.c
    const visible=new Set(relevant.slice(0,5))
    if (active>=0) visible.add(active)
    r.commits.forEach((c,j)=>{
      if (!visible.has(j)) return
      const step=action("step"+(j===active?" selected":""),"",()=>openCommit(i,j),"commit")
      step.append(put("span","",c.subject || short(c.id)))
      step.title=short(c.id)+" · "+c.subject
      box.append(step)
    })
    if (r.commits.length>visible.size) box.append(action("more","All "+unit(r.commits.length+r.hidden,"commit"),()=>navigate(i,"Commits")))
    row.append(box)
  })
  nav.querySelector(".current")?.scrollIntoView({block:"nearest",inline:"center"})
}
function cInScope(release,index) {
  return release.commits[index].changes.files.length>0
}
function chart() {
  if (reviewing) return comparisonSummary()
  const bars=$("bars")
  bars.replaceChildren()
  const points=report.activity
  if (!points.length) {
    $("caption").textContent=report.scope?"No edits to this path":"No activity"
    return
  }
  const caption=$("caption")
  const total=points.reduce((sum,p)=>sum+p.samples,0)
  const reset=()=>caption.replaceChildren(report.scope?"Path activity":"Commit activity",put("span","",unit(total,"commit")))
  reset()
  const max=Math.sqrt(Math.max(1,...points.flatMap(p=>[p.added,p.removed])))
  const size=(n,h)=> n?Math.max(3,Math.sqrt(n)/max*h)+"%":"0"
  points.forEach(p=>{
    const r=releases[p.release]
    const c=r.commits[p.first]
    const active=p.release===state.r && (state.c===-1 || state.c>=p.first && state.c<p.stop && (!report.scope || cInScope(r,state.c)))
    const single=p.samples===1
    const b=action("sample"+(active?" active":""),"",()=>single?openCommit(p.release,p.first):navigate(p.release,"Commits",-1,p.first))
    b.style.setProperty("--added",size(p.added,55))
    b.style.setProperty("--removed",size(p.removed,39))
    if (!p.added && !p.removed) b.style.setProperty("--added","2px")
    b.title=label(r)+" · "+(single?c.subject:unit(p.samples,"commit"))+" (+"+p.added+" −"+p.removed+")"
    b.setAttribute("aria-label",b.title)
    b.onmouseenter=b.onfocus=()=>caption.replaceChildren(label(r)+" · "+(single?short(c.id):unit(p.samples,"commit")),volume(p))
    b.onmouseleave=b.onblur=reset
    bars.append(b)
  })
  const first=points.at(-1),last=points[0]
  $("oldest").textContent=stamp(releases[last.release].commits[last.stop-1])
  $("latest").textContent=stamp(releases[first.release].commits[first.first])
}
function overview() {
  const r=entry(), item=scope()
  const id=$("identity")
  const tag=put("span","tag",label(r))
  tag.prepend(icon("tag"))
  id.replaceChildren(tag)
  if (state.c>=0) id.append(action("back",reviewing?"Endpoint":"Release",()=>navigate(state.r),"back"))
  if (state.c>=0) id.append(action("back","Details",()=>navigate(state.r,"Commits",-1,state.c)))
  id.append(put("time","",stamp(item)),copy(item.id))
  $("subject").textContent=item.subject || short(item.id)
  $("subject").title=item.subject
  const changes=item.changes
  const base=state.c>=0?item.parents[0]:r.base
  const from=reviewing && state.c===-1 && comparison.mode==="direct"?releases[1-state.r]:releases.find(x=>x.id===base)
  const info=$("summary")
  info.replaceChildren(put("span","",base?"From "+(from?label(from):short(base)):"Initial tree"),"·",put("span","",unit(changes.files.length,"file")+" changed"),volume(changes))
  if (report.scope) {
    const path=put("span","limitedPath",report.scope)
    path.title="Selected path · "+report.scope
    info.prepend(path)
  }
  if (changes.unavailable) info.append(put("span","",count(changes.unavailable)+" uncounted"))
  document.title=report.title+" · "+label(r)+" · Lode"
  $("tabs").replaceChildren()
  modes.forEach((name,i)=>{
    const b=action("tab"+(state.tab===name?" current":""),name,()=>navigate(state.r,name,i===0?state.c:-1,i===1 && state.c>=0?state.c:""),["diff","clock","code","tag","file"][i])
    if (name!=="Notes") b.append(put("span","badge",count([changes.files.length,r.commits.length+r.hidden,r.files.length,report.symbols[state.r].events.length][i])))
    if (name===state.tab) b.setAttribute("aria-current","page")
    $("tabs").append(b)
  })
  if (reviewing && state.c<0 && r.tags.length) {
    const tags=put("span","tagNames",r.tags.join(" · "))
    tags.title=tags.textContent
    id.append(tags)
  }
  chart()
}
function filters() {
  const notes=state.tab==="Notes"
  $("index").classList.toggle("contents",notes)
  document.querySelector(".filter").hidden=notes
  if (notes) {
    $("paths").setAttribute("aria-label","Release contents")
    $("options").replaceChildren()
    return notePaths()
  }
  const kind=state.tab==="Commits" || state.tab==="Symbols"?state.tab:"Files"
  $("filter").placeholder="Filter "+kind.toLowerCase()
  $("paths").setAttribute("aria-label",kind)
  const opts=$("options")
  opts.replaceChildren()
  if (state.tab==="Source" && entry().languages.length>1) {
    const select=put("select")
    select.setAttribute("aria-label","Language")
    select.add(new Option("All languages",""))
    entry().languages.forEach(l=>select.add(new Option(l.name+" · "+unit(l.files,"file"),l.name)))
    select.value=language
    select.onchange=()=>{
      language=select.value
      paths()
    }
    opts.append(select)
  }
  paths(true)
}
function fileName(f) {
  const path=f.path||f.prior
  const slash=path.lastIndexOf("/")
  const name=put("span","filename",path.slice(slash+1))
  if (slash>=0) name.append(put("small","",path.slice(0,slash)))
  name.title=path
  return name
}
function matchingPaths() {
  const q=$("filter").value.trim().toLowerCase()
  const matches=[]
  items().forEach((item,i)=>{
    if (language && language!==item.lang) return
    if (q && ![item.path,item.prior,item.subject,item.id,item.kind,item.name].join(" ").toLowerCase().includes(q)) return
    matches.push(i)
  })
  return matches
}
function stepPath(direction) {
  if (state.tab==="Notes") return
  const indices=matchingPaths()
  const pos=indices.indexOf(state.f)
  const next=pos<0?(direction>0?0:indices.length-1):pos+direction
  if (next>=0 && next<indices.length) selectFile(indices[next])
}
function paths(scroll=false,page=0) {
  const nav=$("paths")
  nav.replaceChildren()
  const q=$("filter").value.trim()
  const list=items(),matches=matchingPaths()
  const size=180
  if (scroll) page=Math.floor(Math.max(0,matches.indexOf(state.f))/size)
  const start=page*size
  function pageLink(previous) {
    const target=previous?page-1:page+1
    const label=(previous?"Previous":"Next")+" · "+(target*size+1)+"–"+Math.min((target+1)*size,matches.length)+" of "+count(matches.length)
    return action("pageLink",label,()=>{
      paths(false,target)
      const rows=nav.querySelectorAll(".path")
      const edge=previous?rows[rows.length-1]:rows[0]
      edge?.focus()
      edge?.scrollIntoView({block:"nearest",inline:"nearest"})
    })
  }
  if (page) nav.append(pageLink(true))
  for (const i of matches.slice(start,start+size)) {
    const item=list[i]
    const b=action("path"+(i===state.f?" selected":""),"",()=>selectFile(i))
    if (state.tab==="Source") b.append(icon("file"),fileName(item))
    else if (state.tab==="Symbols") {
      const title=put("span","filename",item.name)
      title.append(put("small","",item.kind+" · "+eventNames[item.code]))
      b.append(put("span","status "+item.code[0],item.code),title)
    } else if (state.tab==="Commits") {
      const title=put("span","filename",item.subject)
      title.append(put("small","",short(item.id)+" · "+stamp(item,false)))
      const diagram=entry().diagram
      if (!q && diagram && diagram.width<=8) {
        b.classList.add("routed")
        b.append(trackGraphic(diagram,i),title)
      } else b.append(icon("commit"),title)
      if (item.tags.length) title.append(put("small","ref",item.tags.join(" · ")))
    } else {
      const code=item.code[0]
      const status=put("span","status "+code,code)
      status.title=({A:"Added",D:"Deleted",M:"Modified",R:"Renamed",T:"Type changed"})[code]||item.code
      b.append(status,fileName(item))
      if (item.added+item.removed) b.append(volume(item))
    }
    if (i===state.f) b.setAttribute("aria-current","true")
    nav.append(b)
  }
  if (start+size<matches.length) nav.append(pageLink(false))
  else if (state.tab==="Commits" && entry().hidden) nav.append(put("p","quiet",unit(entry().hidden,"older commit")+" not in this page"))
  if (!scroll) nav.scrollTop=nav.scrollLeft=0
  if (!nav.childElementCount) nav.append(put("p","quiet",items().length?"No matches":"Nothing here"))
  if (scroll) nav.querySelector(".selected")?.scrollIntoView({block:"nearest",inline:"center"})
}
function trackGraphic(diagram,index) {
  const shape=diagram.rows[index]
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg")
  const width=diagram.width*12+4
  svg.setAttribute("class","track")
  svg.setAttribute("preserveAspectRatio","none")
  svg.setAttribute("viewBox","0 0 "+width+" 56")
  svg.setAttribute("aria-hidden","true")
  svg.style.width=width+"px"
  const x=i=>i*12+8
  const colors=["var(--violet)","var(--up)","var(--down)","var(--blue)","var(--literal)"]
  function path(d,lane,cut=false) {
    const p=document.createElementNS(svg.namespaceURI,"path")
    p.setAttribute("d",d)
    p.setAttribute("fill","none")
    p.setAttribute("stroke",colors[lane%colors.length])
    p.setAttribute("stroke-width","1.8")
    if (cut) p.setAttribute("stroke-dasharray","3 3")
    svg.append(p)
  }
  for (const n of shape.passing) path("M"+x(n)+" 0v56",n)
  const center=x(shape.lane)
  if (shape.incoming) path("M"+center+" 0v28",shape.lane)
  for (const edge of shape.edges) {
    const end=x(edge.lane)
    path("M"+center+" 28 C"+center+" 43 "+end+" 41 "+end+" 56",edge.joins?shape.lane:edge.lane,!edge.target)
  }
  const dot=document.createElementNS(svg.namespaceURI,"circle")
  dot.setAttribute("cx",center)
  dot.setAttribute("cy",28)
  dot.setAttribute("r",shape.edges.length>1?5:3.5)
  dot.setAttribute("fill",shape.edges.length>1?"var(--paper)":colors[shape.lane%colors.length])
  dot.setAttribute("stroke",colors[shape.lane%colors.length])
  dot.setAttribute("stroke-width","1.8")
  svg.append(dot)
  return svg
}
function relationLinks(title,ids) {
  const row=put("div","parents")
  row.append(title)
  for (const id of ids) {
    const location=addresses.get(id)
    if (!location) {
      row.append(copy(id))
      continue
    }
    const b=action("link",short(id),()=>navigate(location.r,"Commits",-1,location.c))
    b.title=location.item.subject
    row.append(b)
  }
  return row
}
function comparisonSummary() {
  const panel=$("activity")
  panel.classList.add("comparison")
  panel.replaceChildren()
  const caption=put("figcaption","",comparison.mode==="direct"?"Direct comparison":"From merge base")
  caption.append(put("span","",count(comparison.common)+" shared"))
  panel.append(caption)
  for (const [i,r] of releases.entries()) {
    const b=action("endpoint"+(i===state.r?" current":""),"",()=>navigate(i),"commit")
    b.append(put("strong","",label(r)),put("span","",unit(r.commits.length,"commit")+" only here"))
    b.title="Show "+label(r)+" · "+r.id
    panel.append(b)
  }
  const base=put("div","forks")
  if (!comparison.bases.length) base.textContent="No shared history"
  else {
    base.append(comparison.bases.length===1?"Merge base":unit(comparison.bases.length,"merge base"))
    for (const id of comparison.bases.slice(0,2)) base.append(copy(id))
  }
  panel.append(base)
}
function notePaths() {
  const box=$("paths")
  box.replaceChildren()
  const card=report.notes[state.r]
  const pack=card.package
  if (pack.current) {
    const info=put("section","package")
    info.append(put("h2","",pack.current.name))
    const version=pack.current.version||"Unversioned"
    info.append(put("strong","",version))
    if (pack.prior?.version && pack.change!=="same") {
      info.append(put("small","",pack.change+" from "+pack.prior.version))
    }
    const deps=pack.current.dependencies
    if (deps.length) {
      info.append(put("h3","","Dependencies"),put("p","",deps.join(", ")))
      for (const added of pack.added) info.append(put("p","plus","+ "+added))
    }
    for (const removed of pack.removed) info.append(put("p","minus","− "+removed))
    const file=entry().files.findIndex(f=>f.path==="package.blood")
    if (file!==-1) info.append(action("link","Manifest",()=>navigate(state.r,"Source",-1,file),"file"))
    box.append(info)
  }
  if (card.origin==="commits") {
    box.append(put("p","quiet","No matching release note. Showing commit subjects."))
    return
  }
  box.append(action("noteSource","Read source",()=>navigate(state.r,"Source",-1,card.file,"diff",card.blocks[state.f]?.line||1),"code"))
  for (const [i,block] of card.blocks.entries()) {
    if (block.kind!=="heading") continue
    const button=action("path chapter"+(i===state.f?" selected":""),block.text,()=>selectFile(i))
    button.title=block.text
    box.append(button)
  }
}
function inlineText(node,text) {
  const pieces=text.replace(/!?\[([^\]]*)\]\([^)\s]*\)/g,"$1").split(/(`[^`]+`|\*\*[^*]+\*\*)/g)
  pieces.forEach((s,i)=>{
    if (i%2===0) node.append(s)
    else if (s.startsWith("`")) node.append(put("code","",s.slice(1,-1)))
    else node.append(put("strong","",s.slice(2,-2)))
  })
}
function showNotes() {
  const card=report.notes[state.r]
  const article=put("article","releaseNotes")
  const content=put("div","bodyText")
  article.append(content)
  $("view").append(article)
  if (card.package.mismatch) content.append(put("p","caution",card.package.tag+" differs from package version "+card.package.current.version+"."))
  if (card.origin==="commits") {
    content.append(put("h2","","Commits in "+label(entry())))
    const relevant=scopeIndices(entry())
    if (!relevant.length) content.append(put("p","",report.scope?"No commits touched this path.":"No unique commits in this view."))
    for (const i of relevant) {
      const c=entry().commits[i]
      const b=action("revision","",()=>openCommit(state.r,i),"commit")
      const text=put("span","versionLabel",c.subject)
      text.append(put("small","",stamp(c)+" · "+short(c.id)))
      b.append(text)
      content.append(b)
    }
    return
  }
  const link=action("link",entry().files[card.file].path,()=>navigate(state.r,"Source",-1,card.file,"diff",card.blocks[state.f]?.line||1),"file")
  content.append(link)
  const tags={heading:"h2",bullet:"li",ordered:"p",paragraph:"p",code:"pre",quote:"blockquote"}
  let list,focus
  card.blocks.forEach((block,i)=>{
    const node=put(tags[block.kind]||"p",block.kind+" depth"+block.level)
    if (block.kind==="code") node.textContent=block.text
    else inlineText(node,block.text)
    if (block.kind==="bullet") {
      if (!list) {
        list=put("ul")
        content.append(list)
      }
      list.append(node)
    } else {
      list=null
      content.append(node)
    }
    if (i===state.f) focus=node
  })
  if (card.limited) content.append(put("p","caution","This excerpt ends here. Open the source file to continue reading."))
  if (state.f && focus) focus.scrollIntoView({block:"start"})
}

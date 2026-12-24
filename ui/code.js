const unavailable={
  same:"The file content is identical.",
  masked:"Line comparisons are unavailable for redacted text.",
  binary:"This file contains binary data.",
  large:"This file exceeds the preview limit.",
  capacity:"The catalog has reached its source budget.",
  module:"This entry points to a submodule commit.",
  empty:"No file on this side."
}
function highlight(node,text,lang) {
  if (lang!=="Blood" || text.length>1200) {
    node.textContent=text
    return
  }
  const parts=text.split(/("(?:[^"\\]|\\.)*"|\/\/.*|\b(?:fn|while|loop|if|else|let|mut|move|view|needs|fails|fail|return|match|is|struct|enum|trait|impl|type|const|service|layer|provide|try|catch|defer|pub|priv|test|namespace|assert|in|for|break|continue|true|false)\b|\b(?:u\d+|i\d+|bool|str|[A-Z]\w*)\b|\b\d+\w*\b)/g)
  parts.forEach((s,i)=>{
    if (i%2===0) node.append(s)
    else node.append(put("span",s.startsWith("//")?"note":/^["0-9]/.test(s)?"literal":/^[A-Z]|^[iu]\d|str$|bool$/.test(s)?"type":"keyword",s))
  })
}
function lines(body) {
  if (!body.text) return []
  const values=body.text.replace(/\r?\n$/,"").split("\n")
  return values.map((value,i)=>i===values.length-1?value:value.replace(/\r$/,""))
}
function line(a,b,value,kind,lang) {
  const row=put("div","line "+kind)
  if (a!==null) row.append(put("span","number",a))
  row.append(put("span","number",b))
  const code=put("span","token")
  highlight(code,value,lang)
  row.append(put("span","mark",kind==="addition"?"+":kind==="deletion"?"−":""),code)
  return row
}
function tipVersion() {
  return report.history.versions[state.r][state.f]
}
function locateVersion(index) {
  const node=report.history.nodes[index]
  const release=releases[node.release]
  const commit=release.commits[node.commit]
  return {node,release,commit,file:commit.changes.files[node.change]}
}
function sourceTools(file) {
  const group=put("div","sides")
  for (const [mode,label] of [["diff","File"],["blame","Blame"],["history","History"]]) {
    const b=action("side"+(state.side===mode?" chosen":""),label,()=>navigate(state.r,state.tab,-1,state.f,mode,state.line))
    b.disabled=mode==="blame" && !bodies[file.source].lines
    group.append(b)
  }
  return group
}
function strataPicture(versions) {
  const names="http://www.w3.org/2000/svg"
  const picture=document.createElementNS(names,"svg")
  const first=Math.max(0,versions.length-400),shown=versions.slice(first)
  const width=1000,height=240,step=width/shown.length
  const scale=Math.min(12,height/Math.max(1,...shown.map(version=>version.size)))
  const layers=new Map()
  shown.forEach((version,i)=>{
    const older=versions[first+i-1]??NOTHING_YET
    const x=i*step,bend=x+Math.min(step,60),middle=(x+bend)/2
    const before=line=>(height-(older.size-line)*scale).toFixed(1),after=line=>(height-(version.size-line)*scale).toFixed(1)
    for (const {born,a,b} of strataBetween(older,version)) {
      const curve="M"+[x,before(a[0])]+"C"+[middle,before(a[0]),middle,after(b[0]),bend,after(b[0])]+"H"+(x+step)+"V"+after(b[1])+"H"+bend+"C"+[middle,after(b[1]),middle,before(a[1]),x,before(a[1])]+"z"
      layers.set(born,(layers.get(born)??"")+curve)
    }
  })
  for (const [born,curve] of layers) {
    const layer=document.createElementNS(names,"path")
    const title=document.createElementNS(names,"title")
    layer.setAttribute("d",curve)
    layer.style.fill=born<0?"var(--graph)":"var(--layer"+born%11+")"
    title.textContent=versions[born]?versions[born].subject+" · "+stamp(versions[born]):"Earlier than this export"
    layer.append(title)
    if (versions[born]) layer.onclick=versions[born].open
    picture.append(layer)
  }
  picture.setAttribute("viewBox","0 0 "+width+" "+height)
  picture.setAttribute("preserveAspectRatio","none")
  picture.setAttribute("class","strata")
  picture.setAttribute("role","img")
  picture.setAttribute("aria-label","The versions of the file from left to right. Each coloured layer is the lines one commit wrote.")
  return picture
}
function showVersions() {
  const pane=put("article","commitView")
  const heading=put("h2","","First-parent history")
  pane.append(heading)
  const versions=strataOf(report,tipVersion()).map(version=>{
    const {node}=locateVersion(version.node)
    return {...version,open:()=>navigate(node.release,"Changes",node.commit,node.change)}
  })
  if (versions.some(version=>version.size)) pane.append(strataPicture(versions))
  let index=tipVersion()
  while (index) {
    const {node,commit,file,release}=locateVersion(index)
    const row=action("revision","",()=>navigate(node.release,"Changes",node.commit,node.change))
    const code=put("span","status "+node.code[0],node.code)
    const text=put("span","versionLabel",commit.subject)
    text.append(put("small","",short(commit.id)+" · "+stamp(commit)+" · "+label(release)))
    text.append(put("small","original",file.path))
    row.append(code,text)
    pane.append(row)
    index=node.previous
  }
  const msg=tipVersion()?"Select a revision to open its patch. A number after R says how much of the file stayed the same.":"No tracked changes for this path in the included first-parent history."
  pane.append(put("p","quiet",msg))
  $("view").append(pane)
}
function originCell(stripe,offset) {
  if (!stripe?.revision) {
    const unknown=put("span","credit unknown","—")
    unknown.title="Earlier than this export, unavailable or filtered."
    return unknown
  }
  const {node,commit,file}=locateVersion(stripe.revision)
  const number=stripe.line+offset+1
  const b=action("credit",short(commit.id),()=>navigate(node.release,"Changes",node.commit,node.change,"after",number))
  b.title=commit.subject+" · "+stamp(commit)+" · "+file.path+" line "+number
  b.setAttribute("aria-label",b.title)
  b.style.setProperty("--origin",String(stripe.revision*97%360))
  return b
}
function* source(body,lang) {
  const values=lines(body)
  const blame=state.tab==="Source" && state.side==="blame"
  const stripes=blame?report.history.nodes[tipVersion()].stripes:[]
  let index=0,base=0
  const first=(state.line>650 && state.line<=values.length)?state.line-101:0
  if (first) yield action("load","Show from the start",()=>navigate(state.r,state.tab,state.c,state.f,state.side))
  for (let n=first;n<values.length;n++) {
    const row=line(null,n+1,values[n],"plain",lang)
    if (blame) {
      while (index<stripes.length && n>=base+stripes[index].count) base+=stripes[index++].count
      row.prepend(originCell(stripes[index],n-base))
    }
    const label=row.querySelector(".number")
    const number=action("number anchor",String(n+1),()=>navigate(state.r,state.tab,state.c,state.f,state.side,n+1))
    number.title="Link to line "+(n+1)
    label.replaceWith(number)
    if (n+1===state.line) row.classList.add("target")
    yield row
  }
  if (body.text && !body.text.endsWith("\n")) yield put("div","eof","No newline at end of file")
}
function showCode(stream) {
  const pane=put("div","pane")
  pane.tabIndex=0
  const listing=put("div",state.side==="split"?"listing split":"listing")
  pane.append(listing)
  $("view").append(pane)
  const more=action("load","Show more lines",()=>append(700))
  function append(n) {
    more.remove()
    const batch=document.createDocumentFragment()
    for (let i=0;i<n;i++) {
      const row=stream.next()
      if (row.done) break
      batch.append(row.value)
      if (i===n-1) batch.append(more)
    }
    listing.append(batch)
  }
  append(700)
  listing.querySelector(".target")?.scrollIntoView({block:"center"})
}
function integrationTrail(commit) {
  const box=put("details","trail")
  const direct=commit.id===commit.arrival.entry
  const prefix=direct?"First-parent commit":"Integrated by "+short(commit.arrival.entry)
  box.append(put("summary","",prefix+" · "+unit(commit.arrival.steps,"step")+" from "+label(entry())))
  box.ontoggle=()=>{
    if (!box.open || box.childElementCount>1) return
    const route=[]
    for (let at=commit;at;at=addresses.get(at.arrival.child)?.item) route.push(at)
    const list=put("ol")
    for (let i=route.length-1;i>=0;i--) {
      const current=route[i]
      const location=addresses.get(current.id)
      const row=put("li",current.id===commit.arrival.entry?"landing":"")
      const edge=current.arrival.arm?"Parent "+current.arrival.arm:"Tip"
      const button=action("trailStep","",()=>navigate(location.r,"Commits",-1,location.c))
      button.append(put("small","",edge),put("code","",short(current.id)),put("span","",current.subject))
      if (!i) button.setAttribute("aria-current","true")
      row.append(button)
      list.append(row)
    }
    box.append(list)
  }
  return box
}
function commitView(c) {
  const pane=put("article","commitView")
  const h=put("header")
  h.append(icon("commit"),copy(c.id),put("time","",stamp(c)))
  pane.append(h,put("h2","",c.subject))
  if (c.tags.length) pane.append(put("p","tag",c.tags.join(" · ")))
  pane.append(relationLinks(c.parents.length>1?"Merge parents":c.parents.length?"Parent":"Root commit",c.parents))
  const next=children.get(c.id) || []
  if (next.length) pane.append(relationLinks(next.length>1?"Children":"Child",next))
  if (c.parents.length>1) pane.append(put("p","coverage","Patch against first parent "+short(c.parents[0])))
  if (c.arrival.steps>0) pane.append(integrationTrail(c))
  const total=put("div","total",unit(c.changes.files.length,"file")+" changed")
  total.append(volume(c.changes),action("primary","View changes",()=>openCommit(state.r,state.f)))
  pane.append(total)
  c.changes.files.forEach((f,i)=>{
    const row=action("changed","",()=>navigate(state.r,"Changes",state.f,i))
    row.append(put("span","status "+f.code[0],f.code[0]),put("span","filePath",f.path||f.prior),["same","text"].includes(f.status)?volume(f):put("small","badge",f.status))
    pane.append(row)
  })
  $("view").append(pane)
}
function pathState(view) {
  const panel=put("section","commitView pathState")
  const release=entry()
  const messages={
    absent:"This path is absent from both snapshots.",
    unchanged:"The selected files are unchanged.",
    reverted:"The selected files changed and returned to their starting state.",
    changed:"This version contains changes to the selected path.",
    removed:"The selected files were removed."
  }
  const specific=state.c>=0
  panel.append(put("h2","",specific?"This commit left the path unchanged.":messages[release.focus.status]))
  panel.append(put("p","",report.scope))
  if (release.files.length) panel.append(action("primary","Browse files",()=>navigate(state.r,"Source"),"code"))
  if (release.focus.members.length) {
    const first=release.focus.members[0]
    panel.append(action("link","View a change here",()=>openCommit(state.r,first),"diff"))
  }
  if (!reviewing) {
    for (const step of [1,-1]) {
      for (let i=state.r+step;i>=0 && i<releases.length;i+=step) {
        const other=releases[i]
        if (!other.focus.members.length) continue
        const msg=(step>0?"Earlier edits in ":"Later edits in ")+label(other)
        panel.append(action("link",msg,()=>navigate(i),"tag"))
        break
      }
    }
  }
  view.append(panel)
}
function details() {
  const view=$("view")
  view.replaceChildren()
  if (state.tab==="Notes") return showNotes()
  const file=items()[state.f]
  if (state.tab==="Symbols") {
    if (file) return reviewSymbol(file)
    const skipped=report.symbols[state.r].skipped
    view.append(put("p","quiet","No Blood declaration changes recorded for this release."+(skipped?" "+unit(skipped,"file")+" skipped.":"")))
    return
  }
  if (!file) {
    if (report.scope && (state.tab==="Changes" || state.tab==="Source")) return pathState(view)
    view.append(put("p","quiet",state.tab==="Changes"?"No tree changes in this comparison.":reviewing && state.tab==="Commits"?"All commits here are shared with the other endpoint.":"No entries in this snapshot."))
    return
  }
  if (state.tab==="Commits") return commitView(file)
  const toolbar=put("header","tools")
  const path=file.prior && file.path && file.prior!==file.path ? file.prior+" → "+file.path : file.path||file.prior
  const title=put("strong","filePath",path)
  title.title=path
  toolbar.append(icon("file"),title)
  const isChange=state.tab==="Changes"
  if (isChange) {
    const group=put("div","sides")
    for (const [key,label,ok] of [["diff","Diff",true],["before","Before",file.from],["after","After",file.to],["split","Split",file.hunks.length]]) {
      const b=action("side"+(state.side===key?" chosen":""),label,()=>navigate(state.r,state.tab,state.c,state.f,key,patchTarget(file,key)))
      b.disabled=!ok
      group.append(b)
    }
    toolbar.append(group)
  } else toolbar.append(sourceTools(file))
  const toggle=control(expanded?"Exit focus":"Focus file",focusFile,expanded?"shrink":"expand")
  toolbar.append(toggle)
  view.append(toolbar)
  const meta=put("div","meta")
  view.append(meta)
  if (isChange && file.to) {
    const target=entry().files.findIndex(f=>f.path===file.path && f.source===file.to)
    if (target!==-1) meta.append(action("link jump","Source",()=>navigate(state.r,"Source",-1,target)))
  }
  if (isChange && ["diff","split"].includes(state.side)) {
    meta.append(put('span','',file.lang))
    if (file.from && file.to && file.prior_mode!==file.mode) meta.append(file.prior_mode+" → "+file.mode)
    else meta.append(file.to?file.mode:file.prior_mode)
    meta.append(volume(file))
    if (file.hunks.length>1) meta.append(hunkPicker(file))
    if (file.hunks.length) return showCode(changes(file))
    view.append(put("p","quiet",unavailable[file.status]||"No changed lines available."))
  } else {
    const b=bodies[isChange?(state.side==="before"?file.from:file.to):file.source]
    meta.append(...[file.lang,state.side==="before"?file.prior_mode:file.mode,unit(b.bytes,"byte")].map(s=>put("span","",s)))
    if (b.lines) meta.append(put("span","",unit(b.lines,"line")))
    if (b.redacted) meta.append(unit(b.redacted,"line")+" redacted")
    if (b.id) meta.append(copy(b.id))
    if (!isChange) outlinePicker(meta,file)
    if (!isChange && state.side==="history") return showVersions()
    if (b.text) return showCode(source(b,file.lang))
    view.append(put("p","quiet",unavailable[b.status]||"Empty file."))
  }
}
function focusFile() {
  expanded=!expanded
  document.body.classList.toggle("expanded",expanded)
  const b=document.querySelector(".tools .icon")
  if (b) {
    b.replaceChildren(icon(expanded?"shrink":"expand"))
    b.title=expanded?"Exit focus":"Focus file"
    b.setAttribute("aria-label",b.title)
  }
}
const eventNames={A:"Added",D:"Removed",M:"Body changed",S:"Signature changed",R:"Moved",RM:"Moved and edited",RS:"Moved and redefined"}
function reviewSymbol(event) {
  const panel=put("article","commitView")
  const skipped=report.symbols[state.r].skipped
  panel.append(put("h2","",event.name))
  const header=put("div","parents")
  header.append(put("span","status "+event.code[0],event.code),event.kind+" · "+eventNames[event.code])
  panel.append(header)
  if (skipped) panel.append(put("p","coverage",unit(skipped,"file")+" skipped because an outline was unavailable."))
  for (const before of [true,false]) {
    const place=before?event.before:event.after
    if (!place) continue
    const {file:index,line:start}=place
    const file=entry().changes.files[index]
    const path=before?file.prior:file.path
    const id=before?file.from:file.to
    const d=report.outlines[id]?.items.find(d=>d.line===start && d.name===event.name)
    const stop=d?.last||start
    const go=()=>navigate(state.r,"Changes",-1,index,before?"before":"after",start)
    const title=action("symbolLink","",go,"file")
    title.append(put("span","",before?"Before":"After"),put("strong","filePath",path+" · "+start+"–"+stop))
    panel.append(title)
    const pane=put("div","fragment")
    const code=put("div","listing")
    const text=lines(bodies[id])
    for (let n=start;n<=Math.min(start+79,stop);n++) code.append(line(null,n,text[n-1],"plain",file.lang))
    pane.append(code)
    panel.append(pane)
    if (stop-start>=80) panel.append(action("link","Open full declaration",go))
    panel.append(action("link","View file patch",()=>navigate(state.r,"Changes",-1,index)))
  }
  $("view").append(panel)
}
function outlinePicker(meta,file) {
  const index=report.outlines[file.source]
  if (file.lang!=="Blood" || !index?.items.length) return
  const picker=put("select","outline")
  picker.setAttribute("aria-label","Jump to definition")
  picker.add(new Option(unit(index.items.length,"symbol"),""))
  for (const d of index.items) {
    const option=new Option(d.kind+" "+d.name+" · "+d.line,d.line)
    option.title=d.signature
    option.selected=d.line===state.line
    picker.add(option)
  }
  picker.onchange=()=>navigate(state.r,state.tab,-1,state.f,state.side==="blame"?"blame":"diff",Number(picker.value))
  meta.append(picker)
}
const bytes=new TextEncoder()
const utf8=new TextDecoder("utf-8",{ignoreBOM:true})
function patchLine(file,a,b,text,kind,pair) {
  const split=state.side==="split"
  const row=split?line(null,a||b,text,kind,file.lang):line(a,b,text,kind,file.lang)
  const left=kind==="deletion" || kind==="context" && !b
  const numbers=row.querySelectorAll(".number")
  numbers.forEach((number,i)=>{
    const before=split?left:i===0
    const n=before?a:b
    if (!n) return
    const side=before?"before":"after"
    const button=action("number anchor",String(n),()=>navigate(state.r,state.tab,state.c,state.f,side,n))
    button.title="Open "+side+" line "+n
    number.replaceWith(button)
  })
  if (pair?.edits.length) {
    const node=row.querySelector(".token")
    const data=bytes.encode(text)
    let pos=0
    node.replaceChildren()
    const slice=(end,marked=false)=>{
      if (pos<end) {
        const part=put(marked?"mark":"span")
        highlight(part,utf8.decode(data.subarray(pos,end)),file.lang)
        node.append(part)
      }
      pos=end
    }
    for (const edit of pair.edits) {
      slice(left?edit.a:edit.b)
      slice(pos+(left?edit.drop:edit.add),true)
    }
    slice(data.length)
  }
  return row
}
function doubleLine(left,right) {
  const row=put("div","parallel")
  row.append(left||put("div","blank"),right||put("div","blank"))
  return row
}
function contextLine(file,a,b,value) {
  if (state.side!=="split") return patchLine(file,a,b,value,"context")
  const left=patchLine(file,a,"",value,"context")
  return doubleLine(left,patchLine(file,"",b,value,"context"))
}
function gap(file,a,b,end,values) {
  let first=a
  const label=()=> "Show "+unit(Math.min(80,end-first),"unchanged line")+(end-first>80?" of "+count(end-first):"")
  const button=action("gap",label(),()=>{
    const stop=Math.min(end,first+80)
    const rows=document.createDocumentFragment()
    while (first<stop) {
      rows.append(contextLine(file,first+1,b+first-a+1,values[first]))
      first++
    }
    button.before(rows)
    if (first===end) button.remove()
    else button.textContent=label()
  })
  return button
}
function patchTarget(file,mode) {
  if (!state.line || !["diff","split"].includes(mode)) return 0
  if (["diff","split"].includes(state.side)) return state.line
  const i=state.line-1
  const before=state.side==="before"
  const h=file.hunks.findIndex(h=>before?i>=h.left && i<h.end_left:i>=h.right && i<h.end_right)
  return h+1
}
function chooseHunk(i) {
  navigate(state.r,state.tab,state.c,state.f,state.side,i+1)
}
function hunkPicker(file) {
  const picker=put("select","outline")
  picker.setAttribute("aria-label","Jump to change")
  file.hunks.forEach((h,i)=>{
    const first=file.spans[h.first]
    const line=first.add?"new line "+(first.b+1):"old line "+(first.a+1)
    picker.add(new Option("Hunk "+(i+1)+" · "+line,String(i)))
  })
  picker.value=String(hunkStart(file))
  picker.onchange=()=>chooseHunk(Number(picker.value))
  return picker
}
function hunkStart(file) {
  return state.line>0 && state.line<=file.hunks.length?state.line-1:0
}
function* changes(file) {
  const before=bodies[file.from],after=bodies[file.to]
  const old=lines(before),now=lines(after)
  const start=hunkStart(file)
  const left=new Map(file.pairs.map(p=>[p.left,p]))
  const right=new Map(file.pairs.map(p=>[p.right,p]))
  const oldLines=before.text.split("\n"),newLines=after.text.split("\n")
  const ending=(values,i)=>i===values.length-1?"EOF":values[i].endsWith("\r")?"CRLF":"LF"
  function changed(i,negative) {
    const pair=negative?left.get(i):right.get(i)
    const row=negative?patchLine(file,i+1,"",old[i],"deletion",pair):patchLine(file,"",i+1,now[i],"addition",pair)
    if (pair) {
      const was=ending(oldLines,pair.left),next=ending(newLines,pair.right)
      if (was!==next) row.append(put("small","lineEnding",negative?was:next))
    }
    return row
  }
  const remove=i=>changed(i,true)
  const add=i=>changed(i,false)
  const split=state.side==="split"
  let a=0,b=0
  if (start) {
    yield action("gap","Show earlier hunks",()=>chooseHunk(0))
    a=file.hunks[start-1].end_left
    b=file.hunks[start-1].end_right
  }
  for (let k=start;k<file.hunks.length;k++) {
    const h=file.hunks[k]
    if (h.left>a) yield gap(file,a,b,h.left,old)
    const header="@@ −"+(h.left+(h.left<h.end_left?1:0))+","+(h.end_left-h.left)+" +"+(h.right+(h.right<h.end_right?1:0))+","+(h.end_right-h.right)+" @@"
    const link=action("hunk",header,()=>chooseHunk(k))
    link.title="Link to hunk "+(k+1)
    yield link
    a=h.left
    b=h.right
    for (let i=h.first;i<h.stop;i++) {
      const edit=file.spans[i]
      while (a<edit.a) yield contextLine(file,++a,b+1,now[b++])
      const endA=a+edit.drop,endB=b+edit.add
      if (split) {
        while (a<endA) {
          const pair=left.get(a)
          if (pair) {
            while (b<pair.right) yield doubleLine(null,add(b++))
            yield doubleLine(remove(a++),add(b++))
          } else yield doubleLine(remove(a++),null)
        }
        while (b<endB) yield doubleLine(null,add(b++))
      } else {
        while (a<endA) yield remove(a++)
        while (b<endB) yield add(b++)
      }
      const noLeft=edit.drop && a===old.length && !before.text.endsWith("\n")
      const noRight=edit.add && b===now.length && !after.text.endsWith("\n")
      if (noLeft || noRight) {
        const side=noLeft && noRight?"both versions":noLeft?"before":"after"
        yield put("div","eof","No newline at end of file · "+side)
      }
    }
    while (a<h.end_left) yield contextLine(file,++a,b+1,now[b++])
  }
  if (a<old.length) yield gap(file,a,b,old.length,old)
}

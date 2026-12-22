async function checkPage() {
  const all=selector=>[...document.querySelectorAll(selector)]
  const one=selector=>document.querySelector(selector)
  const check=(ok,name)=>{ if (!ok) throw new Error(name) }
  const click=async node=>{
    if (!node) throw new Error("Missing button")
    const updated=new Promise(resolve=>window.addEventListener("hashchange",resolve,{once:true}))
    const last=location.hash
    node.click()
    if (location.hash!==last) await updated
  }
  const enter=(selector,value)=>{
    const node=one(selector)
    node.value=value
    node.dispatchEvent(new Event("input"))
  }
  const fit=()=>{
    check(document.body.scrollWidth===innerWidth,"Page width")
    check(one(".mast").getBoundingClientRect().top===0,"Masthead")
    check(one("#view").clientHeight>=160,"File viewport")
  }
  check(!window.injected && !document.querySelector("img"),"Markup interpreted")
  check(one("#project").textContent==="<Rainfall>","Title markup")
  fit()
  check(all(".release").length===4,"Release count")
  check(all(".sample").length===7,"Chart count")
  check(all(".step").length===3,"Expanded release membership")
  check(one("#subject").textContent==="Report dry days","Subject")
  check(all(".addition").length===5 && all(".deletion").length===1,"Diff counts")
  check(one(".deletion .token").textContent.trim()==="tenths/10","Removed text")
  await click(all(".side")[1])
  check(all(".plain").length===9 && !one(".pane").textContent.includes("fn dry"),"Before")
  await click(all(".side")[2])
  check(all(".plain").length===13 && one(".pane").textContent.includes("fn dry"),"After")
  one(".tools .icon").click()
  check(one("#index").offsetWidth===0,"Focus mode")
  document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape"}))
  check(one("#index").offsetWidth>0,"Leave focus")
  await click(all(".tab")[1])
  check(all(".path").length===3 && all(".changed").length===1,"Commit selection")
  await click(all(".path")[1])
  await click(one(".changed"))
  check(all(".addition").length===1 && one("#subject").textContent.includes("Round"),"Commit patch")
  await click(one(".back"))
  check(all(".addition").length===5,"Release patch")
  await click(all(".tab")[2])
  check(all(".path").length===2,"Sources")
  enter("#filter","gauge")
  check(all(".path").length===1,"Filter")
  await click(one(".path"))
  check(one(".pane").textContent.includes("fn dry"),"Source")
  if (innerWidth<740) {
    one("#menu").click()
    check(one("#history").offsetWidth>0,"Show history")
  }
  await click(all(".release")[1])
  check(one("#subject").textContent.includes("Rename"),"Earlier release")
  one("#find").click()
  enter("#search","station.blood")
  check(all(".match").length===1,"File search")
  await click(one(".match"))
  check(one(".tag").textContent==="v1" && one(".pane").textContent.includes(">= 10"),"Search target")
  await click(all(".sample").at(-1))
  check(all(".addition").length===4,"Chart selection")
  one("#theme").click()
  check(document.body.classList.contains("dark"),"Dark theme")
  one("#info").click()
  check(one("#about").textContent.includes("7 of 7 commits"),"Export scope")
  one("#details .close").click()
  fit()
}
checkPage().then(()=>document.body.textContent="PASS explorer").catch(error=>document.body.textContent="FAIL "+error.stack)

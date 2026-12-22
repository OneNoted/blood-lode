import json
import os
from pathlib import Path
import subprocess
import tempfile

from fixture import Fixture
from rainfall import populate
from verify import lode, snapshot
from verify_catalog import private_fixture


def browser(root, page, code, size):
    test = root/"local.html"
    test.write_text(page.replace("</body>",f"<script>{code}</script></body>"))
    result = subprocess.run([
        os.environ.get("CHROMIUM","chromium"),"--headless","--disable-background-networking",
        "--no-first-run","--disable-extensions","--mute-audio","--disable-gpu",
        "--user-data-dir="+str(root/"profile"),"--window-size="+size,
        "--virtual-time-budget=3000","--dump-dom",test.as_uri()
    ],capture_output=True,timeout=25,env={**os.environ,"XDG_CONFIG_HOME":str(root),"CHROMIUM_USER_FLAGS":""})
    assert result.returncode==0,result.stderr[-500:]
    body = result.stdout.split(b"<body",1)[-1]
    assert body.split(b">",1)[1].split(b"</body>",1)[0].strip()==b"PASS explorer",body[:600]


def check(root):
    repo = Fixture(root/"rain",bare=True)
    populate(repo)
    before = snapshot(repo.path)
    page = lode("explore",repo.path,"HEAD","4","<Rainfall>").decode()
    data = page.split('type="application/json">',1)[1].split("</script>",1)[0]
    assert json.loads(data)==json.loads(lode("catalog",repo.path,"HEAD","4","<Rainfall>"))
    assert before==snapshot(repo.path)
    assert str(root) not in page and "river@example.invalid" not in page
    assert "<Rainfall>" not in page and "<script src=" not in page
    code = Path("tools/check_explorer.js").read_text()
    for size in ["1440,940","412,895"]:
        browser(root,page,code,size)
    station = Fixture(root/"station")
    station.populate()
    branch = lode("explore",station.path,"HEAD","4","Station").decode()
    browser(root,branch,"""
        const step = selector=>new Promise(resolve=>{
          window.addEventListener("hashchange",resolve,{once:true})
          document.querySelector(selector).click()
        })
        async function graphCheck() {
          await step(".tab:nth-child(2)")
          const lanes=document.querySelectorAll(".track")
          if (lanes.length!==2 || !lanes[0].querySelector("[stroke-dasharray]")) throw new Error("Missing edge")
          await step(".parents button:nth-of-type(2)")
          if (!document.querySelector(".commitView h2").textContent.includes("sample")) throw new Error("Wrong parent")
          await step(".parents + .parents button")
          if (!document.querySelector(".commitView h2").textContent.includes("Merge")) throw new Error("Wrong child")
          document.body.textContent="PASS explorer"
        }
        graphCheck().catch(e=>document.body.textContent=e.stack)
    ""","1220,820")
    review = lode("review",station.path,"v1","field/notes","Station","--merge-base").decode()
    browser(root,review,"""
        window.addEventListener("hashchange",()=>{
          const valid=document.querySelector(".tag").textContent==="v1"
            && document.querySelectorAll(".path").length===1
            && document.querySelector(".addition").textContent.includes("fn read")
            && document.querySelector(".comparison").textContent.includes("From merge base")
          document.body.textContent=valid?"PASS explorer":"FAIL endpoint"
        },{once:true})
        if (document.querySelectorAll(".path").length===5) document.querySelectorAll(".endpoint")[1].click()
    ""","1220,820")
    large = Fixture(root/"large",bare=True)
    data = large.blob(b"Rainfall\\n")
    tree = large.tree({f"site-{i:03}.txt":("100644",data) for i in range(510)})
    large.git("update-ref","refs/heads/main",large.commit("Survey sites",tree))
    browser(root,lode("explore",large.path).decode(),"""
        const all=s=>[...document.querySelectorAll(s)]
        const one=s=>document.querySelector(s)
        const wait=run=>new Promise(resolve=>{
          window.addEventListener("hashchange",resolve,{once:true})
          run()
        })
        async function pageCheck() {
          if (all(".path").length>200) throw new Error("Unbounded page")
          one(".pageLink").click()
          await wait(()=>one(".path").click())
          if (!one(".filePath").textContent.includes("180")) throw new Error("Page position")
          await wait(()=>document.dispatchEvent(new KeyboardEvent("keydown",{key:"k"})))
          if (!one(".filePath").textContent.includes("179")) throw new Error("Previous page")
          one("#filter").value="site-50"
          one("#filter").dispatchEvent(new Event("input"))
          if (all(".path").length!==10) throw new Error("Page-limited search")
          await wait(()=>document.dispatchEvent(new KeyboardEvent("keydown",{key:"j"})))
          if (!one(".filePath").textContent.includes("500")) throw new Error("Jump to match")
          document.body.textContent="PASS explorer"
        }
        pageCheck().catch(e=>document.body.textContent=e.stack)
    ""","1080,780")
    private = Fixture(root/"filtered")
    private_fixture(private)
    tip = private.oid("rev-parse","HEAD")
    hostile = "</script><script>window.injected=1</script>"
    content = private.blob(hostile.encode())
    tree = private.tree({"<img>":("100644",content)})
    commit = private.commit(hostile,tree,tip)
    private.git("update-ref","refs/heads/main",commit)
    page = lode("explore",private.path).decode()
    for hidden in [hostile,"staff@example.invalid","/home/demo/","/Users/demo/","Hidden body","<img>"]:
        assert hidden not in page
    browser(root,page,"""
        const valid = !window.injected && !document.querySelector("img")
          && document.getElementById("subject").textContent.includes("</"+"script>")
          && document.querySelector(".token").textContent.includes("window.injected=1")
        document.body.textContent=valid?"PASS explorer":"FAIL escaping"
    ""","1100,800")


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        check(Path(root).resolve())
    print("Release exploration, source, patches, filters and offline markup passed in isolated Chromium.")

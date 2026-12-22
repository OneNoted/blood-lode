import json
from pathlib import Path
import tempfile

from fixture import Fixture
from verify import lode, snapshot
from verify_explorer import browser


def make_history(repo):
    rows=[f"measure({i}, café, 12)\n" for i in range(160)]
    before=rows.copy()
    rows[0]="measure(0, 茶, 13)\n"
    rows.insert(1,"daybreak()\n")
    rows[2]="measure(1, café, 16)\n"
    rows[120]="measure(119, café, 12)\r\n"
    rows[122]="measure(121, café, 15)\n"
    rows[-1]="measure(159, café, 12)"
    parent=[]
    for tag,contents in [("v1",before),("v2",rows)]:
        data=repo.blob("".join(contents).encode())
        tree=repo.tree({"log.blood":("100644",data)})
        commit=repo.commit("Daily measurements "+tag,tree,*parent)
        parent=[commit]
        repo.git("tag",tag,commit)
    repo.git("update-ref","refs/heads/main",parent[0])


def verify_pair(left,right,pair):
    i=j=0
    for edit in pair["edits"]:
        a,b=edit["a"],edit["b"]
        assert a>=i and b>=j and left[i:a]==right[j:b]
        i,j=a+edit["drop"],b+edit["add"]
        assert i<=len(left) and j<=len(right)
        left[a:i].decode()
        right[b:j].decode()
    assert left[i:]==right[j:]


def verify(repo):
    before=snapshot(repo.path)
    a=repo.git("show","v1:log.blood").splitlines()
    b=repo.git("show","v2:log.blood").splitlines()
    report=json.loads(lode("catalog",repo.path))
    release=report["releases"][0]
    for patch in [release["changes"],release["commits"][0]["changes"]]:
        pairs=patch["files"][0]["pairs"]
        assert [(p["left"],p["right"]) for p in pairs]==[(0,0),(1,2),(119,120),(121,122),(159,160)]
        for p in pairs:
            verify_pair(a[p["left"]],b[p["right"]],p)
    words=lode("word-diff",repo.path,"v1","v2","log.blood").decode()
    assert words.splitlines()==[
        "M log.blood",
        "1:1  measure(0, [-café-]{+茶+}, [-12-]{+13+})",
        "+:2  daybreak()",
        "2:3  measure(1, café, [-12-]{+16+})",
        "120:121  measure(119, café, 12)[-LF-]{+CRLF+}",
        "122:123  measure(121, café, [-12-]{+15+})",
        "160:161  measure(159, café, 12)[-LF-]{+no newline+}"
    ],words
    assert not lode("word-diff",repo.path,"v1","v2","other")
    assert snapshot(repo.path)==before
    return lode("explore",repo.path).decode()


SCRIPT="""
const e=s=>document.querySelector(s)
const all=s=>[...document.querySelectorAll(s)]
const step=run=>new Promise(resolve=>{
  window.addEventListener("hashchange",resolve,{once:true})
  run()
})
const check=(condition,where)=>{ if (!condition) throw new Error(where) }
async function checkWords() {
  check(all(".addition mark").map(n=>n.textContent).join(" ")==="茶 13 16 15","UTF-8 insertion")
  check(all(".deletion mark").map(n=>n.textContent).join(" ")==="café 12 12 12","UTF-8 deletion")
  check(e(".lineEnding").textContent==="LF","Newline visible")
  await step(()=>e(".side:last-child").click())
  const rows=all(".parallel")
  check(rows[1].firstChild.className==="blank","Unpaired day")
  check(rows[2].lastChild.querySelector(".number").textContent==="3","New line number")
  check(e(".parallel .token").textContent==="measure(0, café, 12)","Exact rendered text")
  check(e(".gap").textContent.includes("80"),"Bounded expansion")
  e(".gap").click()
  check(all(".parallel").length===rows.length+80,"Expanded context")
  await step(()=>{
    const picker=e(".outline")
    picker.value="1"
    picker.dispatchEvent(new Event("change"))
  })
  check(all(".hunk").length===2 && e(".lineEnding").textContent==="LF","Jump across context")
  await step(()=>e(".parallel .addition .number").click())
  check(e(".target .number").textContent==="121","Source jump")
  document.body.textContent="PASS explorer"
}
checkWords().catch(e=>document.body.textContent=e.stack)
"""


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        path=Path(root).resolve()
        for sha in ["sha1","sha256"]:
            repo=Fixture(path/sha,sha)
            make_history(repo)
            page=verify(repo)
        browser(path,page,SCRIPT,"1320,880")
    print("Paired edits match Git bytes, with Unicode, line endings, split review and context expansion checked.")

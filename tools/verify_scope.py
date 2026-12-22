import json
from pathlib import Path
import tempfile

from cloudbank import journal
from fixture import Fixture
from verify import lode, snapshot
from verify_explorer import browser


def compare(repo):
    before=snapshot(repo.path)
    scope="src/chart.blood"
    args=(repo.path,"HEAD","8","Cloudbank","--path",scope)
    report=json.loads(lode("catalog",*args))
    assert report["scope"]==scope
    assert report["total_commits"]==26 and report["total_releases"]==8
    versions=set()
    expected=[]
    for i,group in enumerate(report["releases"]):
        files=group["files"]
        names=repo.oid("ls-tree","-r","--name-only",group["id"],"--",scope).splitlines()
        assert names==[f["path"] for f in files]
        active=[]
        for j,c in enumerate(group["commits"]):
            files=c["changes"]["files"]
            old=c["parents"][0] if c["parents"] else repo.oid("hash-object","-t","tree","--stdin")
            paths=repo.oid("diff","--name-only",old,c["id"],"--",scope).splitlines()
            assert paths==[f["path"] for f in files]
            if files:
                active.append(j)
                expected.append((i,j))
                if files[0]["to"]:
                    versions.add(repo.oid("rev-parse",c["id"]+":"+scope))
        assert group["focus"]["members"]==active
    assert versions=={b["id"] for b in report["bodies"] if b["id"]}
    assert [(p["release"],p["first"]) for p in report["activity"]]==expected[::-1]
    result=lode("changelog",*args).decode()
    assert "Files under "+scope in result
    assert "Scale daily bars" in result and "Publish the first rain journal" not in result
    review=json.loads(lode("review",repo.path,"v0.4.0","v0.8.0","--path",scope,"--json"))
    for group in review["releases"]:
        assert [f["path"] for f in group["files"]]==[scope]
    assert b"no files" in lode("catalog",repo.path,"--path","src/no-such-file",expected=2)
    assert before==snapshot(repo.path)
    return lode("explore",*args).decode()


SCRIPT="""
const e=s=>document.querySelector(s)
const by=(selector,title)=>[...document.querySelectorAll(selector)].find(e=>e.textContent.includes(title))
const step=node=>new Promise(resolve=>{
  window.addEventListener("hashchange",resolve,{once:true})
  node.click()
})
async function visit() {
  if (e(".limitedPath").textContent!=="src/chart.blood") throw new Error("Missing scope")
  if (!e(".step").textContent.includes("Mark readings")) throw new Error("Wrong sidebar")
  await step(by(".release","v0.5.0"))
  if (!e(".pathState").textContent.includes("unchanged")) throw new Error("Empty release")
  await step(by(".pathState button","Earlier edits"))
  if (!e(".tag").textContent.includes("v0.4.0")) throw new Error("Wrong active release")
  await step(e(".sample"))
  if (!e("#subject").textContent.includes("Scale daily bars")) throw new Error("Activity lost index")
  document.body.textContent="PASS explorer"
}
visit().catch(error=>document.body.textContent=error.stack)
"""


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        path=Path(root).resolve()
        repo=Fixture(path/"cloudbank",bare=True)
        journal(repo)
        browser(path,compare(repo),SCRIPT,"1360,820")
    print("Selected snapshots, commit patches, activity bars, filtered subjects and paths matched Git.")

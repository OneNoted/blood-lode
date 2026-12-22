from pathlib import Path
import tempfile

from cloudbank import journal
from fixture import Fixture
from verify import lode, snapshot
from verify_explorer import browser
from verify_packs import write_pack


def check(repo):
    before=snapshot(repo.path)
    for rev in ["HEAD","v0.3.0","v0.6.0"]:
        for term,flags,scope in [("peak",["-i"],""),("sum",["-w"],"src"),("days",["-c"],""),("fn ",["-l"],"src")]:
            cli=["grep",repo.path,term,rev,*flags]
            git=["grep","--threads=1","-F","-I",*flags]
            if "-c" not in flags and "-l" not in flags:
                git.append("-n")
            git.extend(["-e",term,rev,"--"])
            if scope:
                git.append(scope)
                cli.extend(["--path",scope])
            expected=b"".join(row.split(b":",1)[1] for row in repo.git(*git).splitlines(keepends=True))
            assert expected==lode(*cli),cli
    for term,scope in [("peak",""),("sum","src"),("cells","src/chart.blood"),("fn",""),("dry_run","src")]:
        for first,lines in [(True,False),(False,False),(True,True),(False,True)]:
            flags=["--first-parent"] if first else []
            git=["log","--format=%H","--diff-merges=first-parent","-s","-M100%",*flags,("-G" if lines else "-S")+term]
            cli=["pickaxe",repo.path,term,*flags,"--commits"]
            if lines:
                cli.append("--lines")
            if scope:
                git.extend(["--",scope])
                cli.extend(["--path",scope])
            actual=lode(*cli).splitlines()
            expected=repo.git(*git).splitlines()
            assert sorted(actual)==sorted(expected),(cli,actual,expected)
    window="v0.3.0..v0.6.0"
    known=repo.git("log","--format=%H","--diff-merges=first-parent","-s","-M100%","-Speak",window).splitlines()
    assert sorted(known)==sorted(lode("pickaxe",repo.path,"peak",window,"--commits").splitlines())
    hits=lode("pickaxe",repo.path,"cells","--lines","--path","src").splitlines()
    for hit in hits:
        raw,sign,path,text=hit.split(b"\t",3)
        revision=raw.decode()+("^" if sign.startswith(b"-") else "")
        rows=repo.git("show",revision+":"+path.decode()).splitlines()
        assert rows[int(sign[1:])-1]==text and b"cells" in text
    assert len(hits)>=6
    assert not lode("grep",repo.path,"term-that-is-absent")
    assert snapshot(repo.path)==before
    return lode("explore",repo.path).decode()


SCRIPT="""
const e=s=>document.querySelector(s)
const all=s=>[...document.querySelectorAll(s)]
const step=node=>new Promise(resolve=>{
  window.addEventListener("hashchange",resolve,{once:true})
  node.click()
})
function query(q) {
  e("#find").click()
  e("#search").value=q
  e("#search").dispatchEvent(new Event("input"))
}
async function searchCheck() {
  query("~-value*24")
  if (all(".patchHit").length!==2 || e(".added")) throw new Error("Removal scope")
  await step(e(".patchHit"))
  if (!e(".target").textContent.includes("value*24") || e(".side.chosen").textContent!=="Before") throw new Error("Wrong before line")
  query("~+high,24")
  if (all(".patchHit").length!==1 || e(".removed")) throw new Error("Addition scope")
  await step(e(".patchHit"))
  if (!e(".target").textContent.includes("high,24") || e(".side.chosen").textContent!=="After") throw new Error("Wrong after line")
  await step(e(".side:last-child"))
  if (e(".outline").value!=="1" || !e(".parallel .number")) throw new Error("Change context")
  document.body.textContent="PASS explorer"
}
searchCheck().catch(e=>document.body.textContent=e.stack)
"""


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        path=Path(root).resolve()
        repo=Fixture(path/"cloudbank",bare=True)
        journal(repo)
        write_pack(repo,True)
        page=check(repo)
        for size in ["1310,845","390,840"]:
            browser(path,page,SCRIPT,size)
    print("Grep, count changes, matching patch lines and commit IDs matched Git. Offline edit searches opened both source versions.")

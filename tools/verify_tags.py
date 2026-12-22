import json
from pathlib import Path
import tempfile

from fixture import Fixture
from verify import lode, snapshot
from verify_explorer import browser
from verify_packs import write_pack


def populate(repo):
    blob=repo.blob(b"forecast\n")
    tree=repo.tree({"log":("100644",blob)})
    root=repo.commit("Open station",tree)
    start=repo.commit("First forecast",tree,root)
    repo.git("tag","-a","v1",start,"-m","Stable reporting")
    one=repo.commit("Format temperature",tree,start)
    repo.git("tag","-a","v1.1",one,"-m","Temperature")
    pressure=repo.commit("Read pressure",tree,start)
    y=repo.commit("Normalize readings",tree,pressure)
    side=repo.commit("Show trend",tree,y)
    repo.git("tag","-a","preview",side,"-m","Barometer")
    join=repo.commit("Merge barometer",tree,one,side)
    repo.git("tag","trial",join)
    day=repo.commit("Record evening observations",tree,join)
    two=repo.commit("Publish second forecast",tree,day)
    repo.git("tag","-a","v2",two,"-m","Second forecast")
    tip=repo.commit("Archive readings",tree,two)
    repo.git("tag","-a","v2.0",two,"-m","Revised name")
    detached=repo.commit("Island",tree)
    repo.git("-c","advice.nestedTag=false","tag","-a","outer","v1","-m","Outer annotation")
    repo.git("tag","object",blob)
    repo.git("tag","-a","folder",tree,"-m","Daily files")
    for ref,commit in [("heads/main",tip),("heads/pressure",side),("heads/island",detached),("remotes/origin/main",tip)]:
        repo.git("update-ref","refs/"+ref,commit)
    return [root,start,one,pressure,y,side,join,day,two,tip]


def compare_refs(repo):
    lines=[]
    for tag in repo.oid("tag","--sort=refname").splitlines():
        target=repo.oid("rev-parse",tag+"^{}")
        kind=repo.oid("cat-file","-t",target)
        annotated=repo.oid("cat-file","-t",tag)=="tag"
        date=repo.oid("tag","-l","--format=%(taggerdate:unix)",tag) if annotated else "-"
        subject=repo.oid("tag","-l","--format=%(subject)",tag) if annotated else ""
        lines.append("\t".join([tag,target,kind,"annotated" if annotated else "lightweight",date,subject]))
    actual=lode("tags",repo.path).decode().splitlines()
    assert actual==lines,(actual,lines)
    assert lode("tags",repo.path,"--annotated").decode().splitlines()==[line for line in lines if "\tannotated\t" in line]


def compare_revision(repo,commit,options):
    expected=repo.git("describe",*options,commit)
    actual=lode("describe",repo.path,commit,*options)
    assert actual==expected,(commit,options,actual,expected)


def compare_arrivals(repo,commits):
    main=repo.oid("rev-list","--reverse","--first-parent","HEAD").splitlines()
    scope={id:set(repo.oid("rev-list",id).splitlines()) for id in main}
    labels={id:repo.oid("tag","--points-at",id).splitlines() for id in main}
    report=json.loads(lode("catalog",repo.path))
    exported={c["id"]:c for r in report["releases"] for c in r["commits"]}
    for id in commits:
        refs=repo.git("for-each-ref","--format=%(refname)","--contains",id)
        assert refs==lode("contains",repo.path,id)
        first=[name for name in refs.decode().splitlines() if id in repo.oid("rev-list","--first-parent",name).splitlines()]
        assert first==lode("contains",repo.path,id,"--first-parent").decode().splitlines()
        trace=json.loads(lode("trace",repo.path,id,"HEAD","--json"))
        entry=next(ref for ref in main if id in scope[ref])
        boundary=next((ref for ref in main if id in scope[ref] and labels[ref]),main[-1])
        assert trace["entry"]==entry and trace["release"]==boundary
        assert repo.oid("rev-parse",trace["path"])==id
        step=exported[id]["arrival"]
        assert step["entry"]==entry and step["steps"]==trace["steps"]
        node=id
        for _ in range(trace["steps"]):
            move=exported[node]["arrival"]
            child=exported[move["child"]]
            assert child["parents"][move["arm"]-1]==node
            node=child["id"]
        assert node==boundary


def compare(repo):
    commits=populate(repo)
    compare_refs(repo)
    for commit in commits:
        compare_revision(repo,commit,["--always"])
    assert b"exactly" in lode("describe",repo.path,"HEAD","--exact-match",expected=2)
    assert b"outside" in lode("trace",repo.path,"island",expected=2)
    write_pack(repo,True)
    repo.git("pack-refs","--all","--prune")
    before=snapshot(repo.path)
    compare_refs(repo)
    for commit in commits[1:]:
        compare_revision(repo,commit,["--tags","--long","--abbrev=10"])
        compare_revision(repo,commit,["--first-parent","--long","--abbrev=4"])
        compare_revision(repo,commit,["--tags","--abbrev=0"])
    compare_arrivals(repo,commits)
    assert before==snapshot(repo.path)
    return lode("explore",repo.path).decode()


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        path=Path(root).resolve()
        for sha in ["sha1","sha256"]:
            page=compare(Fixture(path/sha,sha,bare=True))
        browser(path,page,"""
            const by=(selector,title)=>[...document.querySelectorAll(selector)].find(e=>e.textContent.includes(title))
            const step=node=>new Promise(resolve=>{
              window.addEventListener("hashchange",resolve,{once:true})
              node.click()
            })
            async function traceCheck(){
              await step(by(".release","trial"))
              await step(by(".tab","Commits"))
              await step(by(".path","Read pressure"))
              const summary=document.querySelector(".trail summary")
              if (!summary.textContent.includes("Integrated by")) throw new Error("Missing integration")
              summary.click()
              await new Promise(resolve=>setTimeout(resolve,100))
              if (document.querySelectorAll(".trailStep").length!==4) throw new Error("Missing steps")
              await step(by(".trailStep","Merge barometer"))
              if (!by(".commitView h2","Merge barometer")) throw new Error("Wrong landing")
              document.body.textContent="PASS explorer"
            }
            traceCheck().catch(e=>document.body.textContent=e.stack)
        ""","1200,810")
    print("Both object formats matched Git tags, describe, containing refs and merge paths. Offline integration links passed.")

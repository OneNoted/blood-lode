import json
from pathlib import Path
import tempfile

from fixture import Fixture
from rainfall import populate
from verify import lode
from verify_catalog import add_branch
from verify_lineage import lines
from verify_packs import write_pack


def inspect(repo,limit):
    report=json.loads(lode("catalog",repo.path,"HEAD",str(limit)))
    history=report["history"]
    nodes=history["nodes"]
    assert history["limited"]==0
    def resolve(n):
        node=nodes[n]
        r=report["releases"][node["release"]]
        c=r["commits"][node["commit"]]
        return c["id"],c["changes"]["files"][node["change"]]["path"]
    available={c["id"] for r in report["releases"] for c in r["commits"]}
    checked=0
    for i,r in enumerate(report["releases"]):
        for j,file in enumerate(r["files"]):
            n=history["versions"][i][j]
            path=file["path"]
            versions=[]
            while n:
                versions.append(resolve(n)[0])
                n=nodes[n]["previous"]
            git_history=repo.git("log","--first-parent","--follow","-M","--format=%H",r["id"],"--",path).decode().splitlines()
            assert versions==[id for id in git_history if id in available],(path,versions,git_history)
            latest=nodes[history["versions"][i][j]]
            result=[]
            for stripe in latest["stripes"]:
                version = stripe["revision"]
                if not version:
                    result.extend([None]*stripe["count"])
                    continue
                commit,original=resolve(version)
                for k in range(stripe["count"]):
                    result.append((commit,stripe["line"]+k+1,original))
            raw=repo.git("blame","--first-parent","--line-porcelain",r["id"],"--",path)
            expected=[]
            for line in lines(raw,len(r["id"])):
                commit,old,_,original,_=line.decode().split("\t",4)
                expected.append((commit,int(old),original) if commit in available else None)
            assert result or not versions or not expected
            if result:
                assert result==expected,(path,result,expected)
            else:
                assert all(row is None for row in expected)
            checked+=len(expected)
    return checked


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    total=0
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha in ["sha1","sha256"]:
            repo=Fixture(Path(root)/sha,sha,bare=True)
            populate(repo)
            if sha=="sha256":
                add_branch(repo)
                write_pack(repo,True)
            for limit in [1,2,8]:
                total+=inspect(repo,limit)
    print(total,"line origins and their file histories matched Git across complete and partial catalogs.")

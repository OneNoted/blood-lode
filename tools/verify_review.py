import json
from pathlib import Path
import tempfile

from fixture import Fixture
from verify import lode,snapshot
from verify_catalog import verify_changes
from verify_graph import scenario
from verify_packs import write_pack


def inspect(repo,left,right,fork):
    args = ["--merge-base"] if fork else []
    report=json.loads(lode("review",repo.path,left,right,"Comparison","--json",*args))
    comparison=report["comparison"]
    assert comparison["mode"]==("fork" if fork else "direct")
    ids=[repo.oid("rev-parse",name+"^{commit}") for name in (right,left)]
    bases=repo.git("merge-base","--all",*ids).decode().splitlines()
    assert sorted(bases)==sorted(comparison["bases"])
    all_counts=[int(repo.git("rev-list","--count",id)) for id in ids]
    common=int(repo.git("rev-list","--count",*ids))
    assert comparison["common"]==sum(all_counts)-common
    assert report["total_commits"]==common-comparison["common"]
    for i,tip in enumerate(report["releases"]):
        id=ids[i]
        assert tip["id"]==id
        base=bases[0] if fork else ids[1-i]
        assert tip["base"]==base
        commits=repo.git("rev-list",ids[1-i]+".."+id).decode().splitlines()
        assert {c["id"] for c in tip["commits"]}==set(commits)
        verify_changes(repo,base,id,tip["changes"],report["bodies"])
        expected=repo.git("ls-tree","-rz",id).split(b"\0")[:-1]
        assert [x.split(b"\t")[0].split()[2].decode() for x in expected]==[report["bodies"][f["source"]]["id"] for f in tip["files"]]
        for n in report["history"]["versions"][i]:
            while n:
                node=report["history"]["nodes"][n]
                assert node["release"]==i
                n=node["previous"]


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha in ["sha1","sha256"]:
            repo=Fixture(Path(root)/sha,sha,bare=True)
            scenario(repo)
            if sha=="sha256":
                write_pack(repo,True)
            before=snapshot(repo.path)
            for pair in [("main^1","main^2"),("v1","v2"),("west","west"),("main^2","east")]:
                for fork in [False,True]:
                    inspect(repo,*pair,fork)
            inspect(repo,"main","west",False)
            assert b"multiple merge bases" in lode("review",repo.path,"main","west","--merge-base",expected=2)
            assert before==snapshot(repo.path)
            print(sha,"direct and merge-base review content, branch membership, snapshots and shared counts matched Git")

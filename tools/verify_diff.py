from pathlib import Path
import random
import tempfile

from fixture import Fixture
from verify import lode, snapshot
from verify_packs import write_pack


def populate(repo):
    def normal(value):
        return "100644",repo.blob(value)
    def folder(values):
        return "040000",repo.tree(values)
    rng = random.Random(631)
    cold = {}
    warm = {}
    for i in range(40):
        a = [rng.choice([b"red\n",b"green\n",b"blue\n",b"\n"]) for _ in range(25)]
        b = list(a)
        for _ in range(5):
            n = rng.randrange(10)
            b[n:n+rng.randrange(1,5)] = [b"sky\n"]*rng.randrange(6)
        cold[str(i)] = normal(b"".join(a))
        warm[str(i)] = normal(b"".join(b))
    instrument = repo.blob(b"pressure\n")
    root = repo.commit("Open station",repo.tree({}))
    left = {
        "notes with spaces":normal(b"start\r\nfinish"),
        "convert":normal(b"target"),
        "gauge":("100644",instrument),
        "kept":normal(b"stable\n"),
        "river":folder({"read":normal(b"a\nb\nc\n")}),
        "field":normal(b"direct\n"),
        "old\tnone":normal(b"gone"),
        "station":("160000",root),
        "weather":folder(cold),
        "temperatures":normal(b"cool\n"*256+b"middle\n"+b"warm\n"*190),
    }
    old = repo.commit("Collect in winter",repo.tree(left),root)
    right = {
        "notes with spaces":normal(b"start\r\nfinish\r\n"),
        "convert":("120000",repo.blob(b"notes with spaces")),
        "tools":folder({"gauge":("100755",instrument)}),
        "kept":("100755",left["kept"][1]),
        "river":normal(b"flat\n"),
        "field":folder({"new":normal(b"nested\n")}),
        "station":("160000",old),
        "weather":folder(warm),
        "temperatures":normal(b"freezing\n"*180+b"middle\n"+b"hot\n"*150),
        "empty":normal(b""),
        "été\nreading":normal(b"sample"),
    }
    new = repo.commit("Collect in summer",repo.tree(right),old)
    repo.git("update-ref","refs/heads/main",new)
    repo.git("tag","winter",old)
    repo.git("tag","summer",new)
    right["image"] = normal(bytes(range(256)))
    image = repo.commit("Store a binary image",repo.tree(right),new)
    repo.git("tag","image",image)


def compare(repo):
    root, git = repo.path, repo.git
    before = snapshot(root)
    for old,new in [("winter","summer"),("summer","winter"),("summer","image")]:
        for raw in [True,False]:
            for zero in [True,False]:
                args = ["-z"] if zero else []
                want = git("diff","--raw" if raw else "--name-status","--no-abbrev","-M100%",*args,old,new)
                got = lode("changes",root,old,new,*args,*(["--raw"] if raw else []))
                assert got==want,(got[:500],want[:500])
        assert lode("changes",root,old,new,"--no-renames")==git("diff","--name-status","--no-renames",old,new)
    assert lode("stats",root,"summer","image")==b"-\t-\tA\timage\n"
    assert b"Binary files " in lode("diff",root,"summer","image")
    assert lode("diff",root,"winter","summer","gauge")==lode("diff",root,"winter","summer","tools")
    assert lode("stats",root,"winter","summer","tools")==b"0\t0\tR100\tgauge\ttools/gauge\n"
    patch = lode("diff",root,"winter","summer")
    assert before==snapshot(root)
    git("read-tree","winter")
    git("apply","--cached","--whitespace=nowarn",data=patch)
    assert git("write-tree")==git("rev-parse","summer^{tree}")
    git("apply","--cached","--whitespace=nowarn","-R",data=patch)
    assert git("write-tree")==git("rev-parse","winter^{tree}")


if __name__ == "__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha in ["sha1","sha256"]:
            repo = Fixture(Path(root)/sha,sha,bare=True)
            populate(repo)
            if sha=="sha256":
                write_pack(repo,True)
            compare(repo)
            print(sha,"Git status and raw records matched. Git applied and reversed the patch to identical trees.")

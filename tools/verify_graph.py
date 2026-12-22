from pathlib import Path
import tempfile

from fixture import Fixture
from verify import lode, snapshot
from verify_packs import write_pack


def scenario(repo):
    repo.populate()
    tree = repo.oid("rev-parse","HEAD^{tree}")
    left = repo.oid("rev-parse","HEAD^1")
    right = repo.oid("rev-parse","HEAD^2")
    reverse = repo.commit("Join from the field",tree,right,left)
    repo.git("update-ref","refs/heads/west",reverse)
    repo.clock -= 10*86400
    east = repo.commit("Correct the station clock",tree,repo.oid("rev-parse","main"))
    repo.git("update-ref","refs/heads/east",east)
    repo.git("-c","advice.nestedTag=false","tag","-a","release","v2","-m","Keep the original annotation")
    repo.git("tag","data",repo.oid("rev-parse","main:README"))


def check_walk(repo, rev):
    rows = lode("walk",repo.path,rev,"500").splitlines()
    markers = ["--left-right"] if "..." in rev else []
    expected = repo.git("rev-list",*markers,rev).splitlines()
    assert sorted(row.split()[0] for row in rows)==sorted(expected)
    seen = set()
    for row in rows:
        edges, timestamp, subject = row.split(b"\t")
        oid,*parents = edges.split()
        oid = oid.lstrip(b"<>")
        assert seen.isdisjoint(parents)
        assert oid not in seen
        seen.add(oid)
        actual = repo.git("log","-1","--format=%P%x09%ct%x09%s",oid).rstrip().split(b"\t")
        assert actual == [b" ".join(parents),timestamp,subject]


def check(repo):
    before = snapshot(repo.path)
    for rev in ["main","west","east","--all","east..west","west...east","v1..","..release","main..main"]:
        check_walk(repo,rev)
    for left,right in [("west","east"),("east","main"),("v2","v1"),("west","west")]:
        expected = repo.git("merge-base","--all",left,right).splitlines()
        assert sorted(lode("bases",repo.path,left,right).splitlines())==sorted(expected)
        assert lode("count",repo.path,left,right)==repo.git("rev-list","--left-right","--count",left+"..."+right)
    tip = repo.oid("rev-parse","HEAD")
    for rev in ["@","main^2","HEAD~2","HEAD^2~","release^{}","v2~0","v1^0","release^{tree}","release^{commit}","HEAD~:src/rain.blood",tip[:8]]:
        assert lode("rev",repo.path,rev)==repo.git("rev-parse",rev)
    for bad in ["release^{blob}","main^3","HEAD~3","west^{tag}","data~1"]:
        assert lode("rev",repo.path,bad,expected=2)
    assert before==snapshot(repo.path)


def boundary(repo):
    cuts = repo.git("rev-parse","HEAD")
    (repo.store/"shallow").write_bytes(cuts)
    check_walk(repo,"HEAD")
    assert lode("log",repo.path)==repo.git("log","--first-parent","--format=%H%x09%ct%x09%s")
    assert lode("rev",repo.path,"HEAD^",expected=2)
    assert lode("cat",repo.path,"HEAD")==repo.git("cat-file","commit","HEAD")


if __name__ == "__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha in ["sha1","sha256"]:
            repo = Fixture(Path(root)/sha,sha,bare=sha=="sha256")
            scenario(repo)
            if sha=="sha256":
                write_pack(repo,True)
            check(repo)
            boundary(repo)
            print(sha,"walks, edge lists, criss-cross bases, revision algebra and shallow boundaries matched Git")

import json
from pathlib import Path
import tempfile
from time import perf_counter

from fixture import Fixture
from verify import lode


def sites(repo, modules=96, changes=300, interval=20):
    stream = bytearray()

    def send(text):
        stream.extend((text+"\n").encode())

    def data(text):
        send(f"data {len(text.encode())}")
        send(text)

    def update(n,i):
        area,station = divmod(n,12)
        send(f"M 100644 inline src/area{area}/gauge{station}.blood")
        data(f"namespace station{n}\n\n"+"\n".join(
            f"fn read_{j}(depth: u64) -> u64 {{\n    depth * {k} / {n+1}\n}}\n"
            for j in range(72)
            for k in [i+1 if j==(i//modules)%72 else j+1]
        ))

    for i in range(changes):
        send("commit refs/heads/main")
        send(f"mark :{i+1}")
        send(f"committer Data Point <sample@example.invalid> {repo.clock+86400*i} +0000")
        data(f"Calibrate station {i%modules} in cycle {i//modules}" if i else "Commission the network")
        if i:
            update(i%modules,i)
        else:
            for n in range(modules):
                update(n,0)
        send("")
        if (i+1)%interval==0:
            send(f"reset refs/tags/v{(i+1)//interval}")
            send(f"from :{i+1}")
            send("")
    send("done")
    repo.git("fast-import","--quiet",data=bytes(stream))


def measure(repo):
    start = perf_counter()
    raw = lode("catalog",repo.path,"HEAD","15","Network")
    elapsed = perf_counter()-start
    report = json.loads(raw)
    assert report["total_commits"]==300
    assert len(report["releases"])==15
    assert len(report["activity"])<=142
    assert len(report["bodies"])==396
    assert all(len(r["files"])==96 and len(r["commits"])==20 for r in report["releases"])
    assert report["redacted"]==0 and report["omitted"]==0
    for release in report["releases"]:
        tag = release["tags"][0]
        ids = repo.git("ls-tree","-rz",tag).split(b"\0")[:-1]
        assert [x.split(b"\t")[0].split()[2].decode() for x in ids]==[report["bodies"][f["source"]]["id"] for f in release["files"]]
    print(f"{len(raw):,} bytes in {elapsed:.2f} s, 300 commits, 15 tags, 1,440 file versions matched Git")
    path="src/area0/gauge0.blood"
    start=perf_counter()
    narrow=lode("catalog",repo.path,"HEAD","15","Network","--path",path)
    elapsed=perf_counter()-start
    selected=json.loads(narrow)
    assert selected["total_commits"]==300 and len(selected["bodies"])==5
    assert len(narrow)<len(raw)
    ids=[c["id"] for r in selected["releases"] for c in r["commits"] if c["changes"]["files"]]
    expected=repo.oid("log","--format=%H","--",path).splitlines()
    assert ids==expected
    history=lode("follow",repo.path,"HEAD",path,"--exact").decode().splitlines()
    assert [row.split("\t")[0] for row in history]==expected
    for full,part in zip(report["releases"],selected["releases"],strict=True):
        assert [c["id"] for c in part["commits"]]==[c["id"] for c in full["commits"]]
        assert [f["path"] for f in part["files"]]==[path]
        exact=next(f for f in full["files"] if f["path"]==path)
        assert selected["bodies"][part["files"][0]["source"]]==report["bodies"][exact["source"]]
    print(f"{len(narrow):,} bytes in {elapsed:.2f} s for one path, {len(ids)} edits and all 300 graph nodes")


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        repo = Fixture(Path(root)/"network",bare=True)
        sites(repo)
        measure(repo)

import json
from pathlib import Path
import tempfile

from fixture import Fixture
from rainfall import populate
from verify import lode, snapshot
from verify_packs import write_pack


def events(repo, start, end):
    args = ["diff-tree","--no-commit-id","-r","--name-status","-z","-M100%"]
    if start:
        args.extend([start,end])
    else:
        args.extend([repo.oid("hash-object","-t","tree","--stdin"),end])
    tokens = iter(repo.git(*args).decode().split("\0"))
    for code in tokens:
        if not code:
            break
        first = next(tokens)
        yield code,next(tokens) if code.startswith("R") else first


def verify_changes(repo, start, end, summary, bodies):
    files = summary["files"]
    assert summary["added"]==sum(f["added"] for f in files)
    assert summary["removed"]==sum(f["removed"] for f in files)
    expected = [(code,path.replace("\t"," ")) for code,path in events(repo,start,end)]
    assert [(f["code"],f["path"]) for f in files]==expected
    for change in files:
        if change["status"]!="text":
            continue
        a = bodies[change["from"]]["text"].splitlines(keepends=True)
        b = bodies[change["to"]]["text"].splitlines(keepends=True)
        pos = 0
        output = []
        for edit in change["spans"]:
            output.extend(a[pos:edit["a"]])
            assert len(output)==edit["b"]
            output.extend(b[edit["b"]:edit["b"]+edit["add"]])
            pos = edit["a"]+edit["drop"]
        assert output+a[pos:]==b
        assert change["added"]==sum(span["add"] for span in change["spans"])
        assert change["removed"]==sum(span["drop"] for span in change["spans"])


def verify(repo):
    repo.tree({})
    before = snapshot(repo.path)
    raw = lode("catalog",repo.path,"HEAD","8","Rainfall")
    assert b"river@example.invalid" not in raw and b"River Lane" not in raw and bytes(repo.path) not in raw
    report = json.loads(raw)
    assert report["tip"]==repo.oid("rev-parse","HEAD")
    assert report["total_commits"]==int(repo.git("rev-list","--count","HEAD"))
    bodies = report["bodies"]
    assert len({b["id"] for b in bodies})==len(bodies)
    for body in bodies[1:]:
        data = repo.git("cat-file","blob",body["id"])
        assert body["text"].encode()==data and body["bytes"]==len(data)
    boundary = {}
    for name in repo.git("tag","-l").decode().splitlines():
        boundary.setdefault(repo.oid("rev-parse",name+"^{}"),[]).append(name)
    checkpoints = [k for k in repo.git("rev-list","--first-parent","HEAD").decode().splitlines() if k in boundary or k==report["tip"]]
    assert [r["id"] for r in report["releases"]]==checkpoints
    for i,group in enumerate(report["releases"]):
        tip = group["id"]
        assert group["tags"]==boundary.get(tip,[])
        base = checkpoints[i+1] if i+1<len(checkpoints) else ""
        assert group["base"]==base
        expected = set(repo.git("rev-list",base+".."+tip if base else tip).decode().splitlines())
        assert {c["id"] for c in group["commits"]}==expected
        verify_changes(repo,base,tip,group["changes"],bodies)
        for c in group["commits"]:
            verify_changes(repo,c["parents"][0] if c["parents"] else "",c["id"],c["changes"],bodies)
        files = repo.git("ls-tree","-rz",tip).decode().split("\0")[:-1]
        assert [f"{f['mode']} blob {bodies[f['source']]['id']}\t{f['path']}" for f in group["files"]]==files
    short = json.loads(lode("catalog",repo.path,"HEAD","1","Rainfall"))
    assert short["releases"]==report["releases"][:1]
    assert short["total_releases"]==len(checkpoints)
    assert before==snapshot(repo.path)


def add_branch(repo):
    base = repo.oid("rev-parse","v2^{}")
    previous = repo.oid("rev-parse","HEAD")
    article = repo.blob(b"Rainfall is measured to 0.1mm.\n")
    draft = repo.commit("Clarify units",repo.tree({"README":("100644",article)}),base)
    repo.git("tag","side",draft)
    code = repo.oid("rev-parse","HEAD:src")
    final = repo.commit("Merge updated units",repo.tree({"README":("100644",article),"src":("040000",code)}),previous,draft)
    repo.git("update-ref","refs/heads/main",final)
    repo.git("tag","-d","v1")


def private_fixture(repo):
    body = "heading\nmail staff@example.invalid\nsecret /home/demo/set.pcm\nend\n"
    blob = repo.blob(body.encode())
    files = {
        "note.txt":("100644",blob),
        "again.txt":("100644",blob),
        "icon":("100644",repo.blob(bytes(range(128)))),
        "map":("100644",repo.blob(b"Q"*524289)),
        "link":("120000",repo.blob(b"/Users/demo/local")),
    }
    start = repo.commit("Update staff@example.invalid\n\nHidden body",repo.tree(files))
    repo.git("update-ref","refs/heads/main",start)
    repo.git("tag","v1",start)
    repo.git("tag","alias",start)
    current = repo.commit("Text with <angle brackets> & quotes",repo.tree(files),start)
    repo.git("update-ref","refs/heads/main",current)


def check_private(repo):
    data = lode("catalog",repo.path)
    for hidden in [b"@example.invalid",b"/home/demo",b"/Users/demo",b"Hidden body",bytes(repo.path)]:
        assert hidden not in data
    report = json.loads(data)
    assert report["redacted"]==3 and report["omitted"]==2
    assert len(report["bodies"])==5
    current,initial = report["releases"]
    assert not current["tags"] and initial["tags"]==["alias","v1"]
    assert initial["subject"]=="[redacted]"
    assert [r.split(b"\t")[-1] for r in lode("releases",repo.path).splitlines()]==[b"-",b"alias v1"]


if __name__ == "__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha in ["sha1","sha256"]:
            repo = Fixture(Path(root)/sha,sha,bare=True)
            populate(repo)
            if sha=="sha256":
                add_branch(repo)
                write_pack(repo,True)
            verify(repo)
        private = Fixture(Path(root)/"filtered")
        private_fixture(private)
        check_private(private)
    print("Release membership, snapshots, source bodies and replayed edit spans matched Git. Private fixture filtered.")

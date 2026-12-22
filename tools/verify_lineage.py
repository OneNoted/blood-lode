from pathlib import Path
import tempfile

from fixture import Fixture
from rainfall import populate
from verify import lode, snapshot
from verify_packs import write_pack


def lines(raw, width):
    out = []
    for line in raw.split(b"\n"):
        if line.startswith(b"\t"):
            out.append(b"\t".join([key,old,new,path,line[1:]])+b"\n")
        elif line.startswith(b"filename "):
            path = line[9:]
        elif len(line.partition(b" ")[0])==width:
            key,old,new,*_ = line.split()
    return out


def verify(repo):
    before = snapshot(repo.path)
    name = "src/gauge.blood"
    width = len(repo.oid("rev-parse","HEAD"))
    expected = lines(repo.git("blame","--first-parent","--line-porcelain","HEAD","--",name),width)
    assert lode("blame",repo.path,"v4",name)==b"".join(expected)
    assert lode("blame",repo.path,"HEAD",name,"3","8")==b"".join(expected[2:8])
    assert lode("blame",repo.path,"HEAD",name,"1","1","--exact").startswith(repo.git("rev-parse","v3^{}").strip())
    assert lode("blame",repo.path,"HEAD",name,"1","500",expected=2)
    assert lode("follow",repo.path,"v3","src/rain.blood",expected=2)
    versions = lode("follow",repo.path,"v4",name).splitlines()
    assert [r.split(b"\t")[0] for r in versions]==repo.git("log","--first-parent","--follow","-M","--format=%H","--",name).splitlines()
    assert [r.split(b"\t")[2] for r in versions]==[b"M",b"M",b"M",b"R085",b"R100",b"A"]
    assert lode("changes",repo.path,"v2","v3","--similar")==repo.git("diff","--name-status","-M","v2","v3")
    patch = lode("diff",repo.path,"v2","v3","--similar")
    assert b"similarity index 85%" in patch
    assert before==snapshot(repo.path)
    repo.git("read-tree","v2")
    repo.git("apply","--cached",data=patch)
    assert repo.git("write-tree")==repo.git("rev-parse","v3^{tree}")


if __name__ == "__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha in ["sha1","sha256"]:
            repo = Fixture(Path(root)/sha,sha,bare=True)
            populate(repo)
            if sha=="sha256":
                write_pack(repo,True)
            verify(repo)
            print(sha,"first-parent file history, edited renames, patches and line origins matched Git")

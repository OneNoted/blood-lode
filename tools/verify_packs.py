from pathlib import Path
import tempfile
import zlib

from fixture import Fixture
from verify import compare, lode, snapshot


def changes(repo):
    parent = repo.oid("rev-parse","HEAD")
    rows = [f"Gauge {i:03d} west station measured {i*7%43} mm\n" for i in range(120)]
    for day in range(14):
        rows[(day*23)%len(rows)] = f"Station closed for day {day}\n"
        rows.append(f"Report {day}\n")
        report = repo.blob("".join(rows).encode())
        tree = repo.tree({"report":("100644",report)})
        parent = repo.commit(f"Record station reading {day}",tree,parent)
    repo.git("update-ref","refs/heads/readings",parent)


def write_pack(repo, offsets):
    prefix = repo.store / "objects" / "pack" / "pack"
    args = ["pack-objects","--all","--window=32","--depth=16","--threads=1","--no-reuse-delta"]
    if offsets:
        args.append("--delta-base-offset")
    name = repo.oid(*args,prefix)
    repo.git("prune-packed")
    return prefix.with_name(f"pack-{name}.idx")


def inspect(repo, index, offsets):
    data = index.with_suffix(".pack").read_bytes()
    report = lode("packs",repo.path,"objects").decode().splitlines()
    heading, digest, count, size = report[0].split("\t")
    assert heading=="pack" and index.stem=="pack-"+digest
    assert int(count)==len(report)-1 and int(size)==len(data)
    expected = {}
    for line in repo.git("verify-pack","-v",index).decode().splitlines():
        fields = line.split()
        if len(fields[0])==len(digest):
            expected[fields[0]] = fields
    assert [r.split("\t")[1] for r in report[1:]]==sorted(expected)
    depth = 0
    for line in report[1:]:
        label, name, offset, length, crc = line.split("\t")
        row = expected[name]
        assert label=="object" and [length,offset]==row[3:5]
        start = int(offset)
        record = data[start:start+int(length)]
        assert int(crc)==zlib.crc32(record)
        if len(row)>5:
            assert record[0]>>4&7 == (6 if offsets else 7)
            depth = max(depth,int(row[5]))
        assert lode("cat",repo.path,name)==repo.git("cat-file",row[1],name)
        assert not (repo.store/"objects"/name[:2]/name[2:]).exists()
    assert depth>=2
    print(len(expected),"packed objects matched, maximum delta depth",depth,"offset" if offsets else "reference")
    return int(report[1].split("\t")[2]),report[1].split("\t")[1]


def verify(repo, offsets):
    repo.populate()
    changes(repo)
    index = write_pack(repo,offsets)
    before = snapshot(repo.path)
    compare(repo)
    offset, name = inspect(repo,index,offsets)
    assert before==snapshot(repo.path)
    path = index.with_suffix(".pack")
    data = bytearray(path.read_bytes())
    data[offset+2] ^= 1
    path.chmod(0o600)
    path.write_bytes(data)
    assert b"CRC" in lode("cat",repo.path,name,expected=2)


if __name__ == "__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        verify(Fixture(Path(root)/"offsets"),True)
        verify(Fixture(Path(root)/"references","sha256",True),False)

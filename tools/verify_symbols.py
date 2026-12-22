import json
from pathlib import Path
import subprocess
import tempfile

from fixture import Fixture
from verify import lode
from verify_packs import write_pack


VERSIONS = [
    {
        "gauge.blood": """namespace rain

struct Reading {
    depth: u64,
}

fn wet(reading: Reading) -> bool {
    reading.depth >= 10
}

fn depth(x: u64) -> Reading {
    Reading { depth: x }
}

fn obsolete() -> u64 { 1 }
""",
        "main.blood": """namespace rain

fn main() -> u64 { 0 }

test "wet" {
    assert wet(depth(12))
}
"""
    },
    {
        "gauge.blood": """namespace rain

struct Reading {
    depth: u64,
    valid: bool,
}

fn wet(reading: Reading) -> bool {
    reading.valid && reading.depth >= 5
}
""",
        "input.blood": """namespace rain

fn depth(x: u64, valid: bool) -> Reading {
    Reading { depth: x, valid: valid }
}

fn dry(reading: Reading) -> bool {
    reading.valid && !wet(reading)
}
""",
        "main.blood": """namespace rain

fn main() -> u64 {
    0
}

test "wet" {
    assert wet(depth(6,true))
}
"""
    }
]


def publish(repo,folder):
    previous = ""
    for i,files in enumerate(VERSIONS,1):
        tree = repo.tree({p:("100644",repo.blob(t.encode())) for p,t in files.items()})
        package = f'Package {{ name: "rain", version: "{i}.0.0", src: "src", entry: "rain.main" }}\n'
        top = repo.tree({"src":("040000",tree),"package.blood":("100644",repo.blob(package.encode()))})
        previous = repo.commit(f"Publish rain {i}",top,*([previous] if previous else []))
        repo.git("update-ref","refs/heads/main",previous)
        repo.git("tag",f"v{i}",previous)
        work = folder/f"sample{i}"
        (work/"src").mkdir(parents=True)
        for path in ["package.blood",*["src/"+name for name in files]]:
            (work/path).write_bytes(repo.git("show","HEAD:"+path))
        p = subprocess.run(["transfusion","test"],cwd=work,capture_output=True,timeout=10)
        assert p.returncode==0 and b"passed=1" in p.stdout+p.stderr,(p.stdout,p.stderr)


def verify(repo):
    raw = lode("symbols",repo.path,"v2","src/input.blood").decode()
    assert raw.splitlines()==[
        "src/input.blood\t3\t5\tfn\train.depth\tfn depth(x: u64, valid: bool) -> Reading",
        "src/input.blood\t7\t9\tfn\train.dry\tfn dry(reading: Reading) -> bool",
    ]
    expected = {
        "rain.Reading":("S","struct","src/gauge.blood",3,"src/gauge.blood",3),
        "rain.wet":("M","fn","src/gauge.blood",7,"src/gauge.blood",8),
        "rain.depth":("RS","fn","src/gauge.blood",11,"src/input.blood",3),
        "rain.obsolete":("D","fn","src/gauge.blood",15,"-",0),
        "rain.dry":("A","fn","-",0,"src/input.blood",7),
        "wet":("M","test","src/main.blood",5,"src/main.blood",7),
    }
    raw = lode("symbol-diff",repo.path,"v1","v2").decode().splitlines()
    actual = {}
    for row in raw:
        code,kind,name,left,a,right,b = row.split("\t")
        actual[name] = code,kind,left,int(a),right,int(b)
    assert len(raw)==len(expected) and actual==expected,actual
    report = json.loads(lode("catalog",repo.path,"v2","1"))
    review = report["symbols"][0]
    changes = report["releases"][0]["changes"]["files"]
    assert not review["skipped"] and len(review["events"])==len(expected)
    for event in review["events"]:
        left = changes[event["before"]]["prior"] if event["old_line"] else "-"
        right = changes[event["after"]]["path"] if event["new_line"] else "-"
        assert (event["code"],event["kind"],left,event["old_line"],right,event["new_line"])==expected[event["name"]]


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        repo = Fixture(Path(root)/"rain",bare=True)
        publish(repo,Path(root))
        write_pack(repo,True)
        verify(repo)
    print("Both committed packages passed Transfusion tests. CLI and catalog matched all six declaration edits.")

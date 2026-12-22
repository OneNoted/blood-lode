from pathlib import Path
import subprocess
import tempfile

from fixture import Fixture


def lode(*args, expected=0):
    p = subprocess.run(["transfusion","run","--",*args],capture_output=True,timeout=20)
    assert p.returncode == expected, (args,p.returncode,p.stderr)
    if expected:
        assert not p.stdout
        return p.stderr
    return p.stdout


def snapshot(root):
    return {p.relative_to(root):(p.stat().st_mtime_ns,p.read_bytes()) for p in root.rglob("*") if p.is_file()}


def compare(repo):
    root, git = repo.path, repo.git
    assert lode("refs",root)==git("show-ref","--head")
    for rev in ["HEAD","v1","field/notes","start","site/HEAD"]:
        expected = git("log","--first-parent","--format=%H%x09%ct%x09%s",rev)
        assert lode("log",root,rev)==expected
    for flags in ["","-r","-rz","-z"]:
        args = [flags] if flags else []
        assert lode("tree",root,"v2",*args)==git("ls-tree",*args,"v2")
    for rev in ["HEAD","v1","main:src","v2:now","HEAD:récolte\tbody","v1:src/rain.blood"]:
        kind = git("cat-file","-t",rev).strip()
        assert lode("info",root,rev)==kind+b" "+git("cat-file","-s",rev)
        assert lode("cat",root,rev)==git("cat-file",kind,rev)
    for rev in ["absent","HEAD:../outside","main:now/file","HEAD:src/not-there"]:
        assert lode("cat",root,rev,expected=2)


def main():
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        for sha, bare in [("sha1",False),("sha256",True)]:
            repo = Fixture(Path(root)/sha,sha,bare)
            assert lode("refs",repo.path)==b""
            repo.populate()
            before = snapshot(repo.path)
            compare(repo)
            assert before==snapshot(repo.path)
            print(sha,"Git refs, logs, trees and binary objects matched. No files changed.")


if __name__ == "__main__":
    main()

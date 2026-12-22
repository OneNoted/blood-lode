import os
from pathlib import Path
import subprocess


class Fixture:
    def __init__(self, path, sha="sha1", bare=False):
        self.path = Path(path).resolve()
        self.path.relative_to(Path("build").resolve())
        self.path.mkdir()
        self.store = self.path if bare else self.path / ".git"
        self.clock = 1704000000
        self.git("init", "--quiet", "-b", "main", f"--object-format={sha}", *(["--bare"] if bare else []))

    def git(self, *args, data=b""):
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM="1",LC_ALL="C")
        for role in ["AUTHOR", "COMMITTER"]:
            env[f"GIT_{role}_NAME"] = "River Lane"
            env[f"GIT_{role}_EMAIL"] = "river@example.invalid"
            env[f"GIT_{role}_DATE"] = f"{self.clock} +0000"
        return subprocess.run(["git","-C",self.path,*args],input=data,stdout=subprocess.PIPE,env=env,check=True).stdout

    def oid(self, *args, data=b""):
        return self.git(*args,data=data).decode().strip()

    def blob(self, content):
        return self.oid("hash-object","-w","--stdin",data=content)

    def tree(self, entries):
        kinds = {"040000":"tree","160000":"commit"}
        stream = bytearray()
        for name, (mode, oid) in entries.items():
            kind = kinds.get(mode,"blob")
            stream.extend(f"{mode} {kind} {oid}\t{name}\0".encode())
        return self.oid("mktree","-z",data=bytes(stream))

    def commit(self, title, tree, *parents):
        self.clock += 86400
        arguments = [item for p in parents for item in ("-p",p)]
        return self.oid("commit-tree",tree,*arguments,"-m",title)

    def populate(self):
        intro = self.blob(b"Rain gauge\n")
        readme = {"README":("100644",intro)}
        start = self.commit("Start a station",self.tree(readme))
        source = self.blob(b"fn read() -> u64 { 2 }\n")
        code = self.tree({"rain.blood":("100644",source)})
        core = {**readme, "src":("040000",code)}
        measure = self.commit("Read two millimeters",self.tree(core),start)
        extra = {
            "daily notes":("100644",self.blob(b"clear\n")),
            "collect":("100755",self.blob(b"read\n")),
            "récolte\tbody":("100644",self.blob(bytes(range(256)))),
            "now":("120000",self.blob(b"daily notes")),
            "station":("160000",start),
        }
        records = self.commit("Add sample readings",self.tree({**readme,**extra}),start)
        current = self.commit("Merge measurements",self.tree({**core,**extra}),measure,records)
        self.git("update-ref","refs/heads/main",measure)
        self.git("update-ref","refs/heads/field/notes",records)
        self.git("tag","-a","v1",measure,"-m","A first instrument")
        self.git("tag","start",start)
        self.git("pack-refs","--all","--prune")
        self.git("update-ref","refs/heads/main",current)
        self.git("update-ref","refs/remotes/site/main",current)
        self.git("symbolic-ref","refs/remotes/site/HEAD","refs/remotes/site/main")
        self.git("tag","-a","v2","HEAD","-m","The station opens")


if __name__ == "__main__":
    path = Path("build/station")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raise SystemExit("build/station already exists. Choose the existing example or move it first.")
    Fixture(path).populate()
    print("Try mise run run -- log build/station")

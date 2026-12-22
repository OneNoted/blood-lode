import os
from pathlib import Path
import tempfile

from fixture import Fixture
from rainfall import populate
from verify import lode,snapshot
from verify_packs import write_pack
from workbench import stage


def compare(repo):
    assert lode("index",repo.path)==repo.git("ls-files","--stage")
    assert lode("index",repo.path,"-z")==repo.git("ls-files","--stage","-z")
    for flags,git_flags in [
        ([],["--name-status","-M100%"]),
        (["--raw","-z"],["--raw","-z","--no-abbrev","-M100%"]),
        (["--no-renames"],["--name-status","--no-renames"]),
    ]:
        assert lode("staged",repo.path,*flags)==repo.git("diff","--cached",*git_flags)


def resolved(repo):
    stage(repo)
    before=snapshot(repo.path)
    compare(repo)
    assert lode("stage-cat",repo.path,"README")==repo.git("show",":README")
    assert lode("staged",repo.path,"v2","--no-renames")==repo.git("diff","--cached","--name-status","--no-renames","v2")
    patch=lode("staged",repo.path,"--patch")
    assert b"Local notes" not in patch
    assert b"R100" in lode("staged",repo.path,"--stats")
    assert b"Local notes" not in lode("catalog",repo.path)
    assert before==snapshot(repo.path)
    expected=repo.oid("write-tree")
    repo.git("read-tree","HEAD")
    repo.git("apply","--cached",data=patch)
    assert repo.oid("write-tree")==expected
    for name in ["src/janvier","src/été","src/ècole","src/test\tname","src/"+"q"*180]:
        repo.git("update-index","--add","--cacheinfo",f"100644,{repo.blob(name.encode())},{name}")
    repo.git("update-index","--index-version","2")
    assert int.from_bytes((repo.store/"index").read_bytes()[4:8],"big")==2
    compare(repo)
    repo.git("update-index","--skip-worktree","src/janvier")
    repo.git("update-index","--assume-unchanged","README")
    (repo.path/"next").write_text("not staged\n")
    repo.git("add","--intent-to-add","next")
    for version in [3,4]:
        repo.git("update-index","--index-version",str(version))
        assert int.from_bytes((repo.store/"index").read_bytes()[4:8],"big")==version
        flags=lode("index",repo.path,"--flags")
        assert b"skip-worktree\tsrc/janvier" in flags
        assert b"assume-valid\tREADME" in flags
        assert b"intent-to-add\tnext" in flags
        compare(repo)


def conflicts(repo):
    populate(repo)
    repo.git("read-tree","HEAD")
    ids=[repo.blob(x) for x in [b"dry",b"wet",b"rain\0"]]
    data=""
    for path in ["README","new"]:
        data+=f"0 {'0'*len(ids[0])}\t{path}\n"+''.join(f"100644 {oid} {s}\t{path}\n" for s,oid in enumerate(ids,1))
    repo.git("update-index","--index-info",data=data.encode())
    before=snapshot(repo.path)
    compare(repo)
    assert lode("index",repo.path,"--unmerged")==repo.git("ls-files","--unmerged")
    for stage_number in range(1,4):
        assert lode("stage-cat",repo.path,"README",str(stage_number))==repo.git("show",f":{stage_number}:README")
    assert lode("stage-cat",repo.path,"README",expected=2)
    assert b"unresolved" in lode("staged",repo.path,"--patch",expected=2)
    assert before==snapshot(repo.path)


def linked(repo,link):
    populate(repo)
    write_pack(repo,True)
    repo.git("worktree","add","--quiet","--detach",str(link),"v2")
    repo.git("update-ref","refs/worktree/current","v1^{}")
    repo.git("-C",str(link),"update-ref","refs/worktree/current","v3^{}")
    file=link/".git"
    local=Path(file.read_text().removeprefix("gitdir: ").strip())
    assert lode("rev",link,"HEAD")==repo.git("rev-parse","v2^{}")
    file.write_text("gitdir: "+os.path.relpath(local,link)+"\n")
    before=snapshot(repo.path.parent)
    for position in [link,file,local]:
        assert lode("refs",position)==repo.git("-C",str(link),"show-ref","--head")
        assert lode("index",position)==repo.git("-C",str(link),"ls-files","--stage")
        assert lode("tree",position,"HEAD","-r")==repo.git("ls-tree","-r","v2")
        assert not lode("staged",position)
    assert lode("refs",repo.path)==repo.git("show-ref","--head")
    assert before==snapshot(repo.path.parent)


def unborn(repo):
    data=repo.blob(b"first\n")
    repo.git("update-index","--add","--cacheinfo",f"100644,{data},first")
    compare(repo)
    assert lode("staged",repo.path)==b"A\tfirst\n"


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    for sha in ["sha1","sha256"]:
        with tempfile.TemporaryDirectory(dir="build") as root:
            folder=Path(root).resolve()
            resolved(Fixture(folder/"resolved",sha))
            conflicts(Fixture(folder/"conflicts",sha))
            unborn(Fixture(folder/"unborn",sha))
            linked(Fixture(folder/"main",sha),folder/"linked worktree")
        print(sha,"staging versions 2 to 4, cached patches, conflicts and linked worktrees matched Git.")

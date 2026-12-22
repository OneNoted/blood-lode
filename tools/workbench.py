from pathlib import Path

from fixture import Fixture
from rainfall import populate


def stage(repo):
    populate(repo)
    repo.git("read-tree","HEAD")
    tip = repo.oid("rev-parse","HEAD:src/gauge.blood")
    README = repo.blob(b"Rainfall is rounded to the nearest millimeter.\n")
    labels = repo.blob("pluie\nregen\nrain\n".encode())
    repo.git("update-index","--force-remove","src/gauge.blood")
    for mode,oid,path in [
        ("100755",tip,"lib/gauge.blood"),
        ("100644",README,"README"),
        ("100644",labels,"messages/weather names"),
    ]:
        repo.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
    (repo.path/"README").write_text("Local notes outside staging.\n")
    repo.git("update-index","--index-version","4")


if __name__=="__main__":
    path = Path("build/workbench")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raise SystemExit("Reuse build/workbench or move it first.")
    stage(Fixture(path))
    print("Try mise run run -- staged build/workbench --patch")

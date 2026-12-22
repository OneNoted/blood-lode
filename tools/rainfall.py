from pathlib import Path

from fixture import Fixture


def populate(repo):
    def archive(path, data, message, parent="", manual=False, mode="100644"):
        head = (mode,repo.blob(data.encode()))
        folder, _, name = path.rpartition("/")
        if folder:
            tree = {folder:("040000",repo.tree({name:head}))}
        else:
            tree = {name:head}
        if manual:
            tree["README"] = ("100644",repo.blob(b"Rainfall is measured in tenths of a millimeter.\n"))
        return repo.commit(message,repo.tree(tree),*([parent] if parent else []))

    code = """namespace rainfall

fn wet(tenths: u64) -> bool {
    tenths >= 10
}

fn depth(tenths: u64) -> u64 {
    tenths/10
}
"""
    a = archive("station.blood",code,"Classify rain by depth")
    b = archive("station.blood",code,"Describe the units",a,True)
    c = archive("src/rain.blood",code,"Put readings in src",b,True)
    new = code.replace(">= 10",">= 5")
    d = archive("src/gauge.blood",new,"Rename the gauge and count light rain",c,True)
    e = archive("src/gauge.blood",new,"Make the gauge executable",d,True,"100755")
    rounded = new.replace("tenths/10","(tenths+5)/10")
    f = archive("src/gauge.blood",rounded,"Round to the nearest millimeter",e,True,"100755")
    complete = rounded+"\nfn dry(tenths: u64) -> bool {\n    !wet(tenths)\n}\n"
    g = archive("src/gauge.blood",complete,"Report dry days",f,True,"100755")
    repo.git("update-ref","refs/heads/main",g)
    for name, commit in [("v1",a),("v2",c),("v3",d),("v4",g)]:
        repo.git("tag","-a",name,commit,"-m",f"Rainfall {name}")


if __name__ == "__main__":
    path = Path("build/rainfall")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raise SystemExit("build/rainfall already exists. Reuse it or move it first.")
    populate(Fixture(path))
    print("Try mise run run -- blame build/rainfall HEAD src/gauge.blood")

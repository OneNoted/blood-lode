from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile

from cloudbank import journal
from fixture import Fixture
from verify import lode, snapshot
from verify_explorer import browser


def run_release(root,repo,tag):
    folder=root/tag
    folder.mkdir()
    for file in repo.oid("ls-tree","-r","--name-only",tag).splitlines():
        p=folder/file
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(repo.git("show",tag+":"+file))
    for action in ["test","run"]:
        process=subprocess.run(["transfusion",action],cwd=folder,capture_output=True,timeout=10)
        assert process.returncode==0,(tag,process.stdout,process.stderr)
    return process.stdout.decode()


def check(root):
    repo=Fixture(root/"cloudbank",bare=True)
    journal(repo)
    before=snapshot(repo.path)
    tags=repo.oid("tag","--sort=-version:refname").splitlines()
    report=json.loads(lode("catalog",repo.path))
    markdown=lode("changelog",repo.path,"HEAD","8","Cloudbank").decode()
    assert markdown.startswith("# Cloudbank\n")
    for tag,group,card in zip(tags,report["releases"],report["notes"],strict=True):
        output=run_release(root,repo,tag)
        if tag=="v0.8.0":
            assert "Total 12.3 mm · Peak 8.4 mm · Dry run 2 · Mean 1.8 mm" in output,output
            assert "Day 2  ·  0.1 mm" in output
        assert group["tags"]==[tag]
        assert group["id"]==repo.oid("rev-parse",tag+"^{}")
        stamp=repo.oid("log","-1","--format=%ct",tag)
        day=datetime.fromtimestamp(int(stamp),timezone.utc).date()
        assert f"## {tag} · {day}" in markdown
        assert card["origin"]=="document" and not card["limited"]
        package=card["package"]
        assert not package["mismatch"] and package["tag"]==tag
        assert package["change"]==("initial" if tag==tags[-1] else "minor")
        assert package["current"]["version"]==tag[1:]
        path=group["files"][card["file"]]["path"]
        document=repo.oid("show",tag+":"+path)
        for block in card["blocks"]:
            assert block["text"] in document
        assert card["blocks"][0]["text"]==repo.oid("log","-1","--format=%s",tag)
    assert "    Day 2  ·  0.1 mm" in markdown
    assert "river@example.invalid" not in markdown
    page=lode("explore",repo.path,"HEAD","8","Cloudbank").decode()
    check_ui="""
        const step = selector=>new Promise(resolve=>{
          window.addEventListener("hashchange",resolve,{once:true})
          document.querySelector(selector).click()
        })
        async function notesCheck() {
          await step(".tab:last-child")
          const e = s=>document.querySelector(s)
          if (e(".package strong").textContent!=="0.8.0") throw new Error("Missing version")
          if (!e(".bodyText pre").textContent.includes("0.1 mm")) throw new Error("Missing chart")
          if (document.body.scrollWidth>innerWidth) throw new Error("Overflows screen")
          await step(".chapter:last-child")
          if (!e(".chapter.selected").textContent.includes("width")) throw new Error("Lost chapter")
          await step(".noteSource")
          if (!e(".target").textContent.includes("Choose a width")) throw new Error("Wrong line")
          document.body.textContent="PASS explorer"
        }
        notesCheck().catch(e=>document.body.textContent=e.stack)
    """
    for size in ["1350,880","375,850"]:
        browser(root,page,check_ui,size)
    assert before==snapshot(repo.path)


if __name__=="__main__":
    Path("build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as root:
        check(Path(root).resolve())
    print("Cloudbank passed all eight tagged builds, Git metadata, Markdown and offline navigation checks.")

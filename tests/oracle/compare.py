import json
import os
import random
import subprocess
import tempfile
from pathlib import Path

LODE = Path(__file__).resolve().parents[2] / "build" / "lode"
QUIET = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
QUIET.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C", GIT_OPTIONAL_LOCKS="0")


class Difference(Exception):
    pass


def run(command, data=None, env=QUIET):
    return subprocess.run([str(c) for c in command], input=data, capture_output=True, env=env, timeout=300)


class Repository:
    def __init__(self, path, seed=1):
        self.path = path
        self.random = random.Random(seed)
        self.checked = 0
        self.notes = []

    def git(self, *args, data=None, env=None):
        done = run(["git", "-C", self.path, *args], data, {**QUIET, **(env or {})})
        if done.returncode:
            raise RuntimeError(f"git {args}: {done.stderr.decode(errors='replace')}")
        return done.stdout

    def lode(self, *args, status=0):
        done = run([LODE, "-C", self.path, *args])
        if done.returncode != status:
            raise Difference(f"lode {' '.join(map(str, args))}: status {done.returncode}, {done.stderr.decode(errors='replace')}")
        return done.stdout if status == 0 else done.stderr

    def same(self, args, expected, change=lambda b: b):
        actual = change(self.lode(*args))
        self.checked += 1
        if actual != expected:
            a, b = actual.splitlines(), expected.splitlines()
            at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            raise Difference(f"lode {' '.join(map(str, args))}: line {at + 1} of {len(a)}/{len(b)}\n  lode {b''.join(a[at:at + 1])[:300]!r}\n  git  {b''.join(b[at:at + 1])[:300]!r}")

    def lines(self, *args):
        return self.git(*args).decode(errors="replace").splitlines()

    def commits(self, count):
        every = self.lines("rev-list", "--max-count=20000", "HEAD")
        return self.random.sample(every, min(count, len(every)))


def names(repo):
    repo.same(["refs"], repo.git("show-ref", "--head"))
    for rev in ["HEAD", *repo.commits(5)]:
        repo.same(["tree", rev, "-r"], repo.git("ls-tree", "-r", rev))
        repo.same(["tree", rev], repo.git("ls-tree", rev))
    repo.same(["tree", "-r", "-z"], repo.git("ls-tree", "-r", "-z", "HEAD"))
    for commit in repo.commits(8):
        for rev in [commit, commit[:12], commit + "^{tree}", commit + "~0"]:
            repo.same(["rev", rev], repo.git("rev-parse", rev))
        repo.same(["cat", commit], repo.git("cat-file", "commit", commit))
        if repo.lines("rev-list", "--count", "--first-parent", "--max-count=6", commit) == ["6"]:
            repo.same(["rev", commit + "~5"], repo.git("rev-parse", commit + "~5"))
    repo.same(["index", "-z"], repo.git("ls-files", "-s", "-z"))


def graph(repo):
    row = "--format=%H%x09%ct%x09%s"
    repo.same(["log", "-n", "1000"], repo.git("log", "--first-parent", "-n", "1000", row))
    order = lambda raw: b"\n".join(sorted(raw.replace(b" \t", b"\t").splitlines()))
    repo.same(["walk", "--all", "-n", "1000000"], order(repo.git("log", "--all", "--format=%H %P%x09%ct%x09%s")), order)
    seen = set()
    for line in repo.lode("walk", "-n", "1000000").splitlines():
        commit, *parents = line.split(b"\t")[0].split()
        if seen.intersection([commit, *parents]):
            raise Difference(f"walk shows a parent of {commit} before it")
        seen.add(commit)
    chosen = repo.commits(10)
    for left, right in zip(chosen[::2], chosen[1::2]):
        ours, theirs = (set(repo.lines("rev-list", side)) for side in (left, right))
        repo.same(["count", left, right], f"{len(ours - theirs)}\t{len(theirs - ours)}\n".encode())
        bases = run(["git", "-C", repo.path, "merge-base", "--all", left, right]).stdout
        repo.same(["bases", left, right], order(bases), order)
        repo.same(["walk", f"{left}..{right}", "-n", "1000000"], b"\n".join(sorted(c.encode() for c in theirs - ours)), lambda raw: order(b"\n".join(l.split()[0] for l in raw.splitlines())))
    for commit in chosen[:4]:
        known = [l for l in repo.lines("for-each-ref", "--format=%(refname)", "--contains", commit)]
        repo.same(["contains", commit], b"\n".join(sorted(k.encode() for k in known)), lambda raw: b"\n".join(sorted(raw.splitlines())))
    if repo.lines("tag", "--merged", "HEAD"):
        for flags in [["--tags"], ["--tags", "--first-parent"]]:
            tag, distance, short = repo.lode("describe", "--long", *flags).decode().strip().rsplit("-", 2)
            walked = repo.lines("rev-list", "--count", *flags[1:], f"refs/tags/{tag}..HEAD")[0]
            theirs = repo.lines("describe", "--long", *flags)[0]
            if walked != distance:
                raise Difference(f"describe says {tag} is {distance} commits away, git counts {walked}")
            if theirs.rsplit("-", 2)[0] != tag:
                repo.notes.append(f"describe {' '.join(flags)}: {tag}-{distance}, git {theirs}")
            repo.checked += 1


def applied(repo, old, new, patch):
    with tempfile.TemporaryDirectory(prefix="lode-") as store:
        env = {
            "GIT_INDEX_FILE": f"{store}/index",
            "GIT_OBJECT_DIRECTORY": f"{store}/objects",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": repo.lines("rev-parse", "--path-format=absolute", "--git-path", "objects")[0],
        }
        Path(store, "objects").mkdir()
        repo.git("read-tree", old, env=env)
        repo.git("apply", "--cached", "--whitespace=nowarn", "--allow-empty", data=patch, env=env)
        if repo.git("write-tree", env=env).strip().decode() != new:
            raise Difference(f"the patch from {old} to {new} gives another tree")
        repo.checked += 1


def changes(repo):
    counted = agreed = 0
    for commit in repo.commits(40):
        if not repo.lines("rev-list", "--parents", "-1", commit)[0].split()[1:]:
            continue
        old, new = commit + "^", commit
        for flags, renames in [(["--no-renames"], "none"), (["-M100%"], "exact")]:
            repo.same(["diff", old, new, "-f", "raw", "--renames", renames], repo.git("diff", "--raw", "--no-abbrev", *flags, old, new))
            repo.same(["diff", old, new, "-f", "names", "-z", "--renames", renames], repo.git("diff", "--name-status", "-z", *flags, old, new))
        ours = repo.lode("diff", old, new, "-f", "names")
        theirs = repo.git("diff", "--name-status", "-M50%", "-l0", old, new)
        if ours != theirs:
            repo.notes.append(f"renames differ in {commit[:12]}")
        ours = repo.lode("diff", old, new, "-f", "stats", "--renames", "none").splitlines()
        theirs = repo.git("diff", "--numstat", "--no-renames", old, new).splitlines()
        if len(ours) != len(theirs):
            raise Difference(f"stats of {commit} have {len(ours)} rows, git has {len(theirs)}")
        for a, b in zip(ours, theirs):
            counted += 1
            agreed += a.split(b"\t")[:2] == b.split(b"\t")[:2]
        patch = repo.lode("diff", old, new)
        if b"\nBinary files " not in patch and b"\n160000" not in patch and b" 160000" not in patch:
            applied(repo, repo.lines("rev-parse", old + "^{tree}")[0], repo.lines("rev-parse", new + "^{tree}")[0], patch)
    if counted:
        repo.notes.append(f"line counts equal git's in {agreed} of {counted} files")


def blamed(raw):
    rows, path = [], b""
    for line in raw.split(b"\n"):
        if line.startswith(b"\t"):
            rows.append(b"\t".join([key, old, new, line[1:]]))
        elif len(line.partition(b" ")[0]) in (40, 64):
            key, old, new, *_ = line.split()
    return rows


def until_added(raw):
    commits = []
    for line in raw.splitlines():
        if line.startswith(b"C"):
            break
        if line and b"\t" not in line:
            commits.append(line)
        if line.startswith(b"A\t"):
            break
    return commits


def files(repo):
    listed = [l.split("\t", 1) for l in repo.lines("ls-tree", "-r", "HEAD")]
    texts = [path for head, path in listed if head.startswith("100") and not path.startswith('"')]
    same = total = 0
    for path in repo.random.sample(texts, min(12, len(texts))):
        ours = [l.split(b"\t")[0] for l in repo.lode("follow", path).splitlines()]
        theirs = until_added(repo.git("log", "--first-parent", "--follow", "-M", "--format=%H", "--name-status", "--", path))
        if ours != theirs:
            repo.notes.append(f"follow {path}: {len(ours)} versions, git {len(theirs)}")
            continue
        repo.checked += 1
        if repo.lines("diff", "--numstat", repo.lines("hash-object", "-t", "tree", os.devnull)[0], "HEAD", "--", path)[0].startswith("-"):
            continue
        ours = [b"\t".join(l.split(b"\t", 4)[i] for i in (0, 1, 2, 4)) for l in repo.lode("blame", path).split(b"\n") if l]
        theirs = blamed(repo.git("blame", "--first-parent", "--line-porcelain", "HEAD", "--", path))
        if len(ours) != len(theirs):
            raise Difference(f"blame {path}: {len(ours)} lines, git {len(theirs)}")
        total += len(ours)
        same += sum(a == b.removesuffix(b"\r") for a, b in zip(ours, theirs))
    if total:
        repo.notes.append(f"blame equals git's on {same} of {total} lines")


def words(repo):
    text = run(["git", "-C", repo.path, "grep", "-hIoE", "[A-Za-z_]{5,12}", "HEAD"]).stdout.split()
    for term in {t.decode() for t in repo.random.sample(text, min(5, len(text)))}:
        head = lambda raw: b"\n".join(l.split(b":", 1)[1] for l in raw.splitlines())
        plain = lambda raw: b"\n".join(raw.splitlines())
        for ours, theirs in [([], ["-n"]), (["-c"], ["-c"]), (["-l"], ["-l"]), (["-i", "-l"], ["-i", "-l"])]:
            expected = run(["git", "-C", repo.path, "grep", "-FI", *theirs, "-e", term, "HEAD"]).stdout
            if ours or not any(b < 32 and b != 9 and b != 10 or b == 127 for b in expected):
                repo.same(["grep", term, *ours], head(expected), plain)
        window = ["-n", "300"]
        since = repo.lines("rev-list", "--first-parent", *window, "HEAD")[-1]
        for look, flag in [("-S", []), ("-G", ["--lines"])]:
            expected = repo.git("log", "--format=%H", "--diff-merges=first-parent", "-s", "-M100%", look + term, f"{since}..HEAD").splitlines()
            ours = repo.lode("pickaxe", term, f"{since}..HEAD", "--commits", *flag).splitlines()
            if sorted(ours) != sorted(expected):
                repo.notes.append(f"pickaxe {look}{term}: {len(ours)} commits, git {len(expected)}, {len(set(ours) ^ set(expected))} differ")
            repo.checked += 1


def replayed(change, bodies):
    old, new = (bodies[change[side]]["text"].split("\n") for side in ("from", "to"))
    old, new = ([line + "\n" for line in side[:-1]] + [side[-1]] * bool(side[-1]) for side in (old, new))
    out, at = [], 0
    for span in change["spans"]:
        out += old[at:span["a"]] + new[span["b"]:span["b"] + span["add"]]
        at = span["a"] + span["drop"]
    return out + old[at:] == new


def report(repo):
    data = json.loads(repo.lode("explore", "--json", "-n", "4", "--commits", "120"))
    bodies, nodes = data["bodies"], data["history"]["nodes"]
    expect = lambda good, what: good or (_ for _ in ()).throw(Difference(f"report: {what}"))
    included = {commit["id"] for release in data["releases"] for commit in release["commits"]}
    for body in repo.random.sample(bodies[1:], min(40, len(bodies) - 1)):
        if body["status"] == "text":
            expect(repo.git("cat-file", "blob", body["id"]) == body["text"].encode(), f"text of {body['id']}")
    same = total = 0
    for number, release in enumerate(data["releases"]):
        older = set(repo.lines("rev-list", release["base"])) if release["base"] else set()
        members = [commit for commit in repo.lines("rev-list", release["id"]) if commit not in older]
        shown = [commit["id"] for commit in release["commits"]]
        expect(set(shown) <= set(members) and len(shown) + release["hidden"] == len(members), f"members of {release['id']}")
        rows = [f"{f['mode']} {bodies[f['source']]['id']}\t{f['path']}" for f in release["files"]]
        entries = [e.split(" ", 2) for e in repo.git("ls-tree", "-rz", release["id"]).decode().split("\0")[:-1]]
        expect([r.replace("\t", " ") for r in rows] == [f"{mode} {rest}".replace("\t", " ") for mode, _, rest in entries], f"files of {release['id']}")
        for commit in release["commits"]:
            files = commit["changes"]["files"]
            empty = repo.lines("hash-object", "-t", "tree", os.devnull)[0]
            parents = [] if data["shallow"] and not commit["parents"] else commit["parents"]
            count = len(repo.git("diff", "--name-only", "-z", "-M50%", "-l100", parents[0] if parents else empty, commit["id"]).split(b"\0")) - 1
            expect(len(files) == count or count > 100, f"{commit['id']} changes {len(files)} files, git says {count}")
            expect(all(replayed(f, bodies) for f in files if f["status"] == "text"), f"edits of {commit['id']}")
        known = {rest.split("\t", 1)[1] for _, _, rest in entries}
        texts = [i for i, f in enumerate(release["files"]) if f["path"] in known and f["mode"].startswith("100") and data["history"]["versions"][number][i] and bodies[f["source"]]["lines"]]
        for i in repo.random.sample(texts, min(6, len(texts))):
            path, node = release["files"][i]["path"], nodes[data["history"]["versions"][number][i]]
            ours = [(nodes[s["revision"]], s["line"] + k + 1) if s["revision"] else None for s in node["stripes"] for k in range(s["count"])]
            ours = [(data["releases"][n["release"]]["commits"][n["commit"]]["id"], line) if n else None for n, line in (o or (None, 0) for o in ours)]
            theirs = [r.split(b"\t") for r in blamed(repo.git("blame", "--first-parent", "--line-porcelain", release["id"], "--", path))]
            theirs = [(r[0].decode(), int(r[1])) if r[0].decode() in included else None for r in theirs]
            expect(len(ours) == len(theirs), f"lines of {path}")
            total += len(ours)
            same += sum(a == b for a, b in zip(ours, theirs))
    repo.checked += 1
    if total:
        repo.notes.append(f"line origins in the report equal git's on {same} of {total} lines")


CHECKS = [names, graph, changes, files, words, report]

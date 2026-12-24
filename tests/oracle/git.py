import json
import random
import sys
import tempfile
import time
from pathlib import Path

from compare import CHECKS, QUIET, Difference, Repository, run

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
NAMES = ["README", "src/rain.blood", "src/deep/er/gauge.py", "daily notes", "récolte\ttab", 'quo"te\\', "a", "a.b", "a-b", "lib/a", "lib/z"]
WORDS = "rain gauge wind station meter read write north south east west cloud drop level pump".split()


def git(path, *args, data=None):
    done = run(["git", "-C", path, *args], data, QUIET)
    if done.returncode:
        raise RuntimeError(f"git {args}: {done.stderr.decode(errors='replace')}")
    return done.stdout


def text(rng, lines):
    end = rng.choice(["\n", "\n", "\n", "\r\n"])
    body = end.join(" ".join(rng.choices(WORDS, k=rng.randint(0, 7))) for _ in range(lines))
    return (body + rng.choice([end, end, ""])).encode()


def edited(rng, data):
    if b"\0" in data or rng.random() < 0.05:
        return bytes(rng.randrange(256) for _ in range(200)) + b"\0"
    lines = data.splitlines(keepends=True)
    for _ in range(rng.randint(1, 4)):
        at = rng.randint(0, len(lines))
        lines[at:at + rng.randint(0, 3)] = [text(rng, 1) + b"\n" for _ in range(rng.randint(0, 3))]
    return b"".join(lines)


def step(rng, files):
    files = dict(files)
    for _ in range(rng.randint(1, 4)):
        chance = rng.random()
        path = rng.choice(NAMES)
        if chance < 0.45 and files:
            path = rng.choice(sorted(files))
            mode, data = files[path]
            files[path] = (mode, edited(rng, data))
        elif chance < 0.6 and files:
            mode, data = files.pop(rng.choice(sorted(files)))
            files[rng.choice(NAMES) + rng.choice(["", ".new"])] = (mode, edited(rng, data) if rng.random() < 0.5 else data)
        elif chance < 0.7 and files:
            files.pop(rng.choice(sorted(files)))
        elif chance < 0.8 and files:
            path = rng.choice(sorted(files))
            files[path] = (rng.choice(["100644", "100755", "120000"]), files[path][1])
        elif chance < 0.85:
            files["a"] = ("100644", b"now a file\n")
        else:
            files[path + rng.choice(["", "/inside"])] = ("100644", text(rng, rng.randint(0, 40)))
    kept = {}
    for path in sorted(files):
        if not any(path.startswith(other + "/") for other in kept):
            kept[path] = files[path]
    return kept


def quoted(path):
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def wild(path, seed, form, count=90):
    rng = random.Random(seed)
    git(path.parent, "init", "-q", "--bare", "-b", "main", f"--object-format={form}", path)
    stream, commits, clock = [], [], 1_700_000_000
    for i in range(1, count + 1):
        parents = rng.sample(commits[-8:], min(len(commits[-8:]), rng.choice([1, 1, 1, 1, 2, 2, 3])))
        files = step(rng, parents[0][1] if parents else {})
        clock += rng.choice([60, 3600, 86400, 0, -50])
        who = f"A U Thor <author@example.invalid> {clock} +0{rng.randint(0, 9)}30\n".encode()
        message = (f"  Step {i}\nin two lines\n\nBody" if i % 7 == 0 else f"Step {i} <&> é").encode()
        stream += [b"commit refs/heads/main\nmark :%d\nauthor " % i, who, b"committer ", who, b"data %d\n" % len(message), message, b"\n"]
        for word, (mark, _) in zip(["from"] + ["merge"] * 9, parents):
            stream.append(f"{word} :{mark}\n".encode())
        stream.append(b"deleteall\n")
        for name, (mode, data) in files.items():
            stream += [f"M {mode} inline {quoted(name)}\n".encode(), b"data %d\n" % len(data), data, b"\n"]
        commits.append((i, files))
        if not parents:
            continue
        if rng.random() < 0.12:
            stream += [f"reset refs/heads/topic/{i}\nfrom :{i}\n\n".encode()]
        if rng.random() < 0.12:
            stream += [f"tag v0.{i}.0\nfrom :{i}\ntagger ".encode(), who, b"data 7\nRelease\n"]
        if rng.random() < 0.08:
            stream += [f"reset refs/tags/light-{i}\nfrom :{i}\n\n".encode()]
    git(path, "fast-import", "--quiet", "--force", data=b"".join(stream))
    git(path, "-c", "user.name=T", "-c", "user.email=t@example.invalid", "tag", "-a", "nested", git(path, "for-each-ref", "--count=1", "--format=%(refname:short)", "refs/tags/v*").split()[0].decode(), "-m", "Tag of a tag")
    git(path, "tag", "data", "HEAD^{tree}")
    return path


def forms(folder):
    loose = wild(folder / "loose", 1, "sha1")
    git(loose, "config", "transfer.unpackLimit", "100000")
    packs = list((loose / "objects/pack").glob("*.pack"))
    data = [p.read_bytes() for p in packs]
    for p in (loose / "objects/pack").iterdir():
        p.unlink()
    for d in data:
        git(loose, "unpack-objects", "-q", data=d)
    yield loose
    packed = wild(folder / "offset deltas", 2, "sha1")
    git(packed, "repack", "-adfq", "--depth=40", "--window=30")
    git(packed, "pack-refs", "--all")
    yield packed
    named = wild(folder / "named deltas", 3, "sha256")
    git(named, "-c", "repack.useDeltaBaseOffset=false", "repack", "-adfq", "--depth=40", "--window=30")
    yield named
    shared = folder / "shared"
    git(folder, "clone", "-q", "--bare", "--shared", packed, shared)
    yield shared
    shallow = folder / "shallow"
    git(folder, "clone", "-q", "--bare", "--depth=12", "--no-single-branch", packed.as_uri(), shallow)
    yield shallow
    work = folder / "work"
    git(folder, "clone", "-q", packed, work)
    linked = folder / "linked"
    git(work, "worktree", "add", "-q", "--detach", linked, "HEAD~3")
    git(linked, "update-ref", "refs/worktree/mine", "HEAD~1")
    yield linked


def staging(folder):
    path = folder / "staging"
    git(folder, "clone", "-q", folder / "offset deltas", path)
    names = git(path, "ls-files", "-z").split(b"\0")[:-1]
    git(path, "update-index", "--force-remove", "-z", "--stdin", data=names[0] + b"\0")
    blob = git(path, "hash-object", "-w", "--stdin", data=b"staged\n").decode().strip()
    for name in ["new file", "été", "src/" + "q" * 180]:
        git(path, "update-index", "--add", "--cacheinfo", f"100755,{blob},{name}")
    git(path, "update-index", "--skip-worktree", "été")
    git(path, "update-index", "--assume-unchanged", "new file")
    (path / "planned").write_text("later\n")
    git(path, "add", "--intent-to-add", "planned")
    repo = Repository(path)
    for version in ["3", "4"]:
        git(path, "update-index", "--index-version", version)
        repo.same(["index", "-z"], repo.git("ls-files", "-s", "-z"))
        flags = repo.lode("index", "--flags")
        for line in [b"skip-worktree\t\"\\303\\251t\\303\\251\"", b"assume-valid\tnew file", b"intent-to-add\tplanned"]:
            if line not in flags:
                raise Difference(f"index --flags does not show {line}")
        for ours, theirs in [(["-f", "raw", "-z"], ["--raw", "-z", "--no-abbrev"]), ([], ["--name-status"])]:
            repo.same(["staged", "--renames", "exact", *ours], repo.git("diff", "--cached", "-M100%", *theirs))
    for stage, content in enumerate(["base", "ours", "theirs"], 1):
        blob = git(path, "hash-object", "-w", "--stdin", data=content.encode()).decode().strip()
        git(path, "update-index", "--index-info", data=f"100644 {blob} {stage}\tconflict\n".encode())
    repo.same(["index", "--unmerged"], repo.git("ls-files", "--unmerged"))
    repo.same(["cat", ":2:conflict"], b"ours")
    if b"merge conflict" not in repo.lode("staged", "-f", "patch", status=1):
        raise Difference("a conflict is not reported")
    return repo


def snapshot(path):
    return {p: (p.stat().st_size, hash(p.read_bytes()) if p.stat().st_size < 1_000_000 else 0) for p in Path(path).rglob("*") if p.is_file()}


def examine(path):
    repo = Repository(path)
    before = snapshot(path)
    start = time.time()
    problems = []
    for check in CHECKS:
        try:
            check(repo)
        except Difference as difference:
            problems.append(f"{check.__name__}: {difference}")
    if snapshot(path) != before:
        problems.append("files of the repository changed")
    print(f"{Path(path).name}: {'DIFFERENT' if problems else 'same'}, {repo.checked} comparisons, {time.time() - start:.1f} s")
    for line in problems + repo.notes:
        print(f"  {line}")
    return not problems


def main():
    if len(sys.argv) > 1:
        return all([examine(path) for path in sys.argv[1:]])
    with tempfile.TemporaryDirectory(prefix="lode-") as root:
        folder = Path(root).resolve()
        good = all([examine(path) for path in [*sorted(EXAMPLES.iterdir()), *forms(folder)]])
        repo = staging(folder)
        print(f"staging: same, {repo.checked} comparisons")
        return good


if __name__ == "__main__":
    sys.exit(not main())

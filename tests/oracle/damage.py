import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from git import EXAMPLES, forms, staging

LODE = Path(__file__).resolve().parents[2] / "build" / "lode"
COMMANDS = [
    ["refs"], ["tags"], ["walk", "--all"], ["graph"], ["describe", "--tags"], ["tree", "-r"], ["index", "--flags"], ["staged"],
    ["follow", "README"], ["blame", "README"], ["pickaxe", "rain", "--lines"], ["explore", "-o", "-"], ["cat", ":README"], ["rev", "HEAD~3^2:src"],
]


def damage(rng, path):
    files = [p for p in path.rglob("*") if p.is_file() and p.stat().st_size and "hooks" not in p.parts]
    for _ in range(rng.choice([1, 1, 2, 5])):
        file = rng.choice(files)
        file.chmod(0o600)
        data = bytearray(file.read_bytes())
        at = rng.randrange(len(data)) if data else 0
        kind = rng.randrange(5)
        if kind == 0 and data:
            data[at] ^= 1 << rng.randrange(8)
        elif kind == 1 and data:
            data[at] = rng.choice([0, 1, 127, 128, 255])
        elif kind == 2:
            del data[at:at + rng.randrange(1, 40)]
        elif kind == 3:
            data[at:at] = bytes(rng.randrange(256) for _ in range(rng.randrange(1, 20)))
        else:
            data[at:at + 4] = rng.choice([b"\xff\xff\xff\xff", b"\x7f\xff\xff\xff", b"\0\0\0\0"])
        file.write_bytes(data)


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    seen = Counter()
    with tempfile.TemporaryDirectory(prefix="lode-") as root:
        folder = Path(root).resolve()
        sources = [*sorted(EXAMPLES.iterdir()), *list(forms(folder))[:3], Path(staging(folder).path)]
        for number in range(rounds):
            victim = folder / "victim"
            shutil.rmtree(victim, ignore_errors=True)
            shutil.copytree(rng.choice(sources), victim, symlinks=True)
            damage(rng, victim)
            for command in rng.sample(COMMANDS, 5):
                try:
                    done = subprocess.run([LODE, "-C", victim, *command], capture_output=True, timeout=20)
                except subprocess.TimeoutExpired:
                    done = None
                if done is None or done.returncode not in (0, 1) or done.returncode == 1 and not done.stderr.startswith(b"lode: "):
                    kept = Path(tempfile.gettempdir()) / f"lode-damaged-{number}"
                    shutil.rmtree(kept, ignore_errors=True)
                    shutil.copytree(victim, kept)
                    said = "no answer in 20 s" if done is None else f"status {done.returncode}: {done.stderr.decode(errors='replace')[:300]}"
                    print(f"round {number}, lode -C {kept} {' '.join(command)}: {said}")
                    return False
                seen[done.returncode] += 1
    print(f"{rounds} damaged repositories: {seen[0]} answers, {seen[1]} refusals, no crash")
    return True


if __name__ == "__main__":
    sys.exit(not main())

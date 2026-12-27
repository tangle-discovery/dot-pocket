"""Build the native runner in a temporary directory and export raw LCD frames."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
site = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(site / "scorer"))
import score


def save_frame(pair):
    i, j = pair
    row = rows[i]
    check = row["checks"][j]
    rom = root / row["rom"]
    test = score.cases(rom, row["suite"])[j]
    if (test.oracle, test.model, test.expected) != ("png", check["model"], check["expect"]):
        raise ValueError(f'Regenerate score.json for {row["rom"]}')
    data = subprocess.check_output(test.args(rom), timeout=180)
    info, rgb = data.split(b'\n', 1)
    if len(rgb) != 160 * 144 * 3 or json.loads(info)["ticks"] != check["dots"]:
        raise ValueError(f'Unexpected image size or time for {row["rom"]}')
    (build / f"{i}-{j}.rgb").write_bytes(rgb)


if __name__ == "__main__":
    rows = json.loads((site / "score.json").read_text())
    build = Path(sys.argv[2])
    root = build / "archive"
    score.extract(root, Path(sys.argv[1]))
    shutil.copytree(site / "core", build / "core", ignore=shutil.ignore_patterns(".*"))
    (build / "scorer").mkdir()
    shutil.copy(site / "scorer" / "probe.c", build / "scorer")
    subprocess.run(["sh", "core/build.sh", "probe"], cwd=build, check=True)
    score.PROBE = build / "scorer" / "probe"
    with ThreadPoolExecutor(max_workers=min(os.cpu_count() or 1, 4)) as pool:
        list(pool.map(save_frame, json.load(sys.stdin)))

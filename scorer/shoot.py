#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replay the pinned GBEmulatorShootout against a local RGB24 probe."""
import argparse
import ast
import base64
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path
import tempfile
import time
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

try:
    from PIL import Image, ImageChops, __version__ as PIL_VERSION
except ImportError:
    sys.exit("shoot requires Pillow. Install with python3 -m pip install Pillow")

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent.parent / ".shoot-cache"
REPO = "gbdev/GBEmulatorShootout"
PINS = {
    "fixtures": ("dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d",
                 "71e6ce6d6d6588a3c6c84dfde67806538350f030def6574e85f1d82216df22b8"),
    "published": ("721c9b0b4d2a217cf962be6366593a596ec30b0a",
                  "03df9e003800d84e466c77f2e4c6de94ee2511b2c65d51a00209944ccf7b4dd8"),
}
SIZE = 160, 144
MODELS = {"DMG": "DMG-blob", "CGB": "CGB-E", "SGB": "SGB"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def url(commit):
    return f"https://codeload.github.com/{REPO}/zip/{commit}"


def fetch(key, args):
    commit, digest = PINS[key]
    path = args.cache / (commit + ".zip")
    if path.exists():
        data = path.read_bytes()
    else:
        require(not args.offline, f"missing {key} ZIP in offline cache")
        for attempt in range(3):
            try:
                with urlopen(url(commit), timeout=60) as response:
                    data = response.read()
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    require(sha(data) == digest, f"{key} SHA-256 mismatch, got {sha(data)}. "
            "Check the archive and remove a bad cache entry before retrying.")
    if not path.exists():
        atomic(path, data)
    prefix = f"GBEmulatorShootout-{commit}/"
    with ZipFile(io.BytesIO(data)) as archive:
        return {n[len(prefix):]: archive.read(n) for n in archive.namelist()
                if n.startswith(prefix) and not n.endswith("/")}


# Interpret only the declaration forms present in the pinned testroms modules.
# No execution or importing of downloaded code.
def declarations(src):
    main = ast.parse(src["main.py"])
    order = next(n.value for n in main.body if isinstance(n, ast.Assign)
                 and getattr(n.targets[0], "id", None) == "tests")
    def modules(node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return modules(node.left) + modules(node.right)
        require(isinstance(node, ast.Attribute) and node.attr == "all" and
                node.value.value.id == "testroms", "unexpected suite declaration")
        return [node.value.attr]

    suites = modules(order)
    for suite in suites:
        tree = ast.parse(src[f"testroms/{suite}.py"])
        values = {k: k for k in [*MODELS, "PCM"]}
        helpers = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

        def read(node, env):
            if isinstance(node, ast.Constant):
                return node.value
            if isinstance(node, ast.Name):
                return env[node.id]
            if isinstance(node, (ast.Tuple, ast.List)):
                return [read(x, env) for x in node.elts]
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
                return read(node.left, env) + read(node.right, env)
            if isinstance(node, ast.Call):
                pos = [read(x, env) for x in node.args]
                if isinstance(node.func, ast.Attribute) and node.func.attr == "replace":
                    return read(node.func.value, env).replace(*pos)
                if node.func.id == "Test":
                    return dict(name=pos[0], suite=suite,
                                **{k.arg: read(k.value, env) for k in node.keywords})
                helper = helpers[node.func.id]
                local = dict(env)
                local[helper.args.args[0].arg] = pos[0]
                for stmt in helper.body:
                    if isinstance(stmt, ast.Return):
                        return read(stmt.value, local)
                    local[stmt.targets[0].id] = read(stmt.value, local)
            raise ValueError(f"unrecognized declaration in {suite}")

        for stmt in tree.body:
            if isinstance(stmt, ast.Assign):
                values[stmt.targets[0].id] = read(stmt.value, values)
        yield from values["all"]


def gray(image):
    require(image.size == SIZE, f"unexpected image size {image.size}")
    return image.convert("L", dither=0)


def png(data):
    with Image.open(io.BytesIO(data)) as image:
        return gray(image)


def grade(image, refs):
    # util.compareImage and test.Test. Every pixel must be within 50.
    for label in ("PASS", "FAIL"):
        for name, ref in refs[label].items():
            if ImageChops.difference(image, ref).getextrema()[1] <= 50:
                return label, name
    return ("FAIL" if refs["PASS"] else "INFO"), None


def counts(labels):
    tally = Counter(labels)
    require(tally.keys() <= {"PASS", "FAIL", "INFO", "ERROR", None}, "bad label")
    total = sum(tally[k] for k in ("PASS", "INFO", "FAIL"))
    return dict(passed=total - tally["FAIL"], total=total, PASS=tally["PASS"],
                INFO=tally["INFO"], FAIL=tally["FAIL"], errors=tally["ERROR"],
                missing=tally[None])


def audit(args):
    src, pub = (fetch(k, args) for k in PINS)
    listed = json.loads(pub["tests.json"])
    tests = list(declarations(src))
    names = [x["name"] for x in tests]
    require(len(set(names)) == len(names) == 264 and
            names == [x["name"] for x in listed], "manifest drift")
    emus = {key: json.loads(pub[key + ".json"]) for key in ("docboy", "sameboy")}
    rows, images, roms = [], {}, {}
    for test, meta in zip(tests, listed):
        name = test["name"]
        require(all(test.get(k) == v for k, v in meta.items()), f"metadata drift {name}")
        family = test.get("model", "DMG")
        rom = test.get("rom", name)
        roms[rom] = src["testroms/" + rom]
        files = test.get("result", str(Path(rom).with_suffix(".png")))
        refs = {"PASS": {}, "FAIL": {}}
        hashes = {}
        for file in files if isinstance(files, list) else [files]:
            for status, ref in (("PASS", file), ("FAIL", file[:-4] + ".fail.png")):
                data = src.get("testroms/" + ref)
                if data is not None:
                    refs[status][ref] = png(data)
                    hashes[ref] = sha(data)
        images[name] = refs
        row = dict(meta, suite=test["suite"], rom=rom, romSha256=sha(roms[rom]),
                   family=family, model=MODELS[family], runtime=test["runtime"],
                   features=test.get("required_features", []), references=hashes,
                   labels=[family, test["suite"], *test.get("required_features", [])],
                   publishedCheck={})
        for key, data in emus.items():
            item = data["tests"].get(name)
            row[key] = item["result"] if item else None
            if item:
                frame = base64.b64decode(item["screenshot"], validate=True)
                label, ref = grade(png(frame), refs)
                row["publishedCheck"][key] = dict(
                    result=label, match=ref, pngSha256=sha(frame),
                    startuptime=item["startuptime"], runtime=item["runtime"])
        rows.append(row)
    shared = [r for r in rows if r["docboy"] is not None]
    require(all((r["family"] == "SGB") == (r["docboy"] is None) for r in rows),
            "unexpected DocBoy coverage")
    require(all(not ref["FAIL"] for ref in images.values()), "unexpected negative PNG")
    require(Counter(len(ref["PASS"]) for ref in images.values()) == {0: 3, 1: 260, 3: 1},
            "reference coverage drift")
    summary = {}
    for key, data in emus.items():
        stats = counts(r[key] for r in rows)
        require(stats["total"] == len(data["tests"]), "unknown published row")
        require((stats["passed"], stats["total"]) ==
                {"docboy": (258, 261), "sameboy": (255, 264)}[key], "score drift")
        summary[key] = dict(date=data["date"], all=stats,
                            comparable=counts(r[key] for r in shared),
                            disagreements=[r["name"] for r in rows if r[key] and
                                           r[key] != r["publishedCheck"][key]["result"]])
    sources = {k: dict(commit=c, url=url(c), sha256=d) for k, (c, d) in PINS.items()}
    manifest = dict(rows=len(rows), roms=len(roms), families=Counter(r["family"] for r in rows),
                    noReference=[r["name"] for r in rows if not r["references"]])
    return dict(sources=sources, published=summary, rows=rows, manifest=manifest,
                pillow=PIL_VERSION), images, roms


def unpack(data, requested):
    head, sep, pixels = data.partition(b"\n")
    require(sep and len(pixels) == SIZE[0] * SIZE[1] * 3,
            f"expected one JSON line then 69120 RGB bytes, got {len(pixels)} frame bytes")
    try:
        header = json.loads(head.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("invalid probe JSON header") from None
    require(isinstance(header, dict), "expected a probe JSON object")
    for key in ("ticks", "pc", "ff82", "audioChanges"):
        require(type(header.get(key)) is int and header[key] >= 0,
                f"invalid or missing probe field {key}")
    require(header["pc"] <= 65535 and header["ff82"] <= 255, "pc or ff82 out of range")
    require(isinstance(header.get("reg"), str) and
            re.fullmatch("[a-fA-F0-9]{12}", header["reg"]), "bad probe register string")
    require(type(header.get("stop")) is bool, "bad probe stop flag")
    # Allow rounding to the end of an instruction, record both clock counts.
    require(abs(header["ticks"] - requested) <= 32,
            f"requested {requested} ticks but received {header['ticks']}")
    meta = {k: header[k] for k in ("reg", "ff82", "audioChanges", "stop", "ticks", "pc")}
    require(header.get("frames",0)>0,"No completed frame")
    return meta, Image.frombytes("RGB", SIZE, pixels)


def poll(args, row, rom, steps):
    # A 10 Hz grid gives the same observations as cold starts, in one run.
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / Path(row["rom"]).name
        file.write_bytes(rom)
        deadline = (args.hz * steps + 5) // 10
        run = subprocess.run([str(args.probe), str(file), row["model"], str(deadline),
                              "-", "polls", str(args.hz)], cwd=tmp, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=args.timeout)
        require(run.returncode == 0, f"probe exit status {run.returncode}")
    offset = 0
    for step in range(1, steps+1):
        requested = (args.hz * step + 5) // 10
        newline = run.stdout.find(b"\n", offset)
        require(newline >= offset, "missing measurement")
        end = newline + 1 + 160*144*3
        meta, image = unpack(run.stdout[offset:end], requested)
        yield requested, meta, image
        offset = end
    require(offset == len(run.stdout), "extra data after last frame")


def diagnostic(actual, refs):
    details = []
    for name, target in refs["PASS"].items():
        diff = ImageChops.difference(actual, target)
        mask = diff.point([0] * 51 + [255] * 205)
        box = mask.getbbox()
        item = dict(reference=name, pixelsOver50=mask.histogram()[255],
                    maxDelta=diff.getextrema()[1], box=box)
        if box:
            y = box[1]
            x = mask.crop((0, y, SIZE[0], y + 1)).getbbox()[0]
            item["first"] = dict(x=x, y=y, actual=actual.getpixel((x, y)),
                                 expected=target.getpixel((x, y)))
        details.append(item)
    return sorted(details, key=lambda x: (x["pixelsOver50"], x["maxDelta"]))


def replay(args, row, refs, rom):
    # Same startup allowance as the DocBoy adapter. Also report the
    # stricter deadline with zero allowance on exactly the same run.
    strict = round((row["runtime"] + 5) * 10)
    steps = strict + 10
    row.update(comparable=row["docboy"] is not None, deadlineTicks=(steps*args.hz+5)//10,
               samples=0, earlyOnly=False)
    if any(im.getextrema()[0] == im.getextrema()[1] for im in refs["PASS"].values()):
        row["warning"] = "Solid reference. A blank frame can match without exercising STOP."
    target = None
    try:
        first = None
        for target, meta, image in poll(args, row, rom, steps):
            row["samples"] += 1
            label, ref = grade(gray(image), refs)
            if row["samples"] == strict:
                row["zeroAllowance"] = "PASS" if first else label
            if first is None or target == row["deadlineTicks"]:
                end = dict(requestedTicks=target, observation=meta, result=label, match=ref,
                           rgbSha256=sha(image.tobytes()))
                if label == "PASS" and first is None:
                    first = end
        row.update(first or end, terminal=end["result"])
        if end["result"] == "FAIL":
            row["differences"] = diagnostic(gray(image), refs)
        if first and end["result"] != "PASS":
            row.update(earlyOnly=True, terminalEvidence=end)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        if isinstance(exc, subprocess.TimeoutExpired):
            message = f"probe exceeded {args.timeout} seconds"
        elif isinstance(exc, OSError):
            message = f"probe I/O error {exc.errno}"
        else:
            message = str(exc)
        row.update(result="ERROR", error=message, requestedTicks=target)
    return row


def aggregate(rows):
    scored = counts(r["result"] for r in rows)
    end = counts(r.get("terminal") for r in rows)
    return dict(expected=len(rows), **scored, terminal=end,
                score=None if scored["errors"] or not rows else f"{scored['passed']}/{scored['total']}",
                earlyOnly=[r["name"] for r in rows if r["earlyOnly"]],
                failures=[r["name"] for r in rows if r["result"] == "FAIL"],
                errorsByName={r["name"]: r["error"] for r in rows if r["result"] == "ERROR"})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=CACHE, help="verified ZIP cache")
    p.add_argument("--offline", action="store_true", help="require the cached ZIPs")
    p.add_argument("--audit", action="store_true", help="check published scores only")
    p.add_argument("--probe", type=Path, default=HERE / "probe")
    p.add_argument("--output", "--out", type=Path, help="default is site/board.json")
    p.add_argument("--test", action="append", help="exact name, requires separate output")
    p.add_argument("--jobs", "-j", type=int, default=4, help="parallel rows")
    p.add_argument("--hz", type=int, default=2**22, help="base clocks per second")
    p.add_argument("--timeout", type=int, default=120, help="wall seconds per process")
    args = p.parse_args()
    default = HERE.parent / "board.json"
    if min(args.jobs, args.timeout) <= 0 or args.hz < 10:
        p.error("jobs and timeout must be positive and hz at least 10")
    if args.test and (not args.output or args.output.resolve() == default or args.audit):
        p.error("use --test only with a separate --output file and a probe")
    if args.audit and args.output:
        p.error("--audit prints a report and never writes a board")
    args.probe = args.probe.resolve()
    if args.output and args.output.resolve() in (args.probe, Path(__file__).resolve()):
        p.error("choose an output separate from the scorer and probe")
    if not args.audit and not (args.probe.is_file() and os.access(args.probe, os.X_OK)):
        p.error("missing or non-executable probe. Set --probe or use --audit")
    board, images, roms = audit(args)
    if args.audit:
        print(json.dumps({k: v for k, v in board.items() if k != "rows"}, indent=2))
        return int(any(x["disagreements"] for x in board["published"].values()))
    rows = board["rows"]
    if args.test:
        wanted = {x.replace("/\u200b", "/").strip() for x in args.test}
        rows = [r for r in rows if r["name"] in wanted]
        if len(rows) != len(wanted):
            p.error("unknown test name, use the complete published row label")
    board.update(scope="selection" if args.test else "full", probeSha256=sha(args.probe.read_bytes()),
                 scorerSha256=sha(Path(__file__).read_bytes()),
                 method=dict(hz=args.hz, models=MODELS, startupAllowance=1, slackSeconds=5,
                             intervalSeconds=0.1, color="normal", maxLumaError=50,
                             schedule="first match plus deadline",
                             maxTickDifference=32, timeoutSeconds=args.timeout,
                             rule="build.py credits PASS and INFO. ERROR is unscored."))
    def run(row):
        return replay(args, row, images[row["name"]], roms[row["rom"]])

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        board["rows"] = list(pool.map(run, rows))
    require(board["probeSha256"] == sha(args.probe.read_bytes()), "probe changed during replay")
    shared = [r for r in board["rows"] if r["comparable"]]
    board["all"] = aggregate(board["rows"])
    board["comparable"] = aggregate(shared)
    board["withoutStartupAllowance"] = counts(r.get("zeroAllowance","ERROR") for r in shared)
    board["complete"] = not args.test and not board["all"]["errors"]
    atomic(args.output or default, (json.dumps(board, indent=2) + "\n").encode())
    print(json.dumps({k: board[k] for k in ("scope", "complete", "comparable", "all")}, indent=2))
    return 1 if board["all"]["errors"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, BadZipFile) as exc:
        message = (exc.strerror or type(exc).__name__) if isinstance(exc, OSError) else str(exc)
        sys.exit(f"shoot: {message}")

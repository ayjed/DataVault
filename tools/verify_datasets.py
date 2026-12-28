"""Check the pinned reference snapshots and complete notices offline, before publication."""

from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
import zipfile
from pathlib import Path

from tools import generate_cldr_snapshot as cldr
from tools import generate_iana_timezone_snapshot as tzdb

# Reviewed, LF-normalized files, independent of the checksums stored in the JSON itself.
PINS = {
    "cldr-49.json": "f01009ac1667a77dc7ea0bbfc63b7a4a99a3ae3f1bf70e0f921417144fd8adf2",
    "iana-tzdb-2026f.json": "cc1ab61493575bf7901b2efcf2b6a12205beba473be4cb7360ef8597f3331b66",
    "CLDR_LICENSE.txt": "65eb33419e22a297550a811b5b535f5e532f9a7e0114b516c0ea18afd53c3804",
    "IANA_TZDB_LICENSE.txt": "03c2569cc56136ccf00a46bf718109de643734b3a410e946a8a69b39b1ef9655",
    "LICENSE": "95c7762f239670e860e0caca46b77dfacf306b7e4a11ecbfa0da7114aa7ee474",
}
SOURCES = {"cldr-49.json": cldr, "iana-tzdb-2026f.json": tzdb}


def verify_file(name: str, content: bytes) -> None:
    if name in SOURCES:
        source = SOURCES[name]
        snapshot = json.loads(content)
        expected = {
            "source": source.SOURCE,
            "version": source.VERSION,
            "license": source.LICENSE,
            "source_sha256": source.EXPECTED,
        }
        for field, value in expected.items():
            if not isinstance(snapshot, dict) or snapshot.get(field) != value:
                raise ValueError(f"{name}: incorrect or missing {field}")

    if hashlib.sha256(content.replace(b"\r\n", b"\n")).hexdigest() != PINS[name]:
        raise ValueError(f"{name}: content differs from reviewed SHA-256")


def verify_tree(root: Path) -> None:
    for name in PINS:
        folder = root if name == "LICENSE" else root / "src/datavault/data"
        verify_file(name, (folder / name).read_bytes())


def verify_dist(dist: Path) -> None:
    wheels = list(dist.glob("*.whl"))
    sources = list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        raise ValueError("expected one wheel and one source distribution")
    root = sources[0].name.removesuffix(".tar.gz")
    with zipfile.ZipFile(wheels[0]) as wheel, tarfile.open(sources[0], "r:gz") as sdist:
        wheel_names = wheel.namelist()
        source_names = sdist.getnames()
        for name in PINS:
            if name == "LICENSE":
                wpath = f"{root}.dist-info/licenses/LICENSE"
                spath = f"{root}/LICENSE"
            else:
                wpath = f"datavault/data/{name}"
                spath = f"{root}/src/{wpath}"
            if wheel_names.count(wpath) != 1:
                raise ValueError(f"wheel: expected one {wpath}")
            if source_names.count(spath) != 1 or not sdist.getmember(spath).isfile():
                raise ValueError(f"sdist: expected one regular file at {spath}")
            verify_file(name, wheel.read(wpath))
            stream = sdist.extractfile(spath)
            if stream is None:
                raise ValueError(f"sdist: unreadable {spath}")
            with stream:
                verify_file(name, stream.read())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="Also check a built wheel and sdist")
    args = parser.parse_args()
    try:
        verify_tree(Path(__file__).resolve().parents[1])
        if args.dist is not None:
            verify_dist(args.dist)
    except (OSError, ValueError, zipfile.BadZipFile, tarfile.TarError) as exc:
        parser.error(str(exc))
    print("Verified CLDR, IANA tzdb and notices.")


if __name__ == "__main__":
    main()

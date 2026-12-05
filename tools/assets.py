#!/usr/bin/env python3
"""Validate and package the GPUpad asset repository."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Iterable
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = {
    "sessions": ("session", ".gpjs"),
    "actions": ("action", ".js"),
    "libs": ("lib", ".js"),
}
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TAG_PATTERN = ID_PATTERN
REQUIRED_FIELDS = {"name", "description", "tags"}
PROHIBITED_FIELDS = {
    "entry", "id", "minimumGpupadVersion", "schemaVersion", "type"
}
TEXT_SUFFIXES = {
    ".comp", ".frag", ".fx", ".glsl", ".gpjs", ".h", ".hlsl",
    ".hlsli", ".js", ".json", ".md", ".mesh", ".qml", ".rcall",
    ".rchit", ".rgen", ".rint", ".rmiss", ".slang", ".task", ".tesc",
    ".tese", ".txt", ".vert", ".vs",
}
RELATIVE_REFERENCE_PATTERN = re.compile(
    r"(?P<quote>[\"'])(?P<path>(?:\.\.[\\/])+[^\"']+)(?P=quote)"
)
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


class ValidationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Asset:
    collection: str
    prefix: str
    path: Path
    metadata: dict
    entry: str

    @property
    def id(self) -> str:
        return self.path.name


def fail(message: str) -> None:
    raise ValidationError(message)


def relative_posix(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"{relative_posix(path, ROOT)}: invalid JSON: {error}")
    if not isinstance(value, dict):
        fail(f"{relative_posix(path, ROOT)}: expected a JSON object")
    return value


def normalized_metadata_bytes(metadata: dict) -> bytes:
    return (json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True)
            + "\n").encode("utf-8")


def validate_metadata(collection: str, asset_dir: Path, metadata: dict) -> None:
    label = relative_posix(asset_dir, ROOT)
    missing = sorted(REQUIRED_FIELDS - metadata.keys())
    if missing:
        fail(f"{label}/asset.json: missing fields: {', '.join(missing)}")
    prohibited = sorted(PROHIBITED_FIELDS & metadata.keys())
    if prohibited:
        fail(f"{label}/asset.json: prohibited fields: {', '.join(prohibited)}")

    for field in ("name", "description"):
        if not isinstance(metadata[field], str) or not metadata[field].strip():
            fail(f"{label}/asset.json: {field} must be a non-empty string")

    tags = metadata["tags"]
    if not isinstance(tags, list) or not tags:
        fail(f"{label}/asset.json: tags must be a non-empty array")
    if len(tags) != len(set(tags)):
        fail(f"{label}/asset.json: tags must be unique")
    for tag in tags:
        if not isinstance(tag, str) or not TAG_PATTERN.fullmatch(tag):
            fail(f"{label}/asset.json: invalid tag {tag!r}")


def infer_entry(collection: str, asset_dir: Path) -> str:
    if collection == "actions":
        candidates = [asset_dir / "script.js"]
        if not candidates[0].is_file():
            fail(f"{relative_posix(asset_dir, ROOT)}: missing action entry script.js")
    else:
        suffix = COLLECTIONS[collection][1]
        candidates = sorted(asset_dir.glob(f"*{suffix}"))
        if len(candidates) != 1:
            fail(
                f"{relative_posix(asset_dir, ROOT)}: expected exactly one "
                f"top-level {suffix} entry, found {len(candidates)}"
            )
    return candidates[0].name


def asset_files(asset: Asset) -> list[Path]:
    files: list[Path] = []
    casefolded: dict[str, str] = {}
    for path in sorted(asset.path.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_symlink():
            fail(f"{relative_posix(path, ROOT)}: symlinks are not allowed")
        if path.is_dir():
            continue
        relative = relative_posix(path, asset.path)
        folded = relative.casefold()
        if folded in casefolded:
            fail(
                f"{relative_posix(asset.path, ROOT)}: case-insensitive collision: "
                f"{casefolded[folded]} and {relative}"
            )
        casefolded[folded] = relative
        files.append(path)
    return files


def validate_text_paths(asset: Asset, files: Iterable[Path]) -> None:
    asset_root = asset.path.resolve()
    for path in files:
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            fail(f"{relative_posix(path, ROOT)}: expected UTF-8 text")
        for match in RELATIVE_REFERENCE_PATTERN.finditer(text):
            reference = match.group("path").replace("\\", "/")
            candidate = (path.parent / Path(*reference.split("/"))).resolve()
            try:
                candidate.relative_to(asset_root)
            except ValueError:
                fail(
                    f"{relative_posix(path, ROOT)}: reference escapes the asset "
                    f"directory: {match.group('path')}"
                )


def discover_assets() -> list[Asset]:
    assets: list[Asset] = []
    global_ids: dict[str, str] = {}
    for collection, (prefix, _) in COLLECTIONS.items():
        collection_dir = ROOT / collection
        if not collection_dir.is_dir():
            fail(f"missing collection directory: {collection}")
        for asset_dir in sorted(collection_dir.iterdir(), key=lambda item: item.name):
            if asset_dir.name.startswith("."):
                continue
            if not asset_dir.is_dir():
                fail(f"{collection}/{asset_dir.name}: expected an asset directory")
            if not ID_PATTERN.fullmatch(asset_dir.name):
                fail(f"{collection}/{asset_dir.name}: directory name is not kebab-case")
            manifest = asset_dir / "asset.json"
            if not manifest.is_file():
                fail(f"{collection}/{asset_dir.name}: missing asset.json")
            metadata = load_json(manifest)
            validate_metadata(collection, asset_dir, metadata)
            entry = infer_entry(collection, asset_dir)
            asset = Asset(collection, prefix, asset_dir, metadata, entry)
            files = asset_files(asset)
            validate_text_paths(asset, files)
            previous = global_ids.get(asset.id)
            if previous:
                fail(f"duplicate asset id {asset.id!r}: {previous} and {collection}")
            global_ids[asset.id] = collection
            assets.append(asset)
    return assets


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_deterministic_zip(asset: Asset, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in asset_files(asset):
            relative = PurePosixPath(asset.id) / PurePosixPath(
                relative_posix(path, asset.path)
            )
            info = zipfile.ZipInfo(relative.as_posix(), ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compresslevel=9)


def release_url(repository: str, tag: str, filename: str) -> str:
    return (
        f"https://github.com/{repository}/releases/download/"
        f"{quote(tag, safe='')}/{quote(filename, safe='')}"
    )


def file_descriptor(path: Path, repository: str, tag: str) -> dict:
    return {
        "url": release_url(repository, tag, path.name),
        "size": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def package_assets(assets: list[Asset], repository: str, tag: str, output: Path) -> Path:
    packages = output / "packages"
    if output.exists():
        shutil.rmtree(output)
    packages.mkdir(parents=True)
    catalog: dict[str, object] = {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "sessions": [],
        "actions": [],
        "libs": [],
    }

    for asset in assets:
        with tempfile.TemporaryDirectory(dir=output) as temporary:
            temporary_dir = Path(temporary)
            provisional = temporary_dir / "asset.zip"
            write_deterministic_zip(asset, provisional)
            revision = sha256_file(provisional)[:12]
            basename = f"{asset.prefix}-{asset.id}-{revision}"

            archive_path = packages / f"{basename}.zip"
            shutil.move(provisional, archive_path)

            metadata_path = packages / f"{basename}.json"
            metadata_path.write_bytes(normalized_metadata_bytes(asset.metadata))

            entry = dict(asset.metadata)
            entry["id"] = asset.id
            entry["entry"] = asset.entry
            entry["archive"] = file_descriptor(archive_path, repository, tag)
            entry["metadata"] = file_descriptor(metadata_path, repository, tag)

            preview_source = asset.path / "preview.png"
            if preview_source.is_file():
                preview_path = packages / f"{basename}.png"
                shutil.copyfile(preview_source, preview_path)
                entry["preview"] = file_descriptor(preview_path, repository, tag)

            collection_entries = catalog[asset.collection]
            assert isinstance(collection_entries, list)
            collection_entries.append(entry)

    catalog_path = output / "catalog.json"
    catalog_path.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return catalog_path


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate", help="validate source assets")
    package = subparsers.add_parser("package", help="validate and package all assets")
    package.add_argument(
        "--repository",
        default=os.environ.get("GITHUB_REPOSITORY", "houmain/gpupad-assets"),
    )
    package.add_argument("--release-tag", default="assets")
    package.add_argument("--output", type=Path, default=ROOT / "dist")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    try:
        assets = discover_assets()
        print(f"Validated {len(assets)} assets.")
        if arguments.command == "package":
            catalog = package_assets(
                assets, arguments.repository, arguments.release_tag, arguments.output
            )
            print(f"Wrote {catalog}")
    except ValidationError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


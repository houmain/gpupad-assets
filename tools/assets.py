#!/usr/bin/env python3
"""Validate, package and publish GPUpad assets."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = {
    "sessions": ("session", ".gpjs"),
    "actions": ("action", ".js"),
    "libs": ("lib", ".js"),
}
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TAG_PATTERN = ID_PATTERN
DESCRIPTION_LIMIT = 240
README_FIELD_PATTERN = re.compile(r"`(tags|dependencies|when):\s*([^`]*)`", re.IGNORECASE)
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
    readme: Path
    preview: Path | None
    files: tuple[Path, ...]

    @property
    def id(self) -> str:
        return self.path.name


def fail(message: str) -> None:
    raise ValidationError(message)


def relative_posix(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def find_named_file(directory: Path, name: str) -> Path | None:
    matches = [
        path for path in directory.iterdir()
        if path.is_file() and path.name.casefold() == name.casefold()
    ]
    if len(matches) > 1:
        fail(
            f"{relative_posix(directory, ROOT)}: multiple files named "
            f"{name!r} ignoring case"
        )
    return matches[0] if matches else None


def parse_readme(path: Path) -> dict:
    try:
        readme = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        fail(f"{relative_posix(path, ROOT)}: expected UTF-8 text: {error}")
    lines = readme.split("\n")
    heading = re.fullmatch(r"\ufeff?#\s+(.+)", lines[0].rstrip())
    if not heading:
        fail(f"{relative_posix(path, ROOT)}: expected '# Name'")

    fields = {}
    i = 1
    while i < len(lines):
        field = README_FIELD_PATTERN.fullmatch(lines[i].strip())
        if not field:
            break
        fields[field.group(1).lower()] = field.group(2)
        i += 1

    description = re.sub(r"\s+", " ", "\n".join(lines[i:]).strip())
    if len(description) > DESCRIPTION_LIMIT:
        description = description[: DESCRIPTION_LIMIT - 1].rstrip() + "…"
    metadata = {
        "name": heading.group(1).strip(),
        "tags": [tag.strip() for tag in fields.get("tags", "").split(",") if tag.strip()],
        "description": description,
    }
    if "dependencies" in fields:
        metadata["dependencies"] = [ref.strip() for ref in fields["dependencies"].split(",")]
    return metadata


def validate_metadata(asset_dir: Path, metadata: dict) -> None:
    label = relative_posix(asset_dir, ROOT)
    for field in ("name", "description"):
        if not isinstance(metadata[field], str) or not metadata[field].strip():
            fail(f"{label}/readme.md: {field} must be non-empty")

    tags = metadata["tags"]
    if len(tags) != len(set(tags)):
        fail(f"{label}/readme.md: tags must be unique")
    for tag in tags:
        if not isinstance(tag, str) or not TAG_PATTERN.fullmatch(tag):
            fail(f"{label}/readme.md: invalid tag {tag!r}")


def infer_entry(collection: str, asset_dir: Path) -> str:
    if collection == "actions":
        candidates = [asset_dir / "script.js"]
        if not candidates[0].is_file():
            fail(f"{relative_posix(asset_dir, ROOT)}: missing action entry script.js")
    else:
        suffix = COLLECTIONS[collection][1]
        candidates = sorted(asset_dir.glob(f"*{suffix}"))
        if collection == "libs" and (asset_dir / "CMakeLists.txt").is_file():
            if candidates:
                fail(f"{relative_posix(asset_dir, ROOT)}: ambiguous library entry")
            return "CMakeLists.txt"
        if len(candidates) != 1:
            fail(
                f"{relative_posix(asset_dir, ROOT)}: expected exactly one "
                f"top-level {suffix} entry, found {len(candidates)}"
            )
    return candidates[0].name


def asset_files(asset_dir: Path, entry: str) -> tuple[Path, ...]:
    files: list[Path] = []
    casefolded: dict[str, str] = {}
    for path in sorted(asset_dir.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_symlink():
            fail(f"{relative_posix(path, ROOT)}: symlinks are not allowed")
        if path.is_dir():
            continue
        if entry == "CMakeLists.txt" and path.suffix.lower() in {".dll", ".so", ".dylib"}:
            fail(f"{relative_posix(path, ROOT)}: native libraries must be source-only")
        relative = relative_posix(path, asset_dir)
        folded = relative.casefold()
        if folded in casefolded:
            fail(
                f"{relative_posix(asset_dir, ROOT)}: case-insensitive collision: "
                f"{casefolded[folded]} and {relative}"
            )
        casefolded[folded] = relative
        files.append(path)
    return tuple(files)


def validate_text_paths(asset: Asset) -> None:
    asset_root = asset.path.resolve()
    for path in asset.files:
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


def validate_dependencies(assets: list[Asset]) -> None:
    by_path = {f"{asset.collection}/{asset.id}": asset for asset in assets}
    checked: set[str] = set()

    def visit(key: str, parents: list[str]) -> None:
        if key in checked:
            return
        if key in parents:
            fail("cyclic dependency: " + " -> ".join(parents + [key]))
        dependencies = by_path[key].metadata.get("dependencies", [])
        if len(set(dependencies)) != len(dependencies):
            fail(f"{key}: duplicate dependency")
        for dependency in dependencies:
            collection, _, asset_id = dependency.partition("/")
            if collection not in COLLECTIONS or not ID_PATTERN.fullmatch(asset_id):
                fail(f"{key}: invalid dependency {dependency!r}")
            # GPUpad also resolves dependencies from its application directories.
            if dependency in by_path:
                visit(dependency, parents + [key])
        checked.add(key)

    for key in by_path:
        visit(key, [])


def discover_assets() -> list[Asset]:
    assets: list[Asset] = []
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
            readme = find_named_file(asset_dir, "readme.md")
            if readme is None:
                fail(f"{collection}/{asset_dir.name}: missing readme.md")
            metadata = parse_readme(readme)
            validate_metadata(asset_dir, metadata)
            entry = infer_entry(collection, asset_dir)
            preview = find_named_file(asset_dir, "preview.png")
            asset = Asset(
                collection, prefix, asset_dir, metadata, entry, readme, preview,
                asset_files(asset_dir, entry),
            )
            validate_text_paths(asset)
            assets.append(asset)
    validate_dependencies(assets)
    return assets


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_zip_entry(archive: zipfile.ZipFile, name: PurePosixPath, source: Path) -> None:
    info = zipfile.ZipInfo(name.as_posix(), ZIP_TIMESTAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    archive.writestr(info, source.read_bytes(), compresslevel=9)


def write_deterministic_zip(asset: Asset, destination: Path) -> None:
    with zipfile.ZipFile(destination, "w") as archive:
        for path in asset.files:
            name = PurePosixPath(asset.id) / relative_posix(path, asset.path)
            write_zip_entry(archive, name, path)


def write_catalog_zip(assets: list[Asset], destination: Path) -> None:
    with zipfile.ZipFile(destination, "w") as archive:
        for asset in assets:
            directory = PurePosixPath("catalog", asset.collection, asset.id)
            write_zip_entry(archive, directory / "readme.md", asset.readme)
            if asset.preview is not None:
                write_zip_entry(archive, directory / "preview.png", asset.preview)


def release_url(repository: str, tag: str, filename: str) -> str:
    return (
        f"https://github.com/{repository}/releases/download/"
        f"{quote(tag, safe='')}/{quote(filename, safe='')}"
    )


def git_output(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def package_assets(
    assets: list[Asset], repository: str, tag: str, output: Path
) -> dict[Path, str]:
    # A shallow checkout can make unchanged assets appear newly updated.
    has_history = (
        (ROOT / ".git").exists()
        and shutil.which("git") is not None
        and git_output("rev-parse", "--is-shallow-repository") == "false"
    )
    packages = output / "packages"
    if output.exists():
        shutil.rmtree(output)
    packages.mkdir(parents=True)
    catalog: dict = {collection: [] for collection in COLLECTIONS}

    files: dict[Path, str] = {}
    for asset in assets:
        provisional = packages / "asset.tmp"
        write_deterministic_zip(asset, provisional)
        sha256 = sha256_file(provisional)
        archive_path = packages / f"{asset.prefix}-{asset.id}-{sha256[:12]}.zip"
        provisional.rename(archive_path)
        files[archive_path] = sha256

        entry = dict(asset.metadata)
        entry["id"] = asset.id
        entry["entry"] = asset.entry
        entry["archive"] = {
            "url": release_url(repository, tag, archive_path.name),
            "size": archive_path.stat().st_size,
            "sha256": sha256,
        }
        if has_history:
            updated_at = git_output(
                "log", "-1", "--format=%cI", "--", relative_posix(asset.path, ROOT)
            )
            if updated_at:
                entry["updatedAt"] = updated_at

        catalog[asset.collection].append(entry)

    catalog_zip_path = output / "catalog.zip"
    write_catalog_zip(assets, catalog_zip_path)
    files[catalog_zip_path] = sha256_file(catalog_zip_path)
    catalog["bundle"] = {
        "url": release_url(repository, tag, catalog_zip_path.name),
        "sha256": files[catalog_zip_path],
    }

    # Publish the catalog only after all the files it references.
    catalog_path = output / "catalog.json"
    catalog_path.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    files[catalog_path] = sha256_file(catalog_path)
    return files


def publish_assets(files: dict[Path, str], repository: str, tag: str) -> None:
    release = ["gh", "release", "--repo", repository]
    result = subprocess.run(
        [*release, "view", tag, "--json", "assets"], capture_output=True, text=True
    )
    if result.returncode == 0:
        published = {
            asset["name"]: asset.get("digest") for asset in json.loads(result.stdout)["assets"]
        }
    elif "release not found" in result.stderr.lower():
        subprocess.run(
            [*release, "create", tag, "--title", "GPUpad Assets",
             "--notes", "Assets consumed by GPUpad's Asset Browser."],
            check=True,
        )
        published = {}
    else:
        fail(result.stderr.strip() or "Could not read the GitHub release")

    for path, digest in files.items():
        remote = published.pop(path.name, "")
        if remote == f"sha256:{digest}":
            continue
        # Older release assets may only have the hash in the package name.
        if remote is None and path.name.endswith(f"-{digest[:12]}.zip"):
            continue
        subprocess.run([*release, "upload", tag, path, "--clobber"], check=True)

    # Only remove obsolete packages after the new catalog is available.
    for name in published:
        if re.fullmatch(r"(session|action|lib)-[a-z0-9-]+-[0-9a-f]{12}\.zip", name):
            subprocess.run([*release, "delete-asset", tag, name, "--yes"], check=True)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate", help="validate source assets")
    for command, help_text in (
        ("package", "validate and package all assets"),
        ("publish", "package assets and update the GitHub release"),
    ):
        subparser = subparsers.add_parser(command, help=help_text)
        subparser.add_argument(
            "--repository",
            default=os.environ.get("GITHUB_REPOSITORY", "houmain/gpupad-assets"),
        )
        subparser.add_argument("--release-tag", default="assets")
        subparser.add_argument("--output", type=Path, default=ROOT / "dist")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    try:
        assets = discover_assets()
        print(f"Validated {len(assets)} assets.")
        if arguments.command != "validate":
            files = package_assets(
                assets, arguments.repository, arguments.release_tag, arguments.output
            )
            print(f"Wrote {arguments.output / 'catalog.json'}")
            if arguments.command == "publish":
                publish_assets(files, arguments.repository, arguments.release_tag)
    except (ValidationError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


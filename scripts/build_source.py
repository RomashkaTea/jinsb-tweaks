#!/usr/bin/env python3
"""Build the jinsb source in docs/ from source.json and tweaks/*.

Usage:
    python3 scripts/build_source.py             rebuild docs/
    python3 scripts/build_source.py --check     fail if docs/ is stale
    python3 scripts/build_source.py --out DIR   write somewhere else

The output matches jinsb's tools/make_source.py format:

    repo.json
    icon.png
    packages/<id>-<version>.json
    icons/<id>.png
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = ("id", "name", "version", "author", "description", "section", "only", "app")
KINDS = {"switch", "slider", "text", "choice", "note"}
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
APP_RE = re.compile(r"[A-Za-z0-9.-]+")


class BuildError(Exception):
    pass


def load_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        raise BuildError(f"{rel(path)}: {exc.strerror}")
    except json.JSONDecodeError as exc:
        raise BuildError(f"{rel(path)}: invalid JSON: {exc}")


def rel(path):
    try:
        return os.path.relpath(path, ROOT)
    except ValueError:
        return path


def text(value):
    return value if isinstance(value, str) and value else None


def check_prefs(name, prefs):
    if prefs is None:
        return
    if not isinstance(prefs, list):
        raise BuildError(f"{name}: \"prefs\" must be a list")
    for index, row in enumerate(prefs):
        where = f"{name}: prefs[{index}]"
        if not isinstance(row, dict):
            raise BuildError(f"{where}: must be an object")
        kind = row.get("kind")
        if kind not in KINDS:
            raise BuildError(f"{where}: \"kind\" must be one of {sorted(KINDS)}")
        if text(row.get("title")) is None:
            raise BuildError(f"{where}: needs a non-empty \"title\"")
        if kind != "note" and text(row.get("key")) is None:
            raise BuildError(f"{where}: needs a non-empty \"key\"")
        if kind == "slider":
            lo, hi, step = row.get("min"), row.get("max"), row.get("step")
            for label, value in (("min", lo), ("max", hi)):
                if value is not None and not isinstance(value, (int, float)):
                    raise BuildError(f"{where}: \"{label}\" must be a number")
            if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and hi <= lo:
                raise BuildError(f"{where}: \"max\" must be greater than \"min\"")
            if step is not None and (not isinstance(step, (int, float)) or step <= 0):
                raise BuildError(f"{where}: \"step\" must be a positive number")
        if kind == "choice":
            options = row.get("options")
            if not isinstance(options, list) or not options or not all(text(o) for o in options):
                raise BuildError(f"{where}: \"options\" must be a non-empty list of strings")


def load_source():
    src = load_json(os.path.join(ROOT, "source.json"))
    if not isinstance(src, dict):
        raise BuildError("source.json: must be an object")
    if text(src.get("name")) is None:
        raise BuildError("source.json: needs a non-empty \"name\"")
    if src.get("description") is not None and not isinstance(src["description"], str):
        raise BuildError("source.json: \"description\" must be a string")
    icon_name = src.get("icon", "icon.png")
    if not isinstance(icon_name, str) or not icon_name:
        raise BuildError("source.json: \"icon\" must be a file name")
    icon_path = os.path.join(ROOT, icon_name)
    if not os.path.isfile(icon_path):
        raise BuildError(f"source.json: icon {icon_name!r} was not found")
    return src, icon_path


def load_tweaks():
    folder = os.path.join(ROOT, "tweaks")
    if not os.path.isdir(folder):
        raise BuildError("tweaks/: folder was not found")
    packages = []
    seen = {}
    for name in sorted(os.listdir(folder)):
        directory = os.path.join(folder, name)
        manifest = os.path.join(directory, "package.json")
        if not os.path.isdir(directory) or not os.path.isfile(manifest):
            continue
        package = load_json(manifest)
        if not isinstance(package, dict):
            raise BuildError(f"{rel(manifest)}: must be an object")
        for key in ("id", "name", "version"):
            if text(package.get(key)) is None:
                raise BuildError(f"{rel(manifest)}: needs a non-empty \"{key}\"")
        identifier = package["id"]
        if not ID_RE.fullmatch(identifier):
            raise BuildError(f"{rel(manifest)}: \"id\" may hold letters, digits, \".\", \"-\", \"_\"")
        if identifier in seen:
            raise BuildError(f"{rel(manifest)}: id {identifier!r} is already used by {seen[identifier]}")
        seen[identifier] = rel(manifest)
        if package.get("only") not in (None, "duo", "bar"):
            raise BuildError(f"{rel(manifest)}: \"only\" must be \"duo\" or \"bar\"")
        if "app" in package and (not isinstance(package["app"], str) or not APP_RE.fullmatch(package["app"])):
            raise BuildError(f"{rel(manifest)}: \"app\" must be a bundle identifier")
        for key in ("author", "description", "section"):
            if package.get(key) is not None and not isinstance(package[key], str):
                raise BuildError(f"{rel(manifest)}: \"{key}\" must be a string")
        check_prefs(rel(manifest), package.get("prefs"))
        script_path = os.path.join(directory, "tweak.js")
        if not os.path.isfile(script_path):
            raise BuildError(f"{rel(manifest)}: no tweak.js beside it")
        try:
            with open(script_path, encoding="utf-8") as handle:
                script = handle.read()
        except OSError as exc:
            raise BuildError(f"{rel(script_path)}: {exc.strerror}")
        if not script.strip():
            raise BuildError(f"{rel(script_path)}: script is empty")
        icon_path = os.path.join(directory, "icon.png")
        packages.append((package, script, icon_path if os.path.isfile(icon_path) else None))
    if not packages:
        raise BuildError("tweaks/: no tweak found (expected tweaks/<Name>/package.json and tweak.js)")
    return packages


def build_into(output):
    src, source_icon = load_source()
    packages = load_tweaks()
    os.makedirs(os.path.join(output, "packages"))
    os.makedirs(os.path.join(output, "icons"))

    repo = {"name": src["name"], "description": src.get("description", ""), "packages": []}
    shutil.copyfile(source_icon, os.path.join(output, "icon.png"))
    repo["icon"] = "icon.png"

    for package, script, icon in packages:
        body = {key: package[key] for key in INDEX if key in package}
        body["prefs"] = package.get("prefs", [])
        body["script"] = script
        data = json.dumps(body, ensure_ascii=False, indent=1).encode("utf-8")
        package_file = f"packages/{package['id']}-{package['version']}.json"
        with open(os.path.join(output, package_file), "wb") as handle:
            handle.write(data)
        entry = {key: package[key] for key in INDEX if key in package}
        entry["file"] = package_file
        entry["sha256"] = hashlib.sha256(data).hexdigest()
        if icon:
            icon_file = f"icons/{package['id']}.png"
            shutil.copyfile(icon, os.path.join(output, icon_file))
            entry["icon"] = icon_file
        repo["packages"].append(entry)

    with open(os.path.join(output, "repo.json"), "w", encoding="utf-8") as handle:
        json.dump(repo, handle, ensure_ascii=False, indent=1)
    return len(packages)


def tree_files(path):
    found = {}
    for base, _, files in os.walk(path):
        for name in files:
            full = os.path.join(base, name)
            found[os.path.relpath(full, path)] = open(full, "rb").read()
    return found


def check_matches(output, built):
    if not os.path.isdir(output):
        print(f"{rel(output)}/ is missing; run: python3 scripts/build_source.py")
        return False
    if tree_files(output) == tree_files(built):
        return True
    print(f"{rel(output)}/ is out of date; run: python3 scripts/build_source.py")
    return False


def main():
    parser = argparse.ArgumentParser(description="Build the jinsb source.")
    parser.add_argument("--out", default=os.path.join(ROOT, "docs"), help="output folder (default: docs/)")
    parser.add_argument("--check", action="store_true", help="only verify that the output is up to date")
    args = parser.parse_args()
    output = os.path.abspath(args.out)
    temp = tempfile.mkdtemp(prefix="jinsb-source-")
    built = os.path.join(temp, "out")
    try:
        count = build_into(built)
        if args.check:
            ok = check_matches(output, built)
            if not ok:
                return 1
            print(f"{rel(output)}/: up to date ({count} tweak(s))")
            return 0
        if os.path.isdir(output):
            shutil.rmtree(output)
        shutil.copytree(built, output)
        print(f"{rel(output)}/: {count} tweak(s) built")
        return 0
    except BuildError as error:
        print(f"build_source: {error}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

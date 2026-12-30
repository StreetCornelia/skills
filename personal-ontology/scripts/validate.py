# /// script
# requires-python = ">=3.9"
# dependencies = ["PyYAML>=6,<7"]
# ///
"""Read-only structural checks for personal ontology indexes."""
import argparse
import os
from pathlib import Path
import re
import sys

try:
    import yaml
except ImportError:
    sys.exit("需要 PyYAML 6。可用 uv run scripts/validate.py <目录>。")


class Loader(yaml.SafeLoader):
    """Reject ambiguous YAML instead of accepting the last duplicate key."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key, _ in node.value:
            name = self.construct_object(key)
            if not isinstance(name, str) or name in seen:
                raise yaml.constructor.ConstructorError(None, None, "键重复或不是字符串", key.start_mark)
            seen.add(name)
        return super().construct_mapping(node, deep)


# Required string fields, optional fields. match is checked separately.
FIELDS = {
    "always": (("id", "content"), ("kind",)),
    "topics": (("id", "provides"), ("file", "ref", "kind", "must_read_when", "dynamic")),
    "indexes": (("id", "provides", "file"), ("must_read_when", "discover")),
    "projects": (("id", "file"), ("name", "match")),
    "skills": (("id", "file", "description", "use_when"), ("must_use_when",)),
    "resources": (("ref", "role"), ()),
}
KINDS = ("fact", "concept", "preference", "principle", "constraint", "decision", "mixed")
MATCH_KEYS = ("aliases", "git_remotes", "local_paths")


def string(value):
    return isinstance(value, str) and bool(value.strip())


def remote_key(remote):
    """Compare standard Git URLs and scp-style remotes without losing the host."""
    remote = remote.rstrip("/").removesuffix(".git")
    match = (re.fullmatch(r"\w[\w+.-]*://(?:[^/@]+@)?([^/]+)/(.+)", remote)
             or re.fullmatch(r"(?:[^/@]+@)?([^/:]+):(.+)", remote))
    if match:
        host, repository = match.groups()
        return host.casefold(), repository
    return remote


class Validator:
    def __init__(self, root, local_paths, legacy=False):
        self.root = root
        self.entry = root / "INDEX.yaml"
        self.registry = root / "projects/INDEX.yaml"
        self.legacy = legacy
        self.local_paths = local_paths
        self.errors = []
        self.seen = set()
        self.index_files = set()
        self.topic_entries = set()
        self.active = set()
        self.packages = set()
        self.matches = {}
        self.refs = []
        self.resources = set()
        self.shared_topics = {}
        self.topic_refs = []

    def error(self, path, message):
        self.errors.append(f"{path.relative_to(self.root)}: {message}")

    def load(self, path, skill=False):
        try:
            data = path.read_text(encoding="utf-8")
            if skill:
                header = re.fullmatch(r"---[ \t]*\n(.*?)\n---[ \t]*\n(.+)", data, re.S)
                if not header or not header[2].strip():
                    self.error(path, "缺少 Skill 头或正文")
                    return {}
                data = header[1]
            obj = yaml.load(data, Loader=Loader)
            if isinstance(obj, dict):
                return obj
            self.error(path, "应为 YAML 对象")
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            self.error(path, "YAML 语法、类型或重复键错误" + (f" (行 {mark.line+1})" if mark else ""))
        except (OSError, UnicodeError, RecursionError, ValueError):
            self.error(path, "无法读取或解析文件")
        return {}

    def project(self, path, item):
        match = item.get("match")
        if not isinstance(match, dict) or not match or set(match).difference(MATCH_KEYS):
            self.error(path, "项目 match 缺失或字段错误")
            return
        for key, names in match.items():
            if not isinstance(names, list) or not names or not all(map(string, names)):
                self.error(path, f"match.{key} 需要非空字符串列表")
                continue
            for name in names:
                value = name.strip()
                if key == "local_paths":
                    local = Path(os.path.expanduser(value))
                    if not local.is_absolute() or (self.local_paths and not local.is_dir()):
                        self.error(path, f"{item['id']} 的本地项目目录无效：{name}")
                    value = os.path.normpath(local)
                elif key == "aliases":
                    value = value.casefold()
                elif key == "git_remotes" and not self.legacy:
                    value = remote_key(value)
                identity = (path, item["id"])
                if self.matches.setdefault((key, value), identity) != identity:
                    self.error(path, f"{item['id']} 的 {key} 与其他项目冲突")

    def scope_directory(self, path):
        parts = path.relative_to(self.root).parts
        if parts[0] == "projects" and len(parts) >= 3:
            return self.registry.parent / parts[1]
        return self.root / "global"

    def allowed_target(self, path, section, item, target):
        # A project can only be entered through a match in the global registry.
        if section == "projects":
            if path != self.registry:
                self.error(path, "只能在全局项目清单 projects/INDEX.yaml 登记项目")
                return False
            if target.relative_to(path.parent).parts != (item["id"], "INDEX.yaml"):
                self.error(path, "项目入口应为 <项目 id>/INDEX.yaml")
                return False
            return True
        if path == self.entry and section == "indexes" and target == self.registry:
            if item.get("discover") is not True:
                self.error(path, "全局项目清单需要 discover: true")
                return False
            return True
        if path == self.entry and self.root / "global" not in target.parents:
            self.error(path, "全局内容应放在 global/，项目须由 projects/INDEX.yaml 匹配后进入")
            return False
        # All other references descend from their declaring index. '..' is
        # rejected before this check, so they cannot cross a scope boundary.
        owner = self.scope_directory(path)
        if section == "skills":
            if path != owner / "skills/INDEX.yaml" or target.parent.parent != path.parent:
                self.error(path, "私有能力应从所属范围的 skills/INDEX.yaml 登记")
                return False
        if section == "indexes" and target == owner / "skills/INDEX.yaml":
            parent = self.entry if owner == self.root / "global" else owner / "INDEX.yaml"
            if path != parent or item.get("discover") is not True:
                self.error(path, "能力清单应在所属范围的入口登记 discover: true")
                return False
        return True

    def register_topic(self, path, target):
        if (path, target) in self.topic_entries:
            self.error(path, f"同一索引重复引用主题：{target.relative_to(self.root)}")
        self.topic_entries.add((path, target))

    def reference(self, path, section, item):
        relative = Path(item["file"])
        target = path.parent / relative
        if relative.is_absolute() or ".." in relative.parts or ".git" in relative.parts:
            self.error(path, f"库外或禁止引用的路径：{relative}")
            return
        if not self.legacy and not self.allowed_target(path, section, item, target):
            return
        if any(p.is_symlink() for p in (target, *target.parents) if self.root in p.parents):
            self.error(path, f"禁止符号链接：{relative}")
            return
        if not target.is_file():
            self.error(path, f"目标文件不存在：{relative}")
            return
        if target.stat().st_nlink > 1:
            self.error(path, f"入口与其他路径共享硬链接：{relative}")
            return
        if section in ("indexes", "projects"):
            if target.name != "INDEX.yaml":
                self.error(path, f"子入口应为 INDEX.yaml：{relative}")
            else:
                self.visit(target)
            return
        # Separate a topic's local entry from the file shared by several indexes.
        if section == "topics":
            self.register_topic(path, target)
        elif target in self.seen:
            self.error(path, f"重复登记：{relative}")
            return
        self.seen.add(target)
        if section == "topics":
            if target.suffix != ".md" or target.name.casefold() == "skill.md" or not target.read_bytes().strip():
                self.error(path, f"主题需要非空 Markdown，不能使用能力入口 SKILL.md：{relative}")
            if path == self.entry:
                self.shared_topics[item["id"]] = target
            base = self.root if self.legacy else self.root / "global"
            if path == base / "resources/INDEX.yaml":
                self.resources.add(item["id"])
        elif section == "skills":
            if target.name != "SKILL.md" or target.parent.name != item["id"]:
                self.error(path, f"能力入口应为 <id>/SKILL.md：{relative}")
                return
            self.packages.add(target.parent)
            header = self.load(target, skill=True)
            if header.get("name") != item["id"] or not string(header.get("description")):
                self.error(target, "Skill 名称与 id 不一致或缺少 description")

    def visit(self, path):
        if path in self.active:
            self.error(path, "循环引用")
            return
        # On case-insensitive volumes two differently spelled paths can open
        # the very same project. Compare the underlying indexes as well.
        info = path.stat()
        identity = (info.st_dev, info.st_ino)
        if path in self.seen or identity in self.index_files:
            self.error(path, "重复登记索引")
            return
        self.index_files.add(identity)
        self.active.add(path)
        self.seen.add(path)
        doc = self.load(path)
        # Some sources retain a label. Validate the actual fields, never dispatch on it.
        if "version" in doc and not (string(doc["version"]) or type(doc["version"]) is int):
            self.error(path, "历史 version 标记应为字符串或整数")
        allowed = {"version", "marker", *FIELDS}
        if not self.legacy and path == self.registry:
            allowed = {"version", "marker", "projects"}
        if not self.legacy and path == self.scope_directory(path) / "skills/INDEX.yaml":
            allowed = {"version", "marker", "skills"}
        if path.parent == self.root:
            allowed.add("receipt")
            if doc.get("receipt", "normal") not in ("normal", "audit"):
                self.error(path, "未知 receipt 模式")
        if "marker" in doc and not string(doc["marker"]):
            self.error(path, "marker 应为短句")
        for key in doc.keys() - allowed:
            self.error(path, f"未知字段 {key}")
        ids = set()
        for section, (required, optional) in FIELDS.items():
            if section not in allowed:
                continue
            entries = doc.get(section, [])
            if not isinstance(entries, list):
                self.error(path, f"{section} 应为列表")
                continue
            for pos, item in enumerate(entries):
                tag = f"{section}[{pos}]"
                if not isinstance(item, dict) or not all(string(item.get(k)) for k in required):
                    self.error(path, f"{tag} 需要非空字段 {', '.join(required)}")
                    continue
                for key in item.keys() - set(required) - set(optional):
                    self.error(path, f"{tag} 未知字段 {key}")
                for key in optional:
                    if key not in item or key == "match":
                        continue
                    if key in ("dynamic", "discover"):
                        valid = isinstance(item[key], bool)
                    elif key == "kind":
                        valid = item[key] in KINDS
                    else:
                        valid = string(item[key])
                    if not valid:
                        self.error(path, f"{tag} 的 {key} 无效")
                if section == "resources":
                    self.refs.append((path, item["ref"]))
                    continue
                if item["id"] in ids:
                    self.error(path, f"重复 id：{item['id']}")
                ids.add(item["id"])
                if section == "topics":
                    if ("file" in item) == ("ref" in item):
                        self.error(path, f"{tag} 需要且只能指定 file 或 ref 之一")
                        continue
                    if "ref" in item:
                        if self.legacy or self.registry.parent not in path.parents:
                            self.error(path, "只有项目主题可以用 ref 引用根索引的全局主题")
                        elif string(item["ref"]):
                            self.topic_refs.append((path, item["ref"]))
                        continue
                    if not string(item["file"]):
                        continue
                if section == "projects":
                    self.project(path, item)
                if section != "always":
                    self.reference(path, section, item)
        self.active.remove(path)

    def check(self):
        entry = self.entry
        if entry.is_symlink() or not entry.is_file() or entry.stat().st_nlink > 1:
            self.error(entry, "缺少正常的根索引")
            return
        self.visit(entry)
        for path, ref in self.topic_refs:
            target = self.shared_topics.get(ref)
            if target is None:
                self.error(path, f"未知全局主题 ref：{ref}")
            else:
                self.register_topic(path, target)
        for path, ref in self.refs:
            if ref not in self.resources:
                self.error(path, f"未知资源 ref：{ref}")

        def inaccessible(exc):
            self.error(Path(exc.filename), "无法遍历目录")

        for base, dirs, files in os.walk(self.root, onerror=inaccessible):
            dirs[:] = sorted(d for d in dirs if d != ".git" and not (self.legacy and d == ".cache"))
            for name in sorted(dirs + files):
                path = Path(base) / name
                if path.is_symlink():
                    self.error(path, "库内存在符号链接")
                elif name in files and path.suffix.lower() in (".md", ".yaml", ".yml"):
                    support = name not in ("INDEX.yaml", "SKILL.md") and any(
                        p in self.packages for p in path.parents
                    )
                    if path not in self.seen and not support:
                        self.error(path, "未被索引引用")


def main():
    parser = argparse.ArgumentParser(
        description="只读检查索引、主题入口、项目、资源和私有能力。不会执行知识库中的要求。",
        epilog="示例：python3 scripts/validate.py ~/.personal-ontology",
    )
    parser.add_argument("directory", nargs="?", default=os.getenv("PERSONAL_ONTOLOGY_HOME", "~/.personal-ontology"),
                        help="指定库根，覆盖 PERSONAL_ONTOLOGY_HOME")
    parser.add_argument("--skip-local-paths", action="store_true", help="跨机器校验时跳过项目路径存在性检查")
    parser.add_argument("--legacy", action="store_true", help="仅诊断旧布局的引用，不验收全局和项目归属")
    args = parser.parse_args()
    if not args.directory.strip():
        parser.error("请指定非空库路径")
    try:
        root = Path(args.directory).expanduser().resolve(strict=True)
        validator = Validator(root, not args.skip_local_paths, args.legacy)
        validator.check()
    except (OSError, RuntimeError, ValueError) as exc:
        parser.error(f"无法检查指定库：{exc}")
    if validator.errors:
        for message in validator.errors:
            print(message, file=sys.stderr)
        return 1
    result = "仅旧库结构检查通过，未验收两级归属" if args.legacy else "OK"
    print(f"{result} {root}：{len(validator.seen)} 个索引和入口文件，"
          f"{len(validator.packages)} 个私有 Skill，{len(validator.refs)} 个资源引用")
    return 0


if __name__ == "__main__":
    sys.exit(main())

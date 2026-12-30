"""Print a read-only content fingerprint of a local ontology (Python 3.9+)."""
import argparse
import hashlib
import os
from pathlib import Path
import stat


def files(directory):
    # Path.iterdir propagates traversal failures. Never trust a partial scan.
    for path in sorted(directory.iterdir(), key=lambda p: p.name):
        if path.name == ".git":
            continue
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            yield from files(path)
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            if path.name != ".DS_Store":
                yield path
        else:
            raise ValueError(f"请检查符号链接、共享硬链接或特殊文件：{path}")


def fingerprint(root):
    if not stat.S_ISREG((root / "INDEX.yaml").lstat().st_mode):
        raise ValueError("根 INDEX.yaml 应为普通文件")
    result = hashlib.sha256()
    for path in files(root):
        content = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(65536), b""):
                content.update(block)
        # A path cannot contain NUL. Each following digest has a fixed width.
        result.update(os.fsencode(path.relative_to(root).as_posix()))
        result.update(b"\0")
        result.update(content.digest())
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(
        description="只读计算本地知识库的内容指纹。成功输出一行 SHA-256，失败时不输出指纹。",
        epilog="示例：python3 scripts/fingerprint.py ~/.personal-ontology",
    )
    parser.add_argument("directory", nargs="?",
                        default=os.getenv("PERSONAL_ONTOLOGY_HOME", "~/.personal-ontology"),
                        help="库根目录，优先于 PERSONAL_ONTOLOGY_HOME，默认 ~/.personal-ontology")
    args = parser.parse_args()
    if not args.directory.strip():
        parser.error("请指定非空库路径")
    try:
        root = Path(args.directory).expanduser().resolve(strict=True)
        print(fingerprint(root))
    except (OSError, RuntimeError, ValueError) as exc:
        parser.error(f"无法确认知识库内容，请核对路径和读取权限：{exc}")


if __name__ == "__main__":
    main()

"""Create one new ontology. Never adopt or commit an existing directory."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description="从空白模板创建新个人库，不覆盖已有路径。")
    parser.add_argument("directory", type=Path, help="新的库目录")
    parser.add_argument("--git", action="store_true", help="同时初始化 Git，不创建提交")
    args = parser.parse_args()
    target = args.directory.expanduser().absolute()
    template = Path(__file__).resolve().parents[1] / "assets" / "skeleton"
    if target.resolve() != target or template in target.parents:
        parser.error("请指定不经过符号链接、不含 .. 且在模板外的新路径")
    if args.git and not shutil.which("git"):
        parser.error("找不到 git")
    os.umask(0o077)
    try:
        target.mkdir(mode=0o700, parents=True, exist_ok=False)
        for name in (".gitignore", "INDEX.yaml"):
            shutil.copyfile(template / name, target / name)
        if args.git:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            subprocess.run(["git", "init", "--quiet", str(target)], env=env, check=True)
    except FileExistsError:
        parser.error("路径已存在，未覆盖")
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.error(f"初始化未完成，请检查目标目录：{exc}")
    print(target)


if __name__ == "__main__":
    main()

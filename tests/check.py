"""Build a separate Gritpack client against this checkout in a temporary workspace."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler")
    args = parser.parse_args()
    tools = Path(__file__).resolve().parents[2] / "oberon-ecosystem/toolchain"
    if not args.compiler:
        args.compiler = Path(subprocess.check_output([tools, "compiler"], text=True).strip())
    compiler = shutil.which(str(args.compiler))
    if not compiler:
        parser.error("set --compiler to the oberon executable")
    tests = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        binary = ws / "oberon"
        shutil.copy2(compiler, binary)
        print("Compiler SHA-256", hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)
        for root, name in ((tests.parent, "reactor"), (tests, "client")):
            target = ws / name
            shutil.copytree(root / "src", target / "src")
            shutil.copy2(root / "gritpack.toml", target)
        shutil.copy2(tests.parent / "README.md", ws / "reactor")
        subprocess.run(["gritpack", "workspace", "init"], cwd=ws, check=True)
        for flags in ([], ["-O"]):
            out = ws / "check"
            subprocess.run([binary, "build", ".", "--heap", "none", *flags, "-o", out],
                           cwd=ws, check=True, timeout=60)
            subprocess.run([out], cwd=ws, check=True, timeout=60)
            print("Native reactor client passed", flags or ["debug"])


if __name__ == "__main__":
    main()

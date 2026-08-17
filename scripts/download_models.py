"""Download and verify the pretrained PPE weights."""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
from pathlib import Path


URL = "https://raw.githubusercontent.com/C-Nekopedia/SiteGuard/main/data/models/yolo26n_ppe.pt"
SHA256 = "b2e1cca6615d9826b061223ca646b3791efeb2cdca2917222d4899b705ccc0a3"
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "models" / "yolo26n_ppe.pt"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if TARGET.exists() and sha256(TARGET) == SHA256:
        print(f"Modelo verificado: {TARGET}")
        return
    temporary = TARGET.with_suffix(".download")
    print(f"Descargando {URL}")
    with urllib.request.urlopen(URL) as response, temporary.open("wb") as output:
        shutil.copyfileobj(response, output)
    actual = sha256(temporary)
    if actual != SHA256:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 inválido: {actual}")
    temporary.replace(TARGET)
    print(f"Modelo instalado y verificado: {TARGET}")


if __name__ == "__main__":
    main()

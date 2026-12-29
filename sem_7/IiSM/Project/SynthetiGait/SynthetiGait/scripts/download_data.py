"""
Скачивает MotionSense (только DeviceMotion-часть) в
data/raw/MotionSense/A_DeviceMotion_data/.

Скрипт идемпотентен: если данные уже на месте, повторно ничего не качает.
"""
import urllib.request
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

MS_URL = "https://raw.githubusercontent.com/mmalekzadeh/motion-sense/master/data/A_DeviceMotion_data.zip"
MS_DIR = RAW_DIR / "MotionSense"
MS_ZIP = MS_DIR / "A_DeviceMotion_data.zip"
MS_TARGET = MS_DIR / "A_DeviceMotion_data"

def download(url: str, dest: Path) -> None:
    if dest.exists():
        print(f"[skip] {dest.name} уже скачан")
        return
    print(f"[download] {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, dest)

def unzip_if_needed(zip_path: Path, out_dir: Path, marker: Path) -> None:
    if marker.exists():
        print(f"[skip] {marker.name} уже распакован")
        return
    print(f"[unzip] {zip_path.name} -> {out_dir}")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(out_dir)

if __name__ == "__main__":
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    download(MS_URL, MS_ZIP)
    unzip_if_needed(MS_ZIP, MS_DIR, MS_TARGET)
    n_files = len(list(MS_TARGET.rglob("sub_*.csv")))
    print(f"[check] MotionSense: {n_files} файлов sub_*.csv")
    print(f"Готово. Данные в: {MS_DIR}")
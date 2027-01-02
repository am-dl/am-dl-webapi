from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / 'devices'


def read_device(suffix, folder=FOLDER):
    found = [path for path in folder.glob('*') if path.suffix.lower() == suffix]
    if not found:
        return None
    if len(found) > 1:
        raise ValueError(f'Keep only one {suffix} file in {folder} (found {len(found)})')
    return found[0].read_bytes()

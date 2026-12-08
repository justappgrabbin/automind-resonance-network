from pathlib import Path
import hashlib
root = Path(__file__).resolve().parent
parts = [root / f"{i:03d}.bin" for i in range(9)]
data = b"".join(p.read_bytes() for p in parts)
assert len(data) == 4501470
assert hashlib.sha256(data).hexdigest() == "24b5761827dd690423e6b8311919ccd128f2a7075dde1c65bb14b17df38ec777"
out = root.parent / "Create a Resonance Network—a social system built to connect people through designed resonance(20260818-191113).pdf"
if out.exists() and out.read_bytes() != data:
    raise FileExistsError(out)
out.write_bytes(data)
print(out)

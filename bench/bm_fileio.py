"""File I/O benchmark.

Stress-tests CPython's filesystem layer: sequential write/read,
many small files, os-level fd ops, and tempfile usage.
"""
import os
import tempfile

_CHUNK = b"X" * 4096
_CHUNK_COUNT = 2560  # ~10MB


def benchmark():
    """Benchmark: run heavy file I/O operations."""

    with tempfile.TemporaryDirectory() as tmpdir:

        # --- Sequential write + read (10MB) ---
        fpath = os.path.join(tmpdir, "big.bin")
        with open(fpath, "wb") as f:
            for _ in range(_CHUNK_COUNT):
                f.write(_CHUNK)
        with open(fpath, "rb") as f:
            while f.read(65536):
                pass

        # --- Many small files: create + write + read + delete ---
        for i in range(5000):
            spath = os.path.join(tmpdir, f"small_{i}.txt")
            with open(spath, "w") as f:
                f.write(f"data-{i:06d}\n" * 5)
            with open(spath, "r") as f:
                _ = f.read()
            os.remove(spath)

        # --- os.write / os.read direct fd ops ---
        dfd = os.open(os.path.join(tmpdir, "direct.bin"),
                       os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o644)
        data = b"0" * 65536
        for _ in range(50):
            os.write(dfd, data)
        os.close(dfd)

        dfd = os.open(os.path.join(tmpdir, "direct.bin"), os.O_RDONLY)
        while os.read(dfd, 65536):
            pass
        os.close(dfd)

        # --- Seek + tell on a file ---
        with open(os.path.join(tmpdir, "seek_test.bin"), "wb+") as f:
            f.write(b"A" * 100000)
            f.seek(0)
            _ = f.read(500)
            f.seek(50000)
            _ = f.read(500)
            f.seek(-1000, os.SEEK_END)
            _ = f.read(500)

        # --- f.truncate ---
        tpath = os.path.join(tmpdir, "trunc.bin")
        with open(tpath, "wb") as f:
            f.write(b"B" * 200000)
        with open(tpath, "r+b") as f:
            f.truncate(50000)
            f.seek(0)
            _ = f.read()

    return 0


if __name__ == "__main__":
    benchmark()

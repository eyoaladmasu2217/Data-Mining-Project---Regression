"""Execute each notebook in a separate kernel, in order, from the project root."""
import os
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
import tempfile

if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MPLBACKEND="module://matplotlib_inline.backend_inline")
    for path in sorted(Path(".").glob("0[1-4]_*.ipynb")):
        if sys.argv[1:] and path.name[:2] not in sys.argv[1:]:
            continue
        print(path, flush=True)
        book = nbformat.read(path, 4)
        with tempfile.TemporaryDirectory() as tmp:
            os.environ.update(JUPYTER_RUNTIME_DIR=tmp, JUPYTER_PLATFORM_DIRS="1",
                              IPYTHONDIR=tmp, JUPYTER_CONFIG_DIR=tmp)
            client = NotebookClient(book, kernel_name="python3", timeout=360, startup_timeout=45)
            client.km = client.create_kernel_manager()
            client.km.kernel_spec.argv[0] = sys.executable
            client.execute()
        nbformat.write(book, path)

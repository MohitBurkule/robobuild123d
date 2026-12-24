"""Worker processes that do not outlive the process that started them."""
import os
import threading
import time

POLL_S = 2.0


def _watch(parent):
    while os.getppid() == parent:
        time.sleep(POLL_S)
    os._exit(1)


def end_with(parent):
    """Pool initializer: ends this worker once `parent` is gone. A killed or timed out verify otherwise leaves its
    workers behind, each with the memory of a whole robot."""
    threading.Thread(target=_watch, args=(parent,), daemon=True).start()


def pool(n, **kw):
    """A spawn pool (not fork: the parent holds OCP / BLAS threads) whose workers end with this process."""
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor

    return ProcessPoolExecutor(n, mp_context=mp.get_context("spawn"), initializer=end_with, initargs=(os.getpid(),), **kw)

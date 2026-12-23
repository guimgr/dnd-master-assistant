"""Divide as páginas de um livro entre processos."""

import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path


def map_pages[Part](work: Callable[..., Part], path: Path, total: int, *args) -> list[Part]:
    """Chama `work(path, páginas, *args)` em cada processo. Espera todos e repassa os erros.

    `work` não pode ficar em um `__main__`: os processos novos não carregam o de um pacote e não
    achariam a função. O Windows só tem esse modo, e ele vale em todos os sistemas para que um
    erro assim apareça em qualquer um.
    """
    # O Windows aceita no máximo 61 processos.
    workers = min(max(1, (os.cpu_count() or 2) - 1), 16)
    numbers = [range(start, total + 1, workers) for start in range(1, workers + 1)]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        return list(pool.map(work, [path] * workers, numbers, *([arg] * workers for arg in args)))

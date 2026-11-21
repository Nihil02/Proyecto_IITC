from multiprocessing import Process
from pathlib import Path
import time
import argparse

from Buffers.disk import Disk
from Consumer.consumer import process_consumer
from Producer.producer import process_producer

PARENT_DIR = Path(__file__).resolve().parent


def run_disk():
    """Ejecuta los procesos con un buffer en disco."""

    start_time = time.time()
    disk_buffer = None

    try:
        disk_buffer = Disk(PARENT_DIR / "shared_memory_disk")
        p_prod = Process(target=process_producer, args=(disk_buffer,))
        p_cons = Process(target=process_consumer, args=(disk_buffer,))

        p_prod.start()
        p_cons.start()

        p_prod.join()
        p_cons.join()
    finally:
        if disk_buffer is not None:
            disk_buffer.cleanup()
        print()

    elapsed = time.time() - start_time
    print(
        f"[Main] Procesos con buffer en disco finalizados en {elapsed:.4f} s (transferencias: {disk_buffer.transfer_time.value:.4f} s, descartados: {disk_buffer.dropped.value}).\n"
    )
    return elapsed


def run_ram():
    """Ejecuta los procesos con un buffer en RAM."""

    start_time = time.time()

    elapsed = time.time() - start_time
    print(
        f"[Main] Procesos con buffer en RAM finalizados en {elapsed:.4f} s (transferencias: {0:.4f} s)"
    )
    return elapsed


if __name__ == "__main__":
    modos = {"disco": run_disk, "ram": run_ram}

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-m",
        "--modo",
        choices=modos,
        required=True,
        help="Selecciona el modo de operación del buffer",
    )
    parser.add_argument(
        "-r",
        "--rep",
        type=int,
        default=1,
        required=False,
        help="Cantidad de repeticiones de la ejecución",
    )

    args = parser.parse_args()

    for _ in range(args.rep):
        modos[args.modo]()

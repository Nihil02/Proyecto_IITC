from multiprocessing import Process
from pathlib import Path
import time
import argparse

from Buffers.disk import Disk
from Buffers.ram import Ram
from Consumer.consumer import process_consumer
from Producer.producer import process_producer

PARENT_DIR = Path(__file__).resolve().parent


def run_disk():
    """Ejecuta los procesos con un buffer en disco."""

    start_time = time.perf_counter()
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

    elapsed = time.perf_counter() - start_time
    transfer_time = disk_buffer.transfer_time.value
    dropped_total = disk_buffer.dropped.value

    print(
        f"[Main] Procesos con buffer en disco finalizados en {elapsed:.4f} s (transferencias: {transfer_time:.4f} s, descartados: {dropped_total}).\n"
    )
    return elapsed


def run_ram():
    """Ejecuta los procesos con un buffer en RAM."""

    start_time = time.perf_counter()
    ram_buffer = None

    try:
        ram_buffer = Ram()
        p_prod = Process(target=process_producer, args=(ram_buffer,))
        p_cons = Process(target=process_consumer, args=(ram_buffer,))

        p_prod.start()
        p_cons.start()

        p_prod.join()
        p_cons.join()
    finally:
        if ram_buffer is not None:
            ram_buffer.cleanup()
        print()

    elapsed = time.perf_counter() - start_time
    transfer_time = ram_buffer.transfer_time.value
    dropped_total = ram_buffer.dropped.value

    print(
        f"[Main] Procesos con buffer en RAM finalizados en {elapsed:.4f} s (transferencias: {transfer_time:.4f} s, descartados: {dropped_total}).\n"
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

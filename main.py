from multiprocessing import Process
from pathlib import Path
import time
import argparse
import statistics
import csv

from Buffers.disk import Disk
from Buffers.ram import Ram
from Consumer.consumer import process_consumer
from Producer.producer import process_producer

PARENT_DIR = Path(__file__).resolve().parent


def run_disk(capacity):
    """Ejecuta los procesos con un buffer en disco."""

    start_time = time.perf_counter()
    disk_buffer = None

    try:
        disk_buffer = Disk(capacity=capacity, folder=PARENT_DIR / "shared_memory_disk")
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
    return elapsed, transfer_time, dropped_total


def run_ram(capacity):
    """Ejecuta los procesos con un buffer en RAM."""

    start_time = time.perf_counter()
    ram_buffer = None

    try:
        ram_buffer = Ram(capacity=capacity)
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
    return elapsed, transfer_time, dropped_total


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
    parser.add_argument(
        "-c",
        "--cap",
        type=int,
        default=8,
        required=False,
        help="Capacidad máxima del buffer",
    )

    args = parser.parse_args()

    elapsed, transfer_time, dropped_total = zip(
        *(modos[args.modo](args.cap) for _ in range(args.rep))
    )

    print()
    print(f"[Main] Resultados finales para {args.rep} repeticiones")
    print(f"Tiempo transcurrido total (en segundos):")
    print(
        f"Promedio: {statistics.mean(elapsed):.4f}, Mediana: {statistics.median(elapsed):.4f}, D.E.: {statistics.stdev(elapsed):.4f}"
    )
    print(f"Tiempo transcurrido de transferencias (en segundos):")
    print(
        f"Promedio: {statistics.mean(transfer_time):.4f}, Mediana: {statistics.median(transfer_time):.4f}, D.E.: {statistics.stdev(transfer_time):.4f}"
    )
    print(f"Elementos descartados (overflow):")
    print(
        f"Promedio: {statistics.mean(dropped_total):.2f}, Mediana: {statistics.median(dropped_total):.2f}, D.E.: {statistics.stdev(dropped_total):.1f}"
    )

    csv_path = PARENT_DIR / "metrics.csv"
    file_exists = csv_path.exists()

    header = [
        "modo",
        "capacidad",
        "repeticiones",
        "elapsed_promedio",
        "elapsed_mediana",
        "elapsed_desviacion",
        "transfer_time_promedio",
        "transfer_time_mediana",
        "transfer_time_desviacion",
        "dropped_promedio",
        "dropped_mediana",
        "dropped_desviacion",
    ]
    row = [
        args.modo,
        args.cap,
        args.rep,
        f"{statistics.mean(elapsed):.4f}",
        f"{statistics.median(elapsed):.4f}",
        f"{statistics.stdev(elapsed):.4f}",
        f"{statistics.mean(transfer_time):.4f}",
        f"{statistics.median(transfer_time):.4f}",
        f"{statistics.stdev(transfer_time):.4f}",
        f"{statistics.mean(dropped_total):.4f}",
        f"{statistics.median(dropped_total):.4f}",
        f"{statistics.stdev(dropped_total):.4f}",
    ]

    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(header)
        writer.writerow(row)

    print(f"[Main] Resultados guardados en {csv_path}")

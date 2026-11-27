from functools import partial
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


def run(capacity, buffer_factory, label):
    """Ejecuta los procesos con el buffer indicado."""

    start_time = time.perf_counter()
    buffer = None

    try:
        buffer = buffer_factory(capacity=capacity)
        p_prod = Process(target=process_producer, args=(buffer,))
        p_cons = Process(target=process_consumer, args=(buffer,))

        p_prod.start()
        p_cons.start()

        p_prod.join()
        p_cons.join()
    finally:
        if buffer is not None:
            buffer.cleanup()
        print()

    elapsed = time.perf_counter() - start_time
    transfer_time = buffer.transfer_time.value
    dropped_total = buffer.dropped.value

    print(
        f"[Main] Procesos con buffer en {label} finalizados en {elapsed:.4f} s (transferencias: {transfer_time:.4f} s, descartados: {dropped_total}).\n"
    )
    return elapsed, transfer_time, dropped_total


if __name__ == "__main__":
    modos = {
        "disco": partial(
            run,
            buffer_factory=partial(Disk, folder=PARENT_DIR / "shared_memory_disk"),
            label="disco",
        ),
        "ram": partial(run, buffer_factory=Ram, label="RAM"),
    }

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

    elapsed_mean = statistics.mean(elapsed)
    elapsed_median = statistics.median(elapsed)
    elapsed_sd = 0

    transfer_mean = statistics.mean(transfer_time)
    transfer_median = statistics.median(transfer_time)
    transfer_sd = 0

    dropped_mean = statistics.mean(dropped_total)
    dropped_median = statistics.median(dropped_total)
    dropped_sd = 0

    if args.rep > 1:
        elapsed_sd = statistics.stdev(elapsed)
        transfer_sd = statistics.stdev(transfer_time)
        dropped_sd = statistics.stdev(dropped_total)

    print()
    print(f"[Main] Resultados finales para {args.rep} repeticiones")
    print(f"Tiempo transcurrido total (en segundos):")
    print(
        f"Promedio: {elapsed_mean:.4f}, Mediana: {elapsed_median:.4f}, D.E.: {elapsed_sd:.4f}"
    )
    print(f"Tiempo transcurrido de transferencias (en segundos):")
    print(
        f"Promedio: {transfer_mean:.4f}, Mediana: {transfer_median:.4f}, D.E.: {transfer_sd:.4f}"
    )
    print(f"Elementos descartados (overflow):")
    print(
        f"Promedio: {dropped_mean:.2f}, Mediana: {dropped_median:.2f}, D.E.: {dropped_sd:.2f}"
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
        f"{elapsed_mean:.4f}",
        f"{elapsed_median:.4f}",
        f"{elapsed_sd:.4f}",
        f"{transfer_mean:.4f}",
        f"{transfer_median:.4f}",
        f"{transfer_sd:.4f}",
        f"{dropped_mean:.4f}",
        f"{dropped_median:.4f}",
        f"{dropped_sd:.4f}",
    ]

    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(header)
        writer.writerow(row)

    print(f"[Main] Resultados guardados en {csv_path}")

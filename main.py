from multiprocessing import Process
import time
import argparse

from Consumer.consumer import process_consumer
from Producer.producer import process_producer

def run_disk():
    """Ejecuta los procesos con un buffer en disco."""

    start_time = time.time()

    try:
        p_prod = Process(target=process_producer)
        p_cons = Process(target=process_consumer)

        p_prod.start()
        p_cons.start()

        p_prod.join()
        p_cons.join()
    finally:
        print()

    elapsed = time.time() - start_time
    print(f"Procesos con buffer en disco finalizados en {elapsed:.4f} s.")
    return elapsed

def run_ram():
    """Ejecuta los procesos con un buffer en RAM."""

    start_time = time.time()

    elapsed = time.time() - start_time
    print(f"Procesos con buffer en RAM por memoria compartida finalizados en {elapsed:.4f} s.")
    return elapsed

if __name__ == "__main__":
    modos = {"disco": run_disk, "ram": run_ram}

    parser = argparse.ArgumentParser()
    parser.add_argument("-m", "--modo", choices=modos, required=True, help="Selecciona el modo de operación del buffer")
    
    args = parser.parse_args()

    modos[args.modo]()

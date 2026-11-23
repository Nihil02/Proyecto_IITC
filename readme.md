# Producto IITC

Sistema concurrente con arquitectura productor-consumidor en Python para la detección, segmentación y rectificación por homografía de placas vehiculares usando un modelo **YOLO11-seg** (`yolo11n-seg`) entrenado sobre el dataset **UC3M-LP**. El proyecto compara el rendimiento de la comunicación entre procesos empleando dos implementaciones de buffer: almacenamiento en **disco** (`os.fsync` + `mmap`) y memoria compartida en **RAM** (`SharedMemory`).

Durante la ejecución, el proceso **productor** realiza la inferencia sobre las imágenes de validación en `Modelo/UC3M-LP/images/val/` y encola las máscaras detectadas en el buffer, mientras el proceso **consumidor** extrae las esquinas de cada placa, aplica rectificación perspectiva a `288×96` px y guarda los recortes resultantes en `Output/`. Al finalizar, se reportan métricas de tiempo total, tiempo de transferencia y elementos descartados por *overflow* en consola y en `metrics.csv`.

> **Nota sobre archivos externos:** Debido a su tamaño, el dataset (`Modelo/UC3M-LP/`) y los pesos entrenados del modelo (`Modelo/weights/best.pt`) no se incluyen en el repositorio y se comparten aparte.

## Instalación de dependencias

1. **Requisitos previos:** Python 3.13 y GPU NVIDIA con soporte CUDA 12.6 si se instalan exactamente las ruedas especificadas en `requirements.txt` (`torch==2.14.1+cu126` y `torchvision==0.29.1+cu126`).

2. **Crear y activar un entorno virtual (recomendado):**
   ```bash
   python -m venv .venv
   ```
   - En Windows (PowerShell):
     ```powershell
     .venv\Scripts\Activate.ps1
     ```
   - En Linux / macOS:
     ```bash
     source .venv/bin/activate
     ```

3. **Instalar paquetes de Python:**
   ```bash
   pip install --extra-index-url https://download.pytorch.org/whl/cu126 -r requirements.txt
   ```
   *(Si no cuenta con GPU NVIDIA/CUDA 12.6, instale primero la versión de `torch` y `torchvision` compatible con su hardware o CPU y luego el resto de las dependencias de `requirements.txt`.)*

4. **Preparar los archivos compartidos aparte por enlace:**
   - **Dataset (`UC3M-LP`):** Descargue el dataset desde el enlace compartido por separado y descomprímalo dentro de `Modelo/UC3M-LP/`, de modo que conserve la siguiente estructura:
     ```text
     Modelo/
     └── UC3M-LP/
         ├── UC3M-LP-lp.yaml
         ├── images/
         │   ├── train/
         │   └── val/
         └── labels/
             ├── train/
             └── val/
     ```
     Este directorio es requerido tanto para entrenar el modelo como para la ejecución principal (el productor lee las imágenes de `Modelo/UC3M-LP/images/val/`).
   - **Pesos preentrenados (`Modelo/weights/best.pt`):** Descargue el archivo `best.pt` desde el enlace compartido por separado y colóquelo en `Modelo/weights/best.pt` (cree la carpeta `Modelo/weights/` si no existe). Con este archivo puede pasar directamente a la sección de ejecución sin volver a entrenar el modelo.

## Instrucciones de entrenamiento del modelo

> **Paso opcional:** Si ya descargó y colocó el archivo `Modelo/weights/best.pt` compartido por enlace, no es necesario ejecutar el entrenamiento.

1. Asegúrese de haber descargado y colocado el dataset en `Modelo/UC3M-LP/` (con su archivo de configuración `Modelo/UC3M-LP/UC3M-LP-lp.yaml`).
2. Desde la raíz del proyecto, ejecute el script de entrenamiento:
   ```bash
   python Modelo/train.py
   ```

**Detalles del entrenamiento (`Modelo/train.py`):**
- Utiliza como pesos base `Modelo/yolo11n-seg.pt` (si el archivo no existe localmente, Ultralytics lo descarga automáticamente).
- Entrena durante `100` épocas con resolución `imgsz=640`, tamaño de lote `batch=8` y `device=0` (GPU CUDA). Si desea entrenar en CPU, cambie `device=0` por `device="cpu"` en `Modelo/train.py`.
- Guarda los artefactos y métricas de entrenamiento en `Modelo/runs/uc3m_seg/`, y los mejores pesos en `Modelo/runs/uc3m_seg/weights/best.pt`.
- Para utilizar los pesos recién entrenados durante la ejecución principal, copie `Modelo/runs/uc3m_seg/weights/best.pt` a `Modelo/weights/best.pt`.

## Instrucciones de ejecución

Antes de ejecutar, verifique que existan:
- Las imágenes de validación del dataset compartido por enlace en `Modelo/UC3M-LP/images/val/`.
- Los pesos del modelo en `Modelo/weights/best.pt` (obtenidos del enlace compartido aparte o copiados tras el entrenamiento).

El programa principal se ejecuta desde la raíz del proyecto con el siguiente comando:

```bash
python main.py -m [disco|ram] -r [repeticiones] -c [capacidad]
```

**Ejemplos de uso:**
```bash
# Buffer en RAM con 10 repeticiones y capacidad de 8 slots
python main.py -m ram -r 10 -c 8

# Buffer en disco con 25 repeticiones y capacidad de 2 slots
python main.py -m disco -r 25 -c 2
```

**Salidas generadas:**
- **Placas rectificadas:** Imágenes PNG de `288×96` px guardadas en `Output/` con el formato `<nombre_imagen>_placa_<índice>.png`.
- **Métricas de rendimiento:** Se imprimen en consola y se agregan como fila nueva en `metrics.csv` (promedio, mediana y desviación estándar del tiempo total, tiempo de transferencia y elementos descartados por *overflow*).

### Opciones

- `-m [disco|ram]`, `--modo [disco|ram]` *(obligatorio)*: Selecciona la implementación del buffer circular entre productor y consumidor.
  - `disco`: Realiza las transferencias del buffer mediante archivos temporales en `shared_memory_disk/` con sincronización a disco (`os.fsync`) y lectura mapeada en memoria (`mmap`). Los archivos temporales se eliminan automáticamente al finalizar.
  - `ram`: Realiza las transferencias del buffer mediante memoria compartida en RAM (`multiprocessing.shared_memory.SharedMemory`, 8 MiB por *slot*). Los segmentos se liberan automáticamente al finalizar.
- `-r [repeticiones]`, `--rep [repeticiones]` *(opcional, por defecto: `1`)*: Cantidad de repeticiones de la ejecución para calcular estadísticas. **Nota:** se requiere un valor `>= 2` para que el cálculo de la desviación estándar (`statistics.stdev`) finalice sin error.
- `-c [capacidad]`, `--cap [capacidad]` *(opcional, por defecto: `8`)*: Capacidad máxima del buffer circular (número de *slots*). Cuando el buffer está lleno, los nuevos elementos enviados por el productor se descartan y se contabilizan como *overflow*.

# Registro de Prompts

En cumplimiento con las especificaciones de entrega del Producto 1, este documento registra los prompts utilizados con herramientas de Inteligencia Artificial durante el desarrollo del repositorio. Todos los cambios y resultados generados fueron revisados y validados antes de integrarse al proyecto.

## Tabla resumen

| Fecha | Propósito | Archivos relacionados |
| --- | --- | --- |
| 2026-11-21 | Crear la interfaz abstracta `Buffer` y hacer que `Disk` y `RamBuffer` la hereden sin alterar el comportamiento actual. | `Buffers/buffer.py`, `Buffers/disk.py`, `Buffers/ram_kax.py` (reemplazado después por `Buffers/ram.py`), `Producer/producer.py`, `Consumer/consumer.py`, `main.py` |
| 2026-11-22 | Ejecutar la aplicación con todas las combinaciones de modo (`disco`, `ram`) y capacidad (`1, 2, 4, 8, 16, 32`) a 25 repeticiones para recopilar métricas de rendimiento. | `main.py`, `metrics.csv`, `Output/` |
| 2026-11-23 | Redactar el archivo `readme.md` con la estructura del proyecto y las instrucciones de instalación, entrenamiento y ejecución. | `readme.md`, `main.py`, `requirements.txt`, `Modelo/train.py`, `Producer/producer.py`, `Consumer/consumer.py`, `Buffers/buffer.py`, `Buffers/disk.py`, `Buffers/ram.py`, `metrics.csv`, `.gitignore` |
| 2026-11-23 | Crear el archivo `prompts.md` recopilando los prompts utilizados en las sesiones de desarrollo indicadas y en la sesión actual. | `prompts.md`, `readme.md`, `metrics.csv`, `.gitignore` |

## Refactorización de la interfaz abstracta Buffer

### Prompt usado

```text
Actualmente hay dos implementaciones de buffer en el proyecto
Buffers\disk.py con la clase "Disk"
Buffers\ram_kax.py con la clase "RamBuffer" (por ahora es una copia de "Disk", esto es solo un placeholder hasta implementar la versión en RAM)

Crea una clase abstracta "Buffer" en Buffers/buffer.py que defina el contrato común, y haz que tanto "Disk" como "RamBuffer" la hereden.  Para ello, revisa Buffers\disk.py y deriva de ahí los métodos que irán en la interfaz e incluye solo los que sean realmente comunes y no implementaciones concretas.
El código cliente debe poder depender de LA INTERFAZ "Buffer" y ambas subclases deben ser intercambiables sin cambiar el comportamiento esperado 
No cambies el comportamiento actual. 
Actualiza los imports en el resto del proyecto solo si es necesario
En cada método de "RamBuffer" cambia su contenido por un "# TODO: implementación en RAM" .
```

### Resumen del resultado

- Se creó la clase abstracta `Buffer(ABC)` en `Buffers/buffer.py` definiendo únicamente los métodos comunes del contrato (`enqueue(self, payload)`, `dequeue(self)` y `cleanup(self)` con `@abstractmethod`), excluyendo métodos internos específicos de disco (`create_slot` y `set_time`).
- Se actualizó `Buffers/disk.py` para que `Disk` herede de `Buffer` manteniendo intacta su implementación y comportamiento.
- Se actualizó el archivo temporal `Buffers/ram_kax.py` con la clase `RamBuffer(Buffer)` y sus métodos (`__init__`, `enqueue`, `dequeue`, `cleanup`) con `# TODO: implementación en RAM` (posteriormente reemplazado por la implementación definitiva en `Buffers/ram.py`).
- Al integrarse al repositorio (commit `b35c535`), también se agregó la importación y anotación de tipo `buffer: Buffer` en `Producer/producer.py` y `Consumer/consumer.py`.
- Se validó mediante Python que instanciar `Buffer()` lanza `TypeError`, que `Disk` y `RamBuffer` son subclases válidas de `Buffer`, y que `main.py --help` finaliza con código de salida `0`.

**Archivos usados:**
- **Creado:** `Buffers/buffer.py`
- **Modificados:** `Buffers/disk.py`, `Buffers/ram_kax.py` (posteriormente reemplazado por `Buffers/ram.py`), `Producer/producer.py`, `Consumer/consumer.py`
- **Consultados:** `main.py`, `Modelo/train.py`

## Ejecución de pruebas de rendimiento con parámetros de modo y capacidad

### Prompt usado

```text
Ejecuta la aplicación con el siguiente comando y valores para los parámetros

comando py main.py -r 25 -m [modo] -c [cap]

Parámetros
-r 25
-m in {disco, ram}
-c in {1, 2, 4, 8, 16, 32}
```

### Resumen del resultado

- Se activó el entorno virtual `.venv` del proyecto y se ejecutaron de forma secuencial las 12 combinaciones solicitadas de `main.py` (`-r 25`, `-m` en `{disco, ram}` y `-c` en `{1, 2, 4, 8, 16, 32}`), finalizando todas con código de salida `0`.
- Se generaron las placas rectificadas en `Output/` y se registraron las 12 filas de estadísticas (promedio, mediana y desviación estándar de tiempo total, tiempo de transferencias y elementos descartados por *overflow*) en `metrics.csv`.
- En modo `disco`, el tiempo promedio de transferencia varió de `2.3933 s` (`c=1`) a `5.7053 s` (`c=32`), con descartados entre `293.88` (`c=1`) y `79.60` (`c=16`). En modo `ram`, el tiempo promedio de transferencia se mantuvo entre `0.1229 s` (`c=1`) y `0.4910 s` (`c=32`), reduciendo los elementos descartados hasta `0.00` en `c=32`.
- También se identificó y reportó un error en nombres de encabezado duplicados generados en `metrics.csv`, corregido posteriormente en dicho archivo.

**Archivos usados:**
- **Ejecutado / consultado:** `main.py`
- **Generados / actualizados:** `metrics.csv`, `Output/`

## Redacción del archivo readme.md

### Prompt usado

```text
Redacta el readme.md siguiendo la siguiente estructura

# Producto IITC
[Descripción breve del proyecto]
## Instalación de dependencias
## Instrucciones de entrenamiento del modelo
## Instrucciones de ejecución
### Opciones

Toma en cuenta lo siguiente, el dataset se compartirá a parte por enlace y también el archivo Modelo/weights/best.pt
```

### Resumen del resultado

- Se analizó el repositorio para redactar `readme.md` reflejando la implementación real del sistema y respetando exactamente los encabezados solicitados.
- Se documentó la arquitectura concurrente productor-consumidor para detección, segmentación y rectificación de placas (`288×96` px) con `yolo11n-seg` sobre el dataset `UC3M-LP`, comparando buffers circulares en disco y RAM.
- Se incluyeron instrucciones de instalación (`Python 3.13`, CUDA 12.6, entorno virtual y `requirements.txt`), indicaciones para ubicar los archivos compartidos aparte por enlace (`Modelo/UC3M-LP/` y `Modelo/weights/best.pt`), el flujo opcional de entrenamiento con `Modelo/train.py`, comandos y ejemplos de ejecución de `main.py` y la descripción detallada de las opciones `-m`/`--modo`, `-r`/`--rep` y `-c`/`--cap`.

**Archivos usados:**
- **Generado / modificado:** `readme.md`
- **Consultados:** `main.py`, `requirements.txt`, `.gitignore`, `Modelo/train.py`, `Modelo/UC3M-LP/UC3M-LP-lp.yaml`, `Modelo/runs/uc3m_seg/args.yaml`, `Producer/producer.py`, `Consumer/consumer.py`, `Buffers/buffer.py`, `Buffers/disk.py`, `Buffers/ram.py`, `metrics.csv`

## Creación del registro de prompts en prompts.md

### Prompt usado

```text
Añade un archivo prompts.md que registre los prompts usados

Usa la siguiente estructura

# Registro de Prompts
En cumplimiento con las especificaciones de entrega del Producto 1, este documento registra los prompts utilizados con herramientas de Inteligencia Artificial durante el desarrollo del repositorio. Todos los cambios y resultados generados fueron revisados y validados antes de integrarse al proyecto.

## Tabla resumen
| Fecha | Propósito | Archivos relacionados

## [Titulo del prompt]
### Prompt usado
[texto del prompt]
### Resumen del resultado
[Incluye los archivos usados]


Usa los chats 
8eba9923-536b-4b70-967b-ac31b41f2a03
e5ceec2a-2d7c-42e8-a1b8-04d8fcb3c9e5
d81ab1c2-4891-4d31-a363-3ccb617d2c45
Este mismo chat también agregalo.
```

### Resumen del resultado

- Se revisaron los historiales de las sesiones `d81ab1c2-4891-4d31-a363-3ccb617d2c45`, `e5ceec2a-2d7c-42e8-a1b8-04d8fcb3c9e5` y `8eba9923-536b-4b70-967b-ac31b41f2a03`, junto con el historial de commits y los archivos del repositorio, para documentar con exactitud cada prompt, su fecha y los resultados integrados.
- Se creó `prompts.md` en la raíz del proyecto con el encabezado `# Registro de Prompts`, el párrafo introductorio requerido, la `## Tabla resumen` cronológica y las secciones individuales (`### Prompt usado` y `### Resumen del resultado`) correspondientes a los tres chats indicados y a esta misma sesión.

**Archivos usados:**
- **Creado:** `prompts.md`
- **Consultados:** `readme.md`, `metrics.csv`, `.gitignore`, historial de Git (`b35c535`, `99ac973`, `1189048`) y los registros de los chats `d81ab1c2-4891-4d31-a363-3ccb617d2c45`, `e5ceec2a-2d7c-42e8-a1b8-04d8fcb3c9e5`, `8eba9923-536b-4b70-967b-ac31b41f2a03` y `781e4844-ff05-4ea4-9de4-80d113b5b708`.

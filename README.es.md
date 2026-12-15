# Wordify: números de teléfono en palabras

[English](./) · [简体中文](README.zh.md) · **Español**

Wordify es un paquete de Python que convierte números de teléfono en combinaciones de palabras y dígitos, y viceversa.

**Demostración:** [denimpatel.github.io/wordify](https://denimpatel.github.io/wordify/). La interfaz de la demostración y el diccionario incluido están en inglés; esta traducción solo cambia la documentación.

Las tres operaciones principales son:

- `Wordifier().number_to_words(number)` recibe un número de teléfono como cadena y devuelve una combinación de palabras y dígitos.
- `Wordifier.words_to_number(query_string)` devuelve el número que corresponde a esa combinación.
- `Wordifier().all_wordifications(number)` devuelve todas las combinaciones encontradas.

## Instalación y ejecución local

Ejecuta los comandos de configuración desde la raíz del repositorio: usan rutas relativas y el servidor sirve el directorio actual. Una vez configurado, puedes ejecutar pytest, `run_code.py` o el ejemplo de uso desde cualquier directorio, por ejemplo mediante rutas absolutas desde `/tmp`. Los datos se localizan a partir del repositorio o paquete instalado, no del directorio de trabajo.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
.venv/bin/pytest -q --cov=algorithm --cov=utils --cov-branch --cov-fail-under=95
.venv/bin/python run_code.py
python3 -m http.server --bind 127.0.0.1 8001
```

- `pip install -r requirements.txt` instala las dependencias de prueba fijadas: pytest y pytest-cov (que instala coverage). La biblioteca solo usa la biblioteca estándar.
- `.venv/bin/pytest` debe terminar sin fallos. El número de pruebas cambia; consulta el total al ejecutarlo.
- El comando de cobertura es el criterio de CI: mide las ramas de `algorithm/` y `utils/` según `.coveragerc` (`fail_under = 95`) y devuelve un código distinto de cero por debajo del 95 %. `test/` y `run_code.py` se excluyen. Ejecuta el comando para conocer el resultado actual.
- `.venv/bin/python run_code.py` imprime `9878SCHOOL`, `9878724665` y `['98STRAIN65', '987TRAIN65', '9878SCHOOL']`.
- Para probar la demostración, abre <http://127.0.0.1:8001/> y detén el servidor con Ctrl-C al terminar.

No abras `index.html` por `file://`: el navegador impide que la página cargue `data/words.json` de esa forma. Sírvela por HTTP como arriba o usa la demostración en línea.

## Uso

Inicio rápido:

1. Configura la copia del repositorio como se indica arriba (`python3 -m venv .venv` y luego `.venv/bin/pip install -r requirements.txt`). Si solo quieres instalar el paquete, ejecuta `pip install .` desde una copia del repositorio.
2. Ejecuta el ejemplo de abajo o `.venv/bin/python run_code.py`.
3. Inicia `python3 -m http.server --bind 127.0.0.1 8001` y abre <http://127.0.0.1:8001/>.

`Wordifier.with_bundled_dictionary()` (#176) carga `data/google_10000_medium.txt` desde el paquete. Funciona desde cualquier directorio, tanto en una copia del repositorio como después de `pip install .`. Para crear diccionarios de forma incremental, sigue disponible la secuencia `Wordifier()` + `load_bundled_dictionary()`. Si la ruta relativa `data/google_10000_medium.txt` que pasas a `add_words_to_dictionary()` no existe en el directorio de trabajo, se usa la copia incluida. Si obtienes un resultado vacío, consulta `len(wordifier)` o `wordifier.word_count` (palabras únicas cargadas), `wordifier.is_dictionary_loaded`, `'word' in wordifier`, `repr(wordifier)` y `Wordifier.__version__` (#190).

```python
from  algorithm.wordifier import Wordifier

wordifier = Wordifier.with_bundled_dictionary()
number = "9878724665"
wordified_number = "9878SCHOOL"
response = Wordifier.words_to_number(wordified_number) # returns phone number
print("Words to number: Query: ", wordified_number, "Response: ", response, "\n")
response = wordifier.number_to_words(number) # returns wordified number
print("Number to words: Query: ", number, "Response: ", response, "\n")
response = wordifier.all_wordifications(number) # returns list of wordified numbers
print("All wordification for Number: ", number)
print(response, "\n")
```

#### Salida

```
Words to number: Query:  9878SCHOOL Response:  9878724665

Number to words: Query:  9878724665 Response:  9878SCHOOL

All wordification for Number:  9878724665
['98STRAIN65', '987TRAIN65', '9878SCHOOL']
```

Tras ejecutar `pip install .`, el comando `wordify` hace las mismas conversiones desde la terminal, sin escribir un archivo Python:

```bash
wordify 9878724665          # 9878SCHOOL
wordify 9878724665 --all    # every wordification, one per line
wordify --words 55PIZZA     # 5574992
wordify 9878724665 --dictionary mywords.txt   # custom txt dictionary
printf '9878724665\n5574992\n' | wordify --stdin          # batch, one result per line
printf '55PIZZA\n' | wordify --stdin --words              # batch words mode
wordify 9878724665 --json   # {"input": "9878724665", "result": "9878SCHOOL"}
```

Códigos de salida:

- `0`: éxito. Si el número es válido pero no tiene coincidencias, no se imprime nada. En el modo de texto con `--stdin` se imprime una línea vacía para mantener la correspondencia entre entradas y salidas.
- `1`: error de ejecución. Se muestra `error: ...` en stderr, sin traza; en un lote se siguen procesando las líneas restantes.
- `2`: error de uso.

Con `--stdin --json`, se devuelve un arreglo JSON con un objeto `{"input", "result"}` (o `"results"` con `--all`) por cada línea no vacía, o `{"input", "error"}` si falla.

### Comportamiento según la entrada

| Entrada | `number_to_words` / `all_wordifications` | `words_to_number` |
|---|---|---|
| `(987) 872-4665` | Quita los espacios y signos antes de tratarlo como `9878724665` | Convierte letras en dígitos del teclado; deja intactos los dígitos, espacios y `()-.` (`18-SUPPORT` → `18-7877678`) |
| Longitud tras limpiar | De 3 a 13 dígitos; si no, lanza `ValueError` | Sin límite (recorrido lineal) |
| Letras en un número | Lanza `ValueError`: solo se permiten dígitos | — |
| `0`/`1` después de los dos primeros dígitos | Lanza `ValueError` (se rechaza `555-0100`) | Deja intactos los dígitos `0`/`1` escritos |
| Dos primeros dígitos | Siempre se conservan como prefijo, sin convertirlos en palabras | Se tratan como cualquier otro carácter |
| Número válido sin coincidencias | Devuelve `''` / `[]`, sin error | No aplica |
| Varias coincidencias | `number_to_words` conserva la palabra más larga (en caso de empate gana la última); `all_wordifications` devuelve todas en el orden de generación | No aplica |
| Cadena vacía | Lanza `ValueError` | Lanza `ValueError` |
| Letra no ASCII (`café`) | Se limpia primero y se rechaza al comprobar que solo haya dígitos | Lanza `ValueError` e identifica el carácter |
| Entrada que no es una cadena | Lanza `TypeError` | Lanza `TypeError` |

Diccionarios personalizados (`add_words_to_dictionary`): una palabra por línea. Solo se usa el primer elemento de cada línea y las palabras deben contener únicamente letras minúsculas de `a` a `z`. La carga es atómica: un elemento inválido lanza `ValueError` y deja intacto el diccionario. El diccionario incluido contiene 5459 palabras únicas.

Entradas nativas (#181): las rutas pueden ser objetos `os.PathLike`. Para cargar listas de cuadernos o conjuntos generados, usa `wordifier.add_words_from_iterable(words, normalize_case=False)` sin archivo temporal. Devuelve el número de palabras nuevas y únicas, omite las vacías y carga de forma atómica. `normalize_case=True` convierte a minúsculas antes de validar (por defecto se exige `a`–`z`). `wordifier.clear_dictionary()` vacía el diccionario. `replace_dictionary_from_txt(path)` y `replace_dictionary_from_iterable(words)` lo sustituyen de forma atómica.

Procesamiento por lotes (#187): reutiliza una instancia cargada con `wordifier.wordify_many(numbers)`. Conserva el orden; ante un elemento inválido, lanza un error por defecto o devuelve `None` con `collect_errors=True`. El coste crece exponencialmente con la longitud tras limpiar. Los números típicos de 10 dígitos son rápidos, pero entradas extremas de 13 dígitos (por ejemplo, solo `9`) pueden tardar decenas de segundos en recorrer todas las combinaciones. Ajusta los tiempos de espera. Después de cargar el diccionario, las conversiones solo lo leen; en CPython es seguro hacer llamadas concurrentes a la misma instancia mientras ningún otro hilo modifique el diccionario.

Clasificación y explicación opcionales (#180/#183): `wordifier.ranked_wordifications(number, limit=None, min_word_length=1)` elimina duplicados de `all_wordifications()`, filtra por longitud de palabra, ordena de mayor a menor longitud (en empates conserva el orden de generación) y limita el resultado a `limit`. `wordifier.explain_wordification(number)` devuelve `None` si no hay coincidencia o un diccionario (`input`, `cleaned`, `prefix`, `word`, `segments`, `suffix`, `matched_length`, `result`) que describe el resultado seleccionado por `number_to_words`. Ambas operaciones aplican las mismas validaciones de `TypeError` y `ValueError` que las principales. La clasificación también valida `limit` y `min_word_length`.

Ejemplos desde la raíz del repositorio, sin instalar el paquete:

- `python examples/basic.py`: las tres operaciones principales (`run_code.py` sigue disponible por compatibilidad).
- `python examples/custom_dictionary.py`: una lista propia desde un archivo de texto o un iterable.
- `python examples/batch_csv.py`: convierte una columna CSV con `wordify_many`.
- `python examples/error_handling.py`: diferencia los errores de los resultados vacíos.

## Supuestos

- Para `number_to_words` y `all_wordifications`, la entrada limpia debe tener de 3 a 13 dígitos (`MAX_NUMBER_LENGTH = 13` en `algorithm/wordifier.py`). Una longitud distinta o un carácter que no sea un dígito provocan `ValueError` de inmediato; así se evita una búsqueda combinatoria innecesaria.
- Los primeros dos dígitos se conservan como prefijo y nunca se convierten en palabras. Los restantes no pueden contener 0 ni 1; en ese caso se lanza `ValueError`.
- `len(Dictionary)` cuenta cada palabra una vez. Repetir llamadas a `add_single_word` o líneas en la carga no aumenta el total ni duplica resultados. El diccionario incluido carga 5459 palabras únicas, sin duplicados.
- Wordify solo convierte números y palabras. No reserva ni registra, ni comprueba la disponibilidad de números de teléfono, marcas, dominios o nombres de usuario. Consulta la disponibilidad y los derechos con tu proveedor y asesores cualificados antes del uso. La lista de comprobación de la demostración es orientativa y no constituye asesoramiento legal.

## Contribuir

Se aceptan solicitudes de incorporación de cambios (PR). Para cambios importantes, abre primero un issue para acordar el alcance. Actualiza las pruebas cuando corresponda.

Colaboradores y agentes de IA: consulta [`AGENTS.md`](AGENTS.md) para conocer la arquitectura (biblioteca Python y versión JavaScript para la demostración), las reglas de paridad, sincronización del diccionario, resolución de los datos desde cualquier directorio de trabajo, cobertura del 95 % y escape de la salida de la demostración. También contiene los comandos exactos de configuración, prueba y despliegue. `improve.md` describe el proceso de mejora automatizada y se remite a `AGENTS.md` para los detalles del código.

## Licencia

[MIT](https://choosealicense.com/licenses/mit/)

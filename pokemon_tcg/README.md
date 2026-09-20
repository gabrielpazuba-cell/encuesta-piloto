# Base de datos Pokémon TCG — últimos 3 años

Base de datos local y completa de las cartas del Juego de Cartas Coleccionables
Pokémon publicadas en los **últimos 3 años**, pensada para analizar combinaciones
de cartas en detalle.

---

## 1. Qué contiene

| Dato | Cantidad |
|---|---|
| Colecciones (expansiones) | **21**, desde `151` (22/09/2023) hasta `30th Celebration` (16/09/2026) |
| Cartas (todas las impresiones) | **3.817** |
| Cartas distintas (sin contar reimpresiones) | **2.603** |
| Legales hoy en el formato Standard | **3.446** impresiones |
| Ataques catalogados | **4.819** |
| Habilidades catalogadas | **754** |
| Etiquetas de comportamiento | **46** |

Cubre las series **Scarlet & Violet** (`sv3pt5` … `rsv10pt5`) y **Mega Evolution**
(`me1` … `me55c`) completas.

De cada carta se guarda: nombre, colección, número, rareza, artista, HP, tipos,
subtipos, etapa evolutiva, de qué evoluciona y a qué evoluciona, coste de
retirada, debilidades, resistencias, marca de regulación, legalidad en
Standard / Expanded / Unlimited, **todos sus ataques** (coste exacto, coste
convertido, daño y texto), **todas sus habilidades**, la caja de reglas, el
texto de ambientación y las URLs de las imágenes.

---

## 2. De dónde salen los datos (y qué NO incluyen)

**Fuente:** el repositorio oficial de datos de la Pokémon TCG API,
<https://github.com/PokemonTCG/pokemon-tcg-data>. Es exactamente el mismo
conjunto de datos que sirve `api.pokemontcg.io`.

> **Nota sobre el acceso.** La API `api.pokemontcg.io` está **bloqueada por la
> política de red** del entorno donde se construyó esta base (el proxy devuelve
> 403 para ese dominio). Por eso los datos se tomaron del repositorio de datos
> del mismo proyecto, que sí es accesible y contiene la información íntegra.
> No es una fuente de segunda mano: es el origen de la propia API.

La versión incluida se construyó a partir del commit `39a26a14`
(16/09/2026, "Pokemon 30th Celebration"). La trazabilidad exacta está guardada
dentro de la propia base, en la tabla `metadatos`.

**Limitaciones que conviene tener presentes:**

1. **No hay precios.** Esta fuente no publica cotizaciones de TCGPlayer ni de
   Cardmarket. Si necesitás precios hay que sumar otra fuente.
2. **Los textos están en inglés.** Es el idioma en que se publican los datos.
   Los nombres de tablas y columnas sí están en español.
3. **Las dos colecciones más nuevas** (`me55` y `me55c`, del 16/09/2026) todavía
   no tienen legalidad asignada en la fuente: aparecen como `Desconocida`.
4. La legalidad en Standard refleja el estado en la fecha del commit; **rota
   cada año**. La columna fiable a largo plazo es `marca_regulacion`.

---

## 3. Cómo usarla

Hay tres formas, de menos a más técnica.

### A. Sin programar: abrirla con un visor

El archivo `pokemon_tcg.sqlite` es una base SQLite estándar. Se abre con
**DB Browser for SQLite** (gratis, <https://sqlitebrowser.org>): descargás el
archivo, lo abrís con el programa y podés navegar tablas, filtrar y ordenar
haciendo clic, sin escribir nada.

### B. Con los comandos ya preparados

Todos se ejecutan parado en esta carpeta. No hace falta instalar nada:
solo Python 3, que ya viene en macOS y Linux.

```bash
python3 consultar.py resumen                 # qué hay dentro de la base
python3 consultar.py carta "Charizard ex"    # ficha completa de una carta
python3 consultar.py buscar "search your deck" --standard
python3 consultar.py etiquetas               # las 46 etiquetas disponibles
python3 consultar.py combo acelera_energia tiene_habilidad --standard
python3 consultar.py ataques --standard --max-coste 2 --orden eficiencia
python3 consultar.py habilidades "from your discard pile" --standard
python3 consultar.py sql "SELECT ..."        # consulta libre
python3 consultar.py exportar                # vuelca todo a CSV para Excel
```

Opciones que sirven en casi todos los comandos:

| Opción | Qué hace |
|---|---|
| `--standard` | Solo cartas legales hoy en el formato Standard. |
| `--todas` | Muestra cada reimpresión por separado (por defecto se agrupan). |
| `--limite N` | Cuántas filas mostrar (por defecto 30). |
| `--csv` | Salida en formato CSV en vez de tabla. |

### C. Con SQL, para análisis a medida

Ver la sección 6, "Recetas".

---

## 4. Cómo está organizada la base

### Tablas principales

| Tabla | Qué guarda |
|---|---|
| `colecciones` | Una fila por expansión: fecha, serie, totales, legalidad. |
| `cartas` | **Tabla central.** Una fila por carta impresa. |
| `ataques` | Una fila por ataque (una carta puede tener varios). |
| `habilidades` | Una fila por habilidad. |
| `carta_etiquetas` | Qué hace cada carta (ver sección 5). |
| `definiciones_etiquetas` | Qué significa cada etiqueta y con qué patrón se detectó. |
| `metadatos` | Origen de los datos, commit y fecha de construcción. |

Tablas de apoyo: `carta_tipos`, `carta_subtipos`, `carta_reglas`,
`carta_evoluciona_a`, `carta_pokedex`, `debilidades`, `resistencias`,
`coste_retirada_detalle`, `ataque_coste_detalle`.

### Vistas (consultas ya armadas, se usan igual que una tabla)

| Vista | Para qué sirve |
|---|---|
| **`v_unicas_detalle`** | **La más útil.** Una fila por carta *distinta*, con todas sus columnas y la legalidad ya resuelta. Usala para analizar combinaciones. |
| `v_cartas` | Todas las impresiones, con las etiquetas pegadas. |
| `v_standard` | Solo lo legal hoy en Standard. |
| `v_ataques` | Cada ataque con los datos de su carta y el **daño por energía**. |
| `v_habilidades` | Cada habilidad con los datos de su carta. |
| `v_unicas` | Versión resumida de `v_unicas_detalle`. |
| `v_etiquetas_resumen` | Las etiquetas, su descripción y cuántas cartas tiene cada una. |
| `busqueda` | Índice de texto completo (FTS5) para buscar palabras al instante. |

### Columnas de `cartas` que más vas a usar

`nombre`, `supertipo` (`Pokémon`/`Trainer`/`Energy`), `tipos`, `subtipos`,
`etapa`, `hp`, `coste_retirada`, `dano_max` (mayor daño base de sus ataques),
`coste_min_ataque` (energías del ataque más barato), `n_habilidades`,
`marca_regulacion`, `legal_standard`, `evoluciona_de`, `texto_completo`,
y las banderas `es_pokemon`, `es_entrenador`, `es_energia`, `es_ex`, `es_mega`,
`es_tera`, `es_ace_spec`, `tipo_entrenador`.

> **Detalle importante sobre reimpresiones.** Una misma carta reimpresa puede
> cambiar de marca de regulación (por ejemplo, *Judge* existe como `G` y como
> `J`). Por eso `v_unicas_detalle` trae `marca_mas_nueva`, `marcas_todas` y
> `legal_standard_efectiva` (que vale `Legal` si **alguna** de sus impresiones
> lo es, que es lo que importa para poder jugarla).

---

## 5. Las etiquetas: la capa para buscar combinaciones

Cada carta se clasifica automáticamente según **lo que hace**, buscando
patrones de texto. Así no necesitás acordarte del nombre de cada carta: pedís
"todo lo que acelera energía y además tiene habilidad".

Las etiquetas se agrupan en categorías: `motor` (consistencia), `energia`,
`recursion`, `movilidad`, `disrupcion`, `dano`, `defensa`, `premios`,
`estados`, `azar`, `estructura`, `coste` y `atributo`.

Ver la lista completa con:

```bash
python3 consultar.py etiquetas              # nombres, descripción y cuántas cartas
python3 consultar.py etiquetas --patrones   # el patrón exacto que se buscó
```

**Cómo se asignan, y por qué es auditable.** El patrón exacto de cada etiqueta
queda guardado dentro de la base (`definiciones_etiquetas.patron`), así que
siempre podés verificar por qué una carta quedó marcada. Además se registra el
`origen` de cada etiqueta: `ataque`, `habilidad`, `reglas` o `atributo`.

**Un cuidado que se tomó:** el texto genérico del reglamento que se imprime en
muchísimas cartas (la regla de los Pokémon ex, "solo 1 Supporter por turno",
etc.) se **excluye** al etiquetar. Si no, toda carta ex quedaría marcada como
"afecta a los premios" sin hacer nada especial con los premios. Ese filtro baja
la etiqueta `afecta_premios` de 752 cartas (ruido) a 157 (efectos reales).

**Limitación honesta:** las etiquetas son una ayuda de búsqueda basada en
coincidencia de texto, no una lectura de las reglas. Sirven para *acotar* el
universo de cartas candidatas; la sinergia real siempre hay que confirmarla
leyendo el texto de la carta (para eso está `consultar.py carta "<nombre>"`).

---

## 6. Recetas: consultas para analizar combinaciones

Todas están probadas. Se ejecutan así:

```bash
python3 consultar.py sql "PEGÁ ACÁ LA CONSULTA"
```

**Aceleradores de energía de un tipo concreto, legales en Standard**

```sql
SELECT nombre, tipos, etapa, hp, marca_regulacion
FROM v_unicas_detalle
WHERE legal_standard_efectiva = 'Legal'
  AND tipos LIKE '%Fire%'
  AND id IN (SELECT carta_id FROM carta_etiquetas WHERE etiqueta = 'acelera_energia')
ORDER BY hp DESC;
```

**Atacantes baratos y fuertes (pegan mucho con poca energía)**

```sql
SELECT nombre, tipos, etapa, hp, dano_max, coste_min_ataque
FROM v_unicas_detalle
WHERE legal_standard_efectiva = 'Legal'
  AND coste_min_ataque <= 2 AND dano_max >= 180
ORDER BY dano_max DESC;
```

**Pivotes: retirada gratis + habilidad (entran, usan la habilidad y salen)**

```sql
SELECT nombre, tipos, hp, etapa
FROM v_unicas_detalle
WHERE legal_standard_efectiva = 'Legal'
  AND coste_retirada = 0 AND n_habilidades > 0
ORDER BY hp DESC;
```

**Línea de evolución completa de cada Etapa 2, con cuántas versiones hay de
cada eslabón** (clave para saber si la línea es viable)

```sql
SELECT b.nombre AS basico, s1.nombre AS etapa1, s2.nombre AS etapa2,
       s2.hp, s2.dano_max,
       COUNT(DISTINCT b.id)  AS versiones_basico,
       COUNT(DISTINCT s1.id) AS versiones_etapa1
FROM v_unicas_detalle s2
JOIN v_unicas_detalle s1 ON s1.nombre = s2.evoluciona_de
JOIN v_unicas_detalle b  ON b.nombre  = s1.evoluciona_de
WHERE s2.legal_standard_efectiva = 'Legal' AND s2.etapa = 'Stage 2'
GROUP BY s2.id
ORDER BY s2.dano_max DESC;
```

**Todo lo que nombra a un Pokémon concreto** (sus versiones y sus apoyos)

```sql
SELECT nombre, supertipo, subtipos, substr(texto_completo, 1, 120) AS texto
FROM v_unicas_detalle
WHERE texto_completo LIKE '%Pikachu%'
  AND legal_standard_efectiva = 'Legal';
```

> Dato útil que sale de esta consulta: en estos 3 años **casi ninguna carta de
> apoyo nombra a un Pokémon puntual**. Con `AND nombre NOT LIKE '%Pikachu%'`
> agregado, el resultado para Pikachu es **una sola carta** (*Light Ball*), y
> para Charizard o Eevee es **ninguna**. El apoyo dirigido hoy se hace por la
> mecánica de entrenador (*Iono's*, *N's*, *Team Rocket's*…): ver la receta de
> más abajo.

**Las cartas ACE SPEC disponibles** (solo se puede llevar 1 por mazo)

```sql
SELECT nombre, tipo_entrenador, marca_regulacion, texto_reglas
FROM v_unicas_detalle
WHERE es_ace_spec = 1 AND legal_standard_efectiva = 'Legal';
```

**Sinergia dentro de una misma habilidad** (no dos textos sueltos de la carta)

```sql
SELECT u.nombre, u.tipos, u.hp, h.habilidad, h.texto
FROM v_unicas_detalle u
JOIN v_habilidades h ON h.carta_id = u.id
WHERE u.legal_standard_efectiva = 'Legal'
  AND h.texto LIKE '%search your deck%'
  AND h.texto LIKE '%Energy%';
```

**Mecánica "Pokémon de entrenador"** (*Iono's*, *N's*, *Team Rocket's*…), muy
relevante en el metajuego actual

```sql
SELECT substr(nombre, 1, instr(nombre, '''') - 1) AS entrenador, COUNT(*) AS cartas
FROM v_unicas_detalle
WHERE nombre LIKE '%''s %' AND legal_standard_efectiva = 'Legal'
GROUP BY entrenador HAVING cartas >= 8 ORDER BY cartas DESC;
```

**Qué tan eficiente pega cada tipo, en promedio** (para elegir color de mazo)

```sql
SELECT tipos, COUNT(*) AS n, ROUND(AVG(dano * 1.0 / coste_total), 1) AS dano_medio_x_energia
FROM v_ataques
WHERE legal_standard = 'Legal' AND dano IS NOT NULL AND coste_total > 0
  AND carta_id IN (SELECT id FROM v_unicas)
  AND tipos IS NOT NULL AND tipos NOT LIKE '%,%'
GROUP BY tipos HAVING n >= 20
ORDER BY dano_medio_x_energia DESC;
```

**Buscar una frase exacta en cualquier texto de carta** (búsqueda instantánea)

```sql
SELECT c.nombre, c.coleccion_nombre
FROM busqueda b JOIN cartas c ON c.id = b.carta_id
WHERE busqueda MATCH '"search your deck for a Pokémon"';
```

---

## 7. Reconstruir o actualizar la base

Cuando salgan cartas nuevas, basta con actualizar la fuente y reconstruir. Tarda
alrededor de **un segundo**.

```bash
# 1) traer los datos más recientes
git -C ../pokemon-tcg-data pull          # o clonarlo la primera vez:
# git clone --depth 1 https://github.com/PokemonTCG/pokemon-tcg-data

# 2) reconstruir
python3 construir_base.py
```

Opciones del constructor:

| Opción | Qué hace |
|---|---|
| `--anios N` | Cuántos años hacia atrás incluir (por defecto **3**). |
| `--desde AAAA-MM-DD` | Fecha de corte exacta. |
| `--todo` | Incluir **todas** las colecciones desde 1999 (~20.000 cartas). |
| `--datos RUTA` | Dónde está el repo `pokemon-tcg-data`. |
| `--salida RUTA` | Nombre del archivo `.sqlite` a generar. |

Si no encuentra los datos, el script los clona solo.

---

## 8. Archivos de este directorio

| Archivo | Qué es |
|---|---|
| `pokemon_tcg.sqlite` | **La base de datos**, lista para usar (9,8 MB). |
| `construir_base.py` | Script que construye la base desde los datos oficiales. |
| `esquema.sql` | Definición de tablas, índices y vistas, comentada. |
| `etiquetas.py` | Definición de las 46 etiquetas y sus patrones. |
| `consultar.py` | Herramienta de consulta por línea de comandos. |
| `README.md` | Este documento. |

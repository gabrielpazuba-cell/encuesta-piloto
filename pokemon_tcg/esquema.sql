-- ============================================================================
--  BASE DE DATOS POKEMON TCG  -  ESQUEMA
--  Fuente: https://github.com/PokemonTCG/pokemon-tcg-data (datos oficiales de
--  la Pokemon TCG API, en ingles).
--
--  Los nombres de tablas y columnas estan en espanol para que sean faciles de
--  recordar. El CONTENIDO de las cartas (nombres, textos de ataques) esta en
--  ingles, porque asi viene en la fuente.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- METADATOS: de donde salio esta base y cuando se construyo.
-- ---------------------------------------------------------------------------
CREATE TABLE metadatos (
    clave TEXT PRIMARY KEY,
    valor TEXT
);

-- ---------------------------------------------------------------------------
-- COLECCIONES (en ingles: "sets"). Cada expansion de cartas.
-- ---------------------------------------------------------------------------
CREATE TABLE colecciones (
    id                 TEXT PRIMARY KEY,   -- ej: 'sv8'
    nombre             TEXT NOT NULL,      -- ej: 'Surging Sparks'
    serie              TEXT,               -- ej: 'Scarlet & Violet'
    total_impreso      INTEGER,            -- numero que figura impreso en la carta
    total              INTEGER,            -- total real incluyendo secretas
    codigo_ptcgo       TEXT,               -- sigla usada en listas de mazo
    fecha_lanzamiento  TEXT,               -- 'AAAA-MM-DD'
    actualizado        TEXT,
    legal_standard     TEXT,
    legal_expanded     TEXT,
    legal_unlimited    TEXT,
    img_simbolo        TEXT,
    img_logo           TEXT
);

-- ---------------------------------------------------------------------------
-- CARTAS: una fila por carta. Tabla principal.
-- ---------------------------------------------------------------------------
CREATE TABLE cartas (
    id                 TEXT PRIMARY KEY,   -- ej: 'sv8-4'
    coleccion_id       TEXT NOT NULL REFERENCES colecciones(id),
    coleccion_nombre   TEXT,               -- copiado aqui para no tener que cruzar tablas
    serie              TEXT,
    fecha_lanzamiento  TEXT,
    nombre             TEXT NOT NULL,      -- ej: 'Durant ex'
    supertipo          TEXT,               -- 'Pokémon' | 'Trainer' | 'Energy'
    numero             TEXT,               -- numero impreso, puede tener letras
    numero_orden       INTEGER,            -- parte numerica, para ordenar
    rareza             TEXT,
    artista            TEXT,

    -- Datos de combate (solo Pokemon)
    hp                 INTEGER,
    coste_retirada     INTEGER,            -- cuantas energias cuesta retirarse
    tipos              TEXT,               -- ej: 'Grass' o 'Fire,Water' (separados por coma)
    subtipos           TEXT,               -- ej: 'Basic,ex'
    etapa              TEXT,               -- 'Basic' | 'Stage 1' | 'Stage 2' | 'MEGA' | ...
    evoluciona_de      TEXT,               -- nombre del Pokemon previo
    marca_regulacion   TEXT,               -- 'G','H','I','J' - define rotacion de Standard

    -- Banderas rapidas (1 = si, 0 = no). Sirven para filtrar sin escribir texto.
    es_pokemon         INTEGER NOT NULL DEFAULT 0,
    es_entrenador      INTEGER NOT NULL DEFAULT 0,
    es_energia         INTEGER NOT NULL DEFAULT 0,
    es_ex              INTEGER NOT NULL DEFAULT 0,
    es_mega            INTEGER NOT NULL DEFAULT 0,
    es_tera            INTEGER NOT NULL DEFAULT 0,
    es_ace_spec        INTEGER NOT NULL DEFAULT 0,
    tipo_entrenador    TEXT,               -- 'Supporter' | 'Item' | 'Stadium' | 'Pokémon Tool'

    -- Resumen util para analisis
    n_ataques          INTEGER NOT NULL DEFAULT 0,
    n_habilidades      INTEGER NOT NULL DEFAULT 0,
    dano_max           INTEGER,            -- mayor dano base entre sus ataques
    coste_min_ataque   INTEGER,            -- energias del ataque mas barato

    -- Legalidad de torneo
    legal_standard     TEXT,               -- 'Legal' | 'Not Legal' | 'Desconocida'
    legal_expanded     TEXT,
    legal_unlimited    TEXT,

    -- Textos
    texto_reglas       TEXT,               -- caja de reglas (regla ex, ACE SPEC, texto de Item...)
    texto_sabor        TEXT,
    texto_completo     TEXT,               -- nombre + habilidades + ataques + reglas, todo junto
    clave_texto        TEXT,               -- texto_completo normalizado (sin dobles espacios ni
                                           -- saltos de linea, en minusculas). Sirve para detectar
                                           -- que dos reimpresiones son la MISMA carta aunque el
                                           -- texto venga formateado distinto.

    img_pequena        TEXT,
    img_grande         TEXT
);

CREATE INDEX idx_cartas_nombre      ON cartas(nombre);
CREATE INDEX idx_cartas_coleccion   ON cartas(coleccion_id);
CREATE INDEX idx_cartas_supertipo   ON cartas(supertipo);
CREATE INDEX idx_cartas_standard    ON cartas(legal_standard);
CREATE INDEX idx_cartas_marca       ON cartas(marca_regulacion);
CREATE INDEX idx_cartas_fecha       ON cartas(fecha_lanzamiento);
CREATE INDEX idx_cartas_tipoentr    ON cartas(tipo_entrenador);
CREATE INDEX idx_cartas_clave       ON cartas(nombre, clave_texto);

-- ---------------------------------------------------------------------------
-- ATAQUES: una fila por ataque (una carta puede tener varios).
-- ---------------------------------------------------------------------------
CREATE TABLE ataques (
    id            INTEGER PRIMARY KEY,
    carta_id      TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    orden         INTEGER NOT NULL,        -- 1 = primer ataque de la carta
    nombre        TEXT,
    coste         TEXT,                    -- ej: 'Grass,Colorless,Colorless'
    coste_total   INTEGER,                 -- ej: 3
    dano_texto    TEXT,                    -- ej: '120+'
    dano          INTEGER,                 -- ej: 120
    dano_sufijo   TEXT,                    -- ej: '+' , '×' , '-'
    texto         TEXT                     -- efecto del ataque (en ingles)
);
CREATE INDEX idx_ataques_carta  ON ataques(carta_id);
CREATE INDEX idx_ataques_dano   ON ataques(dano);
CREATE INDEX idx_ataques_coste  ON ataques(coste_total);

-- ---------------------------------------------------------------------------
-- HABILIDADES: una fila por habilidad.
-- ---------------------------------------------------------------------------
CREATE TABLE habilidades (
    id        INTEGER PRIMARY KEY,
    carta_id  TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    orden     INTEGER NOT NULL,
    nombre    TEXT,
    tipo      TEXT,                        -- 'Ability', 'Poké-BODY', etc.
    texto     TEXT
);
CREATE INDEX idx_habilidades_carta ON habilidades(carta_id);

-- ---------------------------------------------------------------------------
-- Tablas de apoyo (relaciones uno-a-muchos)
-- ---------------------------------------------------------------------------
CREATE TABLE carta_tipos (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    orden    INTEGER NOT NULL,
    tipo     TEXT NOT NULL,
    PRIMARY KEY (carta_id, orden)
);
CREATE INDEX idx_carta_tipos_tipo ON carta_tipos(tipo);

CREATE TABLE carta_subtipos (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    subtipo  TEXT NOT NULL,
    PRIMARY KEY (carta_id, subtipo)
);
CREATE INDEX idx_carta_subtipos_sub ON carta_subtipos(subtipo);

CREATE TABLE carta_reglas (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    orden    INTEGER NOT NULL,
    texto    TEXT NOT NULL,
    PRIMARY KEY (carta_id, orden)
);

CREATE TABLE carta_evoluciona_a (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    nombre   TEXT NOT NULL,
    PRIMARY KEY (carta_id, nombre)
);

CREATE TABLE carta_pokedex (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    numero   INTEGER NOT NULL,
    PRIMARY KEY (carta_id, numero)
);

CREATE TABLE debilidades (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    tipo     TEXT NOT NULL,
    valor    TEXT,
    PRIMARY KEY (carta_id, tipo)
);

CREATE TABLE resistencias (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    tipo     TEXT NOT NULL,
    valor    TEXT,
    PRIMARY KEY (carta_id, tipo)
);

CREATE TABLE coste_retirada_detalle (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    orden    INTEGER NOT NULL,
    energia  TEXT NOT NULL,
    PRIMARY KEY (carta_id, orden)
);

CREATE TABLE ataque_coste_detalle (
    ataque_id INTEGER NOT NULL REFERENCES ataques(id) ON DELETE CASCADE,
    orden     INTEGER NOT NULL,
    energia   TEXT NOT NULL,
    PRIMARY KEY (ataque_id, orden)
);

-- ---------------------------------------------------------------------------
-- ETIQUETAS: clasificacion automatica de lo que HACE cada carta.
-- Esta es la capa pensada para buscar combinaciones.
-- Cada etiqueta se asigna buscando un patron de texto (ver definiciones_etiquetas).
-- ---------------------------------------------------------------------------
CREATE TABLE definiciones_etiquetas (
    etiqueta    TEXT PRIMARY KEY,
    categoria   TEXT,
    descripcion TEXT,   -- que significa, en espanol
    patron      TEXT    -- la expresion regular exacta que se busco (en ingles)
);

CREATE TABLE carta_etiquetas (
    carta_id TEXT NOT NULL REFERENCES cartas(id) ON DELETE CASCADE,
    etiqueta TEXT NOT NULL REFERENCES definiciones_etiquetas(etiqueta),
    origen   TEXT,   -- 'ataque' | 'habilidad' | 'reglas' | 'atributo'
    PRIMARY KEY (carta_id, etiqueta, origen)
);
CREATE INDEX idx_carta_etiquetas_et ON carta_etiquetas(etiqueta);

-- ---------------------------------------------------------------------------
-- BUSQUEDA DE TEXTO COMPLETO (FTS5): permite buscar palabras dentro de
-- cualquier texto de la carta de forma instantanea.
-- ---------------------------------------------------------------------------
CREATE VIRTUAL TABLE busqueda USING fts5(
    carta_id UNINDEXED,
    nombre,
    texto,
    tokenize = 'unicode61 remove_diacritics 2'
);

-- ============================================================================
--  VISTAS: consultas ya preparadas. Se usan igual que una tabla.
-- ============================================================================

-- v_cartas: la carta con sus etiquetas ya pegadas. Es la vista "de todos los dias".
CREATE VIEW v_cartas AS
SELECT c.*,
       (SELECT group_concat(e.etiqueta, ',')
          FROM (SELECT DISTINCT carta_id, etiqueta FROM carta_etiquetas) e
         WHERE e.carta_id = c.id) AS etiquetas
FROM cartas c;

-- v_standard: solo lo que hoy es legal en el formato Standard (torneo oficial).
CREATE VIEW v_standard AS
SELECT * FROM v_cartas WHERE legal_standard = 'Legal';

-- v_ataques: cada ataque con los datos de su carta y su eficiencia.
CREATE VIEW v_ataques AS
SELECT a.id            AS ataque_id,
       c.id            AS carta_id,
       c.nombre        AS carta,
       c.supertipo,
       c.tipos,
       c.subtipos,
       c.hp,
       c.marca_regulacion,
       c.legal_standard,
       c.coleccion_nombre,
       c.fecha_lanzamiento,
       a.nombre        AS ataque,
       a.coste,
       a.coste_total,
       a.dano_texto,
       a.dano,
       a.dano_sufijo,
       CASE WHEN a.coste_total > 0 AND a.dano IS NOT NULL
            THEN ROUND(a.dano * 1.0 / a.coste_total, 1) END AS dano_por_energia,
       a.texto
FROM ataques a JOIN cartas c ON c.id = a.carta_id;

-- v_habilidades: cada habilidad con los datos de su carta.
CREATE VIEW v_habilidades AS
SELECT h.id       AS habilidad_id,
       c.id       AS carta_id,
       c.nombre   AS carta,
       c.tipos,
       c.subtipos,
       c.hp,
       c.marca_regulacion,
       c.legal_standard,
       c.coleccion_nombre,
       c.fecha_lanzamiento,
       h.nombre   AS habilidad,
       h.tipo,
       h.texto
FROM habilidades h JOIN cartas c ON c.id = h.carta_id;

-- v_unicas: una sola fila por carta distinta (mismo nombre + mismo texto).
-- Evita que una reimpresion aparezca 5 veces al buscar combinaciones.
--
-- Detalle importante: una misma carta reimpresa puede cambiar de MARCA DE
-- REGULACION (ej. Judge existe como G y como J). Como la marca decide la
-- rotacion de Standard, aqui se informa la MAS NUEVA (las letras ordenan
-- G < H < I < J) y ademas la lista completa. La legalidad se resuelve a
-- 'Legal' si ALGUNA de sus impresiones es legal, que es lo que importa
-- para poder jugarla.
CREATE VIEW v_unicas AS
SELECT substr(MIN(IFNULL(fecha_lanzamiento,'9999-99-99') || '|' || id), 12) AS id,
       substr(MAX(IFNULL(fecha_lanzamiento,'0000-00-00') || '|' || id), 12) AS id_mas_nuevo,
       nombre,
       supertipo,
       MAX(tipos)            AS tipos,
       MAX(subtipos)         AS subtipos,
       MAX(etapa)            AS etapa,
       MAX(hp)               AS hp,
       MAX(coste_retirada)   AS coste_retirada,
       MAX(marca_regulacion) AS marca_regulacion,
       group_concat(DISTINCT marca_regulacion) AS marcas_todas,
       CASE WHEN SUM(legal_standard = 'Legal')     > 0 THEN 'Legal'
            WHEN SUM(legal_standard = 'Not Legal') > 0 THEN 'Not Legal'
            ELSE 'Desconocida' END AS legal_standard,
       MIN(fecha_lanzamiento) AS primera_aparicion,
       MAX(fecha_lanzamiento) AS ultima_aparicion,
       COUNT(*)               AS n_reimpresiones,
       group_concat(DISTINCT coleccion_id) AS colecciones,
       MAX(n_ataques)         AS n_ataques,
       MAX(n_habilidades)     AS n_habilidades,
       MAX(dano_max)          AS dano_max,
       MAX(coste_min_ataque)  AS coste_min_ataque,
       MAX(texto_completo)    AS texto_completo
FROM cartas
GROUP BY nombre, supertipo, IFNULL(clave_texto, '');

-- v_unicas_detalle: como v_unicas pero con TODAS las columnas de la carta.
-- Es la vista recomendada para analizar combinaciones: una fila por carta
-- distinta, con la marca de regulacion y la legalidad ya corregidas.
CREATE VIEW v_unicas_detalle AS
SELECT c.*,
       u.n_reimpresiones,
       u.colecciones,
       u.id_mas_nuevo,
       u.marcas_todas,
       u.marca_regulacion AS marca_mas_nueva,
       u.legal_standard   AS legal_standard_efectiva,
       u.primera_aparicion,
       u.ultima_aparicion
FROM v_unicas u
JOIN cartas c ON c.id = u.id;

-- v_etiquetas_resumen: que etiquetas existen y cuantas cartas tiene cada una.
CREATE VIEW v_etiquetas_resumen AS
SELECT d.etiqueta,
       d.categoria,
       d.descripcion,
       d.patron,
       (SELECT COUNT(DISTINCT e.carta_id) FROM carta_etiquetas e WHERE e.etiqueta = d.etiqueta) AS n_cartas
FROM definiciones_etiquetas d;

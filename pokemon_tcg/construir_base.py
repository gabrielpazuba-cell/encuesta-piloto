# -*- coding: utf-8 -*-
"""
CONSTRUCTOR DE LA BASE DE DATOS POKEMON TCG
===========================================

Lee los datos oficiales del repositorio PokemonTCG/pokemon-tcg-data y los
carga en un archivo SQLite listo para consultar.

Uso tipico (desde la carpeta pokemon_tcg):

    python3 construir_base.py

Opciones:
    --datos RUTA     carpeta del repo pokemon-tcg-data ya descargado
    --salida RUTA    archivo .sqlite a generar (por defecto pokemon_tcg.sqlite)
    --anios N        cuantos anios hacia atras incluir (por defecto 3)
    --desde AAAA-MM-DD   fecha exacta de corte (tiene prioridad sobre --anios)
    --todo           incluir TODAS las colecciones desde 1999
"""

import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from etiquetas import ETIQUETAS_TEXTO, ETIQUETAS_ATRIBUTO, REGLAS_GENERICAS  # noqa: E402

REPO_DATOS = "https://github.com/PokemonTCG/pokemon-tcg-data"
RUTAS_CANDIDATAS = [
    "/home/user/pokemontcg/pokemon-tcg-data",
    os.path.join(AQUI, "pokemon-tcg-data"),
    os.path.join(AQUI, "..", "pokemon-tcg-data"),
]

ETAPAS = ["Basic", "Stage 1", "Stage 2", "MEGA", "Restored", "VMAX", "VSTAR",
          "V-UNION", "BREAK", "LEVEL-UP", "LEGEND"]
TIPOS_ENTRENADOR = ["Supporter", "Item", "Stadium", "Pokémon Tool"]


# --------------------------------------------------------------------------
# Utilidades de limpieza de datos
# --------------------------------------------------------------------------
def fecha_iso(f):
    """'2024/11/08' -> '2024-11-08'. Devuelve None si no se entiende."""
    if not f:
        return None
    f = f.split(" ")[0].replace("/", "-")
    return f if re.match(r"^\d{4}-\d{2}-\d{2}$", f) else None


def a_entero(v):
    """Extrae el primer numero de un texto. '190' -> 190, 'None' -> None."""
    if v is None:
        return None
    m = re.search(r"\d+", str(v))
    return int(m.group()) if m else None


def partir_dano(txt):
    """'120+' -> (120, '+') | '20×' -> (20, '×') | '' -> (None, None)"""
    if not txt:
        return None, None
    m = re.match(r"^(\d+)\s*(.*)$", txt.strip())
    if not m:
        return None, txt.strip() or None
    return int(m.group(1)), (m.group(2).strip() or None)


def es_regla_generica(texto, patrones):
    return any(p.search(texto) for p in patrones)


# --------------------------------------------------------------------------
# Obtencion de los datos fuente
# --------------------------------------------------------------------------
def localizar_datos(ruta_pedida):
    """Devuelve la carpeta del repo de datos; la clona si hace falta."""
    candidatas = ([ruta_pedida] if ruta_pedida else []) + RUTAS_CANDIDATAS
    for r in candidatas:
        if r and os.path.isfile(os.path.join(r, "sets", "en.json")):
            return os.path.abspath(r)
    destino = os.path.join(AQUI, "pokemon-tcg-data")
    print(f"No encontre los datos. Clonando {REPO_DATOS} en {destino} ...")
    subprocess.run(["git", "clone", "--depth", "1", REPO_DATOS, destino], check=True)
    return destino


def commit_de(ruta):
    try:
        out = subprocess.run(["git", "-C", ruta, "log", "-1", "--format=%H|%ci|%s"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except Exception:
        return "desconocido"


# --------------------------------------------------------------------------
# Construccion
# --------------------------------------------------------------------------
def construir(ruta_datos, salida, desde):
    if os.path.exists(salida):
        os.remove(salida)

    con = sqlite3.connect(salida)
    con.executescript(open(os.path.join(AQUI, "esquema.sql"), encoding="utf-8").read())

    colecciones = json.load(open(os.path.join(ruta_datos, "sets", "en.json"), encoding="utf-8"))
    elegidas = [s for s in colecciones if (fecha_iso(s.get("releaseDate")) or "0000") >= desde]
    elegidas.sort(key=lambda s: fecha_iso(s.get("releaseDate")) or "")
    print(f"Colecciones en la ventana (desde {desde}): {len(elegidas)} de {len(colecciones)}")

    # --- definiciones de etiquetas ---
    con.executemany(
        "INSERT INTO definiciones_etiquetas (etiqueta, categoria, descripcion, patron) VALUES (?,?,?,?)",
        [(e, c, d, p) for e, c, d, p in ETIQUETAS_TEXTO] +
        [(e, c, d, "[atributo] " + p) for e, c, d, p in ETIQUETAS_ATRIBUTO])

    rx_etiquetas = [(e, re.compile(p, re.IGNORECASE)) for e, _, _, p in ETIQUETAS_TEXTO]
    rx_genericas = [re.compile(p) for p in REGLAS_GENERICAS]

    f_cartas, f_atq, f_hab = [], [], []
    f_tipos, f_subtipos, f_reglas, f_evol, f_dex = [], [], [], [], []
    f_deb, f_res, f_ret, f_atqcoste, f_etq, f_fts = [], [], [], [], [], []
    id_atq = id_hab = 0
    total = 0

    for s in elegidas:
        lanz = fecha_iso(s.get("releaseDate"))
        leg = s.get("legalities") or {}
        con.execute(
            "INSERT INTO colecciones VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (s["id"], s.get("name"), s.get("series"), s.get("printedTotal"), s.get("total"),
             s.get("ptcgoCode"), lanz, fecha_iso(s.get("updatedAt")),
             leg.get("standard", "Desconocida"), leg.get("expanded", "Desconocida"),
             leg.get("unlimited", "Desconocida"),
             (s.get("images") or {}).get("symbol"), (s.get("images") or {}).get("logo")))

        archivo = os.path.join(ruta_datos, "cards", "en", f"{s['id']}.json")
        if not os.path.isfile(archivo):
            print(f"  AVISO: sin archivo de cartas para {s['id']} ({s.get('name')})")
            continue
        cartas = json.load(open(archivo, encoding="utf-8"))
        total += len(cartas)

        for c in cartas:
            cid = c["id"]
            subt = c.get("subtypes") or []
            tipos = c.get("types") or []
            reglas = c.get("rules") or []
            habs = c.get("abilities") or []
            atqs = c.get("attacks") or []
            legc = c.get("legalities") or {}
            imgs = c.get("images") or {}
            supert = c.get("supertype")

            danos = [partir_dano(a.get("damage"))[0] for a in atqs]
            danos = [d for d in danos if d is not None]
            costes = [a.get("convertedEnergyCost") for a in atqs if a.get("convertedEnergyCost") is not None]

            # texto que se usa para buscar y etiquetar
            piezas = [c.get("name") or ""]
            for h in habs:
                piezas += [h.get("name") or "", h.get("text") or ""]
            for a in atqs:
                piezas += [a.get("name") or "", a.get("text") or ""]
            piezas += reglas
            texto_completo = "\n".join(x for x in piezas if x)

            f_cartas.append((
                cid, s["id"], s.get("name"), s.get("series"), lanz,
                c.get("name"), supert, c.get("number"), a_entero(c.get("number")),
                c.get("rarity"), c.get("artist"),
                a_entero(c.get("hp")),
                # OJO: la fuente OMITE el campo cuando el coste de retirada es 0
                # (no existe ningun 0 explicito). Si es un Pokemon y falta, es 0.
                (c.get("convertedRetreatCost")
                 if c.get("convertedRetreatCost") is not None
                 else (0 if supert == "Pokémon" else None)),
                ",".join(tipos) or None, ",".join(subt) or None,
                next((e for e in ETAPAS if e in subt), None),
                c.get("evolvesFrom"), c.get("regulationMark"),
                1 if supert == "Pokémon" else 0,
                1 if supert == "Trainer" else 0,
                1 if supert == "Energy" else 0,
                1 if ("ex" in subt or "EX" in subt) else 0,
                1 if "MEGA" in subt else 0,
                1 if "Tera" in subt else 0,
                1 if "ACE SPEC" in subt else 0,
                next((t for t in TIPOS_ENTRENADOR if t in subt), None),
                len(atqs), len(habs),
                max(danos) if danos else None,
                min(costes) if costes else None,
                legc.get("standard", "Desconocida"),
                legc.get("expanded", "Desconocida"),
                legc.get("unlimited", "Desconocida"),
                "\n".join(reglas) or None, c.get("flavorText"),
                texto_completo, re.sub(r"\s+", " ", texto_completo).strip().lower(),
                imgs.get("small"), imgs.get("large")))

            f_fts.append((cid, c.get("name"), texto_completo))

            for i, t in enumerate(tipos, 1):
                f_tipos.append((cid, i, t))
            for t in set(subt):
                f_subtipos.append((cid, t))
            for i, r in enumerate(reglas, 1):
                f_reglas.append((cid, i, r))
            for n in set(c.get("evolvesTo") or []):
                f_evol.append((cid, n))
            for n in set(c.get("nationalPokedexNumbers") or []):
                f_dex.append((cid, n))
            for w in c.get("weaknesses") or []:
                f_deb.append((cid, w.get("type"), w.get("value")))
            for w in c.get("resistances") or []:
                f_res.append((cid, w.get("type"), w.get("value")))
            for i, e in enumerate(c.get("retreatCost") or [], 1):
                f_ret.append((cid, i, e))

            for i, h in enumerate(habs, 1):
                id_hab += 1
                f_hab.append((id_hab, cid, i, h.get("name"), h.get("type"), h.get("text")))
            for i, a in enumerate(atqs, 1):
                id_atq += 1
                d, suf = partir_dano(a.get("damage"))
                f_atq.append((id_atq, cid, i, a.get("name"), ",".join(a.get("cost") or []) or None,
                              a.get("convertedEnergyCost"), a.get("damage") or None, d, suf,
                              a.get("text")))
                for j, e in enumerate(a.get("cost") or [], 1):
                    f_atqcoste.append((id_atq, j, e))

            # ---- etiquetas por texto, separadas por origen ----
            fuentes = [("ataque", "\n".join(a.get("text") or "" for a in atqs)),
                       ("habilidad", "\n".join(h.get("text") or "" for h in habs)),
                       ("reglas", "\n".join(r for r in reglas
                                            if not es_regla_generica(r, rx_genericas)))]
            vistos = set()
            for origen, txt in fuentes:
                if not txt.strip():
                    continue
                for etq, rx in rx_etiquetas:
                    if rx.search(txt) and (cid, etq, origen) not in vistos:
                        vistos.add((cid, etq, origen))
                        f_etq.append((cid, etq, origen))

    print(f"Cartas leidas: {total}. Escribiendo en la base...")
    ins = con.executemany
    n_col = len(con.execute("PRAGMA table_info(cartas)").fetchall())
    ins("INSERT INTO cartas VALUES (" + ",".join("?" * n_col) + ")", f_cartas)
    ins("INSERT INTO ataques VALUES (?,?,?,?,?,?,?,?,?,?)", f_atq)
    ins("INSERT INTO habilidades VALUES (?,?,?,?,?,?)", f_hab)
    ins("INSERT INTO carta_tipos VALUES (?,?,?)", f_tipos)
    ins("INSERT INTO carta_subtipos VALUES (?,?)", f_subtipos)
    ins("INSERT INTO carta_reglas VALUES (?,?,?)", f_reglas)
    ins("INSERT INTO carta_evoluciona_a VALUES (?,?)", f_evol)
    ins("INSERT INTO carta_pokedex VALUES (?,?)", f_dex)
    ins("INSERT OR IGNORE INTO debilidades VALUES (?,?,?)", f_deb)
    ins("INSERT OR IGNORE INTO resistencias VALUES (?,?,?)", f_res)
    ins("INSERT INTO coste_retirada_detalle VALUES (?,?,?)", f_ret)
    ins("INSERT INTO ataque_coste_detalle VALUES (?,?,?)", f_atqcoste)
    ins("INSERT INTO carta_etiquetas VALUES (?,?,?)", f_etq)
    ins("INSERT INTO busqueda (carta_id, nombre, texto) VALUES (?,?,?)", f_fts)

    # ---- etiquetas calculadas a partir de atributos numericos ----
    for etq, _, _, cond in ETIQUETAS_ATRIBUTO:
        con.execute(
            f"INSERT OR IGNORE INTO carta_etiquetas (carta_id, etiqueta, origen) "
            f"SELECT id, ?, 'atributo' FROM cartas WHERE {cond}", (etq,))

    # ---- metadatos ----
    n_cartas = con.execute("SELECT COUNT(*) FROM cartas").fetchone()[0]
    meta = {
        "fuente_repo": REPO_DATOS,
        "fuente_commit": commit_de(ruta_datos),
        "construida_el": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ventana_desde": desde,
        "n_colecciones": str(len(elegidas)),
        "n_cartas": str(n_cartas),
        "idioma_datos": "ingles (los nombres y textos de las cartas vienen en ingles)",
        "incluye_precios": "no (esta fuente no publica precios de mercado)",
    }
    con.executemany("INSERT INTO metadatos VALUES (?,?)", list(meta.items()))

    con.commit()
    con.execute("ANALYZE")
    con.commit()
    con.execute("VACUUM")
    con.close()
    return meta


def main():
    ap = argparse.ArgumentParser(description="Construye la base de datos Pokemon TCG.")
    ap.add_argument("--datos", help="carpeta del repo pokemon-tcg-data")
    ap.add_argument("--salida", default=os.path.join(AQUI, "pokemon_tcg.sqlite"))
    ap.add_argument("--anios", type=int, default=3)
    ap.add_argument("--desde", help="fecha de corte AAAA-MM-DD")
    ap.add_argument("--todo", action="store_true", help="incluir todas las colecciones")
    a = ap.parse_args()

    if a.todo:
        desde = "1999-01-01"
    elif a.desde:
        desde = a.desde
    else:
        hoy = dt.date.today()
        desde = hoy.replace(year=hoy.year - a.anios).isoformat()

    ruta = localizar_datos(a.datos)
    print(f"Datos fuente: {ruta}")
    meta = construir(ruta, a.salida, desde)
    print("\n--- LISTO ---")
    for k, v in meta.items():
        print(f"  {k}: {v}")
    print(f"  archivo: {a.salida} ({os.path.getsize(a.salida)/1e6:.1f} MB)")


if __name__ == "__main__":
    main()

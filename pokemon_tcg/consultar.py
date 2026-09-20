# -*- coding: utf-8 -*-
"""
CONSULTAS SOBRE LA BASE DE DATOS POKEMON TCG
============================================

Herramienta de linea de comandos para explorar las cartas sin escribir SQL.
Todos los comandos se ejecutan asi (parado en la carpeta pokemon_tcg):

    python3 consultar.py <comando> [opciones]

Comandos disponibles:

    resumen                  que hay dentro de la base
    buscar   "texto"         busca palabras en el texto de las cartas
    carta    "nombre o id"   ficha completa de una carta
    etiquetas                lista las etiquetas y cuantas cartas tiene cada una
    combo    etq1 etq2 ...   cartas que cumplen TODAS esas etiquetas a la vez
    ataques                  ranking de ataques por dano / eficiencia
    habilidades ["texto"]    lista de habilidades
    sql      "SELECT ..."    consulta SQL libre
    exportar                 vuelca todo a archivos CSV (para Excel)

Opciones utiles en casi todos:
    --standard     solo cartas legales hoy en el formato Standard
    --todas        mostrar todas las reimpresiones (por defecto se agrupan)
    --limite N     cuantas filas mostrar (por defecto 30)
    --csv          imprimir en formato CSV en vez de tabla
"""

import argparse
import csv
import os
import sqlite3
import sys
import textwrap

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(AQUI, "pokemon_tcg.sqlite")


# --------------------------------------------------------------------------
# Salida por pantalla
# --------------------------------------------------------------------------
def abrir():
    if not os.path.isfile(BASE):
        sys.exit(f"No existe {BASE}.\nConstruila primero con:  python3 construir_base.py")
    con = sqlite3.connect(BASE)
    con.row_factory = sqlite3.Row
    return con


def recortar(v, n):
    s = "" if v is None else str(v).replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def mostrar(filas, como_csv=False, ancho_max=60):
    """Imprime una lista de filas como tabla alineada (o como CSV)."""
    if not filas:
        print("  (sin resultados)")
        return
    cols = filas[0].keys()
    if como_csv:
        w = csv.writer(sys.stdout)
        w.writerow(cols)
        for f in filas:
            w.writerow([f[c] for c in cols])
        return
    anchos = {c: min(ancho_max, max(len(c), *(len(recortar(f[c], ancho_max)) for f in filas)))
              for c in cols}
    linea = "  ".join(c.upper().ljust(anchos[c]) for c in cols)
    print(linea)
    print("-" * len(linea))
    for f in filas:
        print("  ".join(recortar(f[c], anchos[c]).ljust(anchos[c]) for c in cols))
    print(f"\n({len(filas)} filas)")


def universo(a):
    """Tabla base: por defecto una fila por carta distinta; con --todas, todas."""
    return "v_cartas" if getattr(a, "todas", False) else "v_unicas_detalle"


def filtro_standard(a):
    if not getattr(a, "standard", False):
        return ""
    col = "legal_standard" if getattr(a, "todas", False) else "legal_standard_efectiva"
    return f" AND {col} = 'Legal'"


# --------------------------------------------------------------------------
# Comandos
# --------------------------------------------------------------------------
def cmd_resumen(con, a):
    print("=== DE DONDE SALEN ESTOS DATOS ===")
    for k, v in con.execute("SELECT clave, valor FROM metadatos"):
        print(f"  {k:<18} {v}")
    print("\n=== COLECCIONES INCLUIDAS ===")
    mostrar(con.execute(
        "SELECT fecha_lanzamiento AS fecha, id, nombre, serie, total, "
        "(SELECT COUNT(*) FROM cartas WHERE coleccion_id = colecciones.id) AS cartas "
        "FROM colecciones ORDER BY fecha_lanzamiento").fetchall())
    print("\n=== CUANTAS CARTAS DE CADA TIPO ===")
    mostrar(con.execute("""
        SELECT supertipo,
               COUNT(*)                                  AS impresiones,
               SUM(legal_standard = 'Legal')             AS legales_standard,
               SUM(es_ex)                                AS ex,
               SUM(n_habilidades > 0)                    AS con_habilidad
        FROM cartas GROUP BY supertipo ORDER BY impresiones DESC""").fetchall())
    print("\n=== POR MARCA DE REGULACION (define la rotacion de Standard) ===")
    mostrar(con.execute("""
        SELECT IFNULL(marca_regulacion,'(sin marca)') AS marca, COUNT(*) AS cartas,
               MIN(fecha_lanzamiento) AS desde, MAX(fecha_lanzamiento) AS hasta
        FROM cartas GROUP BY marca_regulacion ORDER BY marca""").fetchall())
    print("\n  Cartas distintas (sin contar reimpresiones):",
          con.execute("SELECT COUNT(*) FROM v_unicas").fetchone()[0])


def cmd_buscar(con, a):
    termino = a.texto
    if not a.crudo and " " in termino and not any(x in termino for x in '"*():'):
        termino = f'"{termino}"'          # frase exacta
    sel = ("u.id, u.nombre, u.supertipo, u.tipos, u.subtipos, u.hp, u.marca_regulacion, "
           "u.legal_standard, u.coleccion_nombre")
    if not a.todas:
        sel += ", u.n_reimpresiones"
    where = ["b.busqueda MATCH ?"]
    par = [termino]
    if a.supertipo:
        where.append("u.supertipo = ?"); par.append(a.supertipo)
    if a.tipo:
        where.append("u.tipos LIKE ?"); par.append(f"%{a.tipo}%")
    sql = (f"SELECT {sel} FROM {universo(a)} u "
           f"JOIN busqueda b ON b.carta_id = u.id "
           f"WHERE {' AND '.join(where)}{filtro_standard(a)} "
           f"ORDER BY rank LIMIT ?")
    par.append(a.limite)
    try:
        mostrar(con.execute(sql, par).fetchall(), a.csv)
    except sqlite3.OperationalError as e:
        sys.exit(f"Error en la busqueda: {e}\n"
                 "Consejo: para buscar una frase exacta, escribila entre comillas.")


def cmd_carta(con, a):
    filas = con.execute(
        "SELECT * FROM cartas WHERE id = ? OR nombre = ? COLLATE NOCASE "
        "ORDER BY fecha_lanzamiento", (a.nombre, a.nombre)).fetchall()
    if not filas:
        filas = con.execute("SELECT * FROM cartas WHERE nombre LIKE ? ORDER BY fecha_lanzamiento "
                            "LIMIT 20", (f"%{a.nombre}%",)).fetchall()
    if not filas:
        sys.exit(f"No encontre ninguna carta que coincida con {a.nombre!r}.")
    vistos = set()
    for c in filas:
        if c["clave_texto"] in vistos and not a.todas:
            continue
        vistos.add(c["clave_texto"])
        print("=" * 78)
        print(f"{c['nombre']}   [{c['id']}]")
        print(f"  {c['supertipo']}"
              + (f" · {c['subtipos']}" if c["subtipos"] else "")
              + (f" · {c['tipos']}" if c["tipos"] else "")
              + (f" · {c['hp']} HP" if c["hp"] else ""))
        print(f"  Coleccion: {c['coleccion_nombre']} ({c['coleccion_id']}) · "
              f"{c['fecha_lanzamiento']} · {c['rareza']}")
        print(f"  Marca de regulacion: {c['marca_regulacion']} · "
              f"Standard: {c['legal_standard']} · Expanded: {c['legal_expanded']}")
        if c["evoluciona_de"]:
            print(f"  Evoluciona de: {c['evoluciona_de']}")
        ev = [r[0] for r in con.execute("SELECT nombre FROM carta_evoluciona_a WHERE carta_id=?",
                                        (c["id"],))]
        if ev:
            print(f"  Evoluciona a: {', '.join(ev)}")
        if c["coste_retirada"] is not None:
            print(f"  Coste de retirada: {c['coste_retirada']}")
        for t, lab in (("debilidades", "Debilidad"), ("resistencias", "Resistencia")):
            r = con.execute(f"SELECT tipo, valor FROM {t} WHERE carta_id=?", (c["id"],)).fetchall()
            if r:
                print(f"  {lab}: " + ", ".join(f"{x['tipo']} {x['valor']}" for x in r))
        for h in con.execute("SELECT * FROM habilidades WHERE carta_id=? ORDER BY orden",
                             (c["id"],)):
            print(f"\n  [{h['tipo']}] {h['nombre']}")
            print(textwrap.fill(h["texto"] or "", 74, initial_indent="      ",
                                subsequent_indent="      "))
        for at in con.execute("SELECT * FROM ataques WHERE carta_id=? ORDER BY orden", (c["id"],)):
            coste = at["coste"] or "-"
            print(f"\n  [Ataque] {at['nombre']}  ({coste})  ->  {at['dano_texto'] or '-'}")
            if at["texto"]:
                print(textwrap.fill(at["texto"], 74, initial_indent="      ",
                                    subsequent_indent="      "))
        reglas = con.execute("SELECT texto FROM carta_reglas WHERE carta_id=? ORDER BY orden",
                             (c["id"],)).fetchall()
        if reglas:
            print("\n  Reglas:")
            for r in reglas:
                print(textwrap.fill(r["texto"], 74, initial_indent="      ",
                                    subsequent_indent="      "))
        etq = [r[0] for r in con.execute(
            "SELECT DISTINCT etiqueta FROM carta_etiquetas WHERE carta_id=? ORDER BY etiqueta",
            (c["id"],))]
        if etq:
            print("\n  Etiquetas: " + ", ".join(etq))
        otras = con.execute("SELECT COUNT(*) FROM cartas WHERE clave_texto=? AND nombre=?",
                            (c["clave_texto"], c["nombre"])).fetchone()[0]
        if otras > 1 and not a.todas:
            print(f"\n  (esta carta tiene {otras} impresiones; usa --todas para verlas todas)")
        print(f"  Imagen: {c['img_grande']}")


def cmd_etiquetas(con, a):
    sql = "SELECT categoria, etiqueta, n_cartas, descripcion FROM v_etiquetas_resumen"
    par = []
    if a.categoria:
        sql += " WHERE categoria = ?"; par.append(a.categoria)
    sql += " ORDER BY categoria, n_cartas DESC"
    mostrar(con.execute(sql, par).fetchall(), a.csv, ancho_max=70)
    if a.patrones:
        print("\n=== PATRON EXACTO QUE SE BUSCO EN EL TEXTO (en ingles) ===")
        for r in con.execute("SELECT etiqueta, patron FROM v_etiquetas_resumen ORDER BY etiqueta"):
            print(f"  {r['etiqueta']:<26} {r['patron']}")


def cmd_combo(con, a):
    etqs = a.etiquetas
    validas = {r[0] for r in con.execute("SELECT etiqueta FROM definiciones_etiquetas")}
    malas = [e for e in etqs if e not in validas]
    if malas:
        sys.exit(f"Etiqueta(s) desconocida(s): {', '.join(malas)}\n"
                 f"Veni la lista con:  python3 consultar.py etiquetas")
    sel = ("u.id, u.nombre, u.supertipo, u.tipos, u.subtipos, u.hp, u.dano_max, "
           "u.marca_regulacion, u.legal_standard, u.coleccion_nombre")
    marcas = ",".join("?" * len(etqs))
    sql = (f"SELECT {sel}, group_concat(DISTINCT e.etiqueta) AS etiquetas_encontradas "
           f"FROM {universo(a)} u JOIN carta_etiquetas e ON e.carta_id = u.id "
           f"WHERE e.etiqueta IN ({marcas}){filtro_standard(a)} "
           f"GROUP BY u.id HAVING COUNT(DISTINCT e.etiqueta) = ? "
           f"ORDER BY u.dano_max DESC NULLS LAST, u.nombre LIMIT ?")
    mostrar(con.execute(sql, etqs + [len(etqs), a.limite]).fetchall(), a.csv)


def cmd_ataques(con, a):
    where, par = ["1=1"], []
    if not a.todas:
        where.append("carta_id IN (SELECT id FROM v_unicas)")
    if a.standard:
        where.append("legal_standard = 'Legal'")
    if a.tipo:
        where.append("tipos LIKE ?"); par.append(f"%{a.tipo}%")
    if a.max_coste is not None:
        where.append("coste_total <= ?"); par.append(a.max_coste)
    if a.min_dano is not None:
        where.append("dano >= ?"); par.append(a.min_dano)
    if a.texto:
        where.append("texto LIKE ?"); par.append(f"%{a.texto}%")
    orden = {"dano": "dano DESC", "eficiencia": "dano_por_energia DESC",
             "coste": "coste_total ASC, dano DESC"}[a.orden]
    sql = (f"SELECT carta, ataque, tipos, coste, coste_total AS coste_n, dano_texto AS dano, "
           f"dano_por_energia AS dano_x_energia, marca_regulacion AS marca, carta_id "
           f"FROM v_ataques WHERE {' AND '.join(where)} "
           f"AND dano IS NOT NULL ORDER BY {orden} LIMIT ?")
    par.append(a.limite)
    mostrar(con.execute(sql, par).fetchall(), a.csv)


def cmd_habilidades(con, a):
    where, par = ["1=1"], []
    if not a.todas:
        where.append("carta_id IN (SELECT id FROM v_unicas)")
    if a.standard:
        where.append("legal_standard = 'Legal'")
    if a.texto:
        where.append("texto LIKE ?"); par.append(f"%{a.texto}%")
    if a.tipo:
        where.append("tipos LIKE ?"); par.append(f"%{a.tipo}%")
    sql = (f"SELECT carta, habilidad, tipos, hp, marca_regulacion AS marca, legal_standard, "
           f"texto, carta_id FROM v_habilidades WHERE {' AND '.join(where)} "
           f"ORDER BY carta LIMIT ?")
    par.append(a.limite)
    mostrar(con.execute(sql, par).fetchall(), a.csv, ancho_max=80)


def cmd_sql(con, a):
    if not a.consulta.strip().lower().startswith(("select", "with", "pragma", "explain")):
        sys.exit("Por seguridad este comando solo acepta consultas de lectura "
                 "(SELECT / WITH / PRAGMA / EXPLAIN).")
    try:
        mostrar(con.execute(a.consulta).fetchall(), a.csv, ancho_max=a.ancho)
    except sqlite3.Error as e:
        sys.exit(f"Error de SQL: {e}")


def cmd_exportar(con, a):
    carpeta = a.carpeta or os.path.join(AQUI, "csv")
    os.makedirs(carpeta, exist_ok=True)
    objetos = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table','view') "
        "AND name NOT LIKE 'busqueda%' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for nombre in objetos:
        filas = con.execute(f"SELECT * FROM {nombre}").fetchall()
        ruta = os.path.join(carpeta, f"{nombre}.csv")
        with open(ruta, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if filas:
                w.writerow(filas[0].keys())
                w.writerows([tuple(f) for f in filas])
        print(f"  {ruta}  ({len(filas)} filas)")
    print(f"\nListo. {len(objetos)} archivos CSV en {carpeta}")


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Consultas sobre la base de datos Pokemon TCG.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Ejemplos:
              python3 consultar.py resumen
              python3 consultar.py buscar "search your deck" --standard
              python3 consultar.py carta "Charizard ex"
              python3 consultar.py etiquetas
              python3 consultar.py combo acelera_energia tiene_habilidad --standard
              python3 consultar.py ataques --standard --max-coste 2 --orden eficiencia
              python3 consultar.py sql "SELECT nombre, hp FROM v_standard ORDER BY hp DESC LIMIT 5"
              python3 consultar.py exportar
        """))
    sub = ap.add_subparsers(dest="cmd", required=True)

    def comunes(p, standard=True, todas=True, limite=True):
        if standard:
            p.add_argument("--standard", action="store_true",
                           help="solo cartas legales hoy en Standard")
        if todas:
            p.add_argument("--todas", action="store_true",
                           help="mostrar cada reimpresion por separado")
        if limite:
            p.add_argument("--limite", type=int, default=30, help="filas a mostrar")
        p.add_argument("--csv", action="store_true", help="salida en formato CSV")

    p = sub.add_parser("resumen", help="que hay dentro de la base")
    p.set_defaults(f=cmd_resumen, csv=False)

    p = sub.add_parser("buscar", help="busca palabras en el texto de las cartas")
    p.add_argument("texto")
    p.add_argument("--tipo", help="tipo de energia, ej: Fire")
    p.add_argument("--supertipo", choices=["Pokémon", "Trainer", "Energy"])
    p.add_argument("--crudo", action="store_true", help="usar la sintaxis FTS5 tal cual")
    comunes(p); p.set_defaults(f=cmd_buscar)

    p = sub.add_parser("carta", help="ficha completa de una carta")
    p.add_argument("nombre"); p.add_argument("--todas", action="store_true")
    p.set_defaults(f=cmd_carta, csv=False)

    p = sub.add_parser("etiquetas", help="lista de etiquetas disponibles")
    p.add_argument("--categoria")
    p.add_argument("--patrones", action="store_true",
                   help="mostrar la expresion regular exacta de cada etiqueta")
    comunes(p, standard=False, todas=False, limite=False); p.set_defaults(f=cmd_etiquetas)

    p = sub.add_parser("combo", help="cartas que cumplen TODAS las etiquetas indicadas")
    p.add_argument("etiquetas", nargs="+")
    comunes(p); p.set_defaults(f=cmd_combo)

    p = sub.add_parser("ataques", help="ranking de ataques")
    p.add_argument("--tipo"); p.add_argument("--texto")
    p.add_argument("--max-coste", type=int); p.add_argument("--min-dano", type=int)
    p.add_argument("--orden", choices=["dano", "eficiencia", "coste"], default="dano")
    comunes(p); p.set_defaults(f=cmd_ataques)

    p = sub.add_parser("habilidades", help="lista de habilidades")
    p.add_argument("texto", nargs="?"); p.add_argument("--tipo")
    comunes(p); p.set_defaults(f=cmd_habilidades)

    p = sub.add_parser("sql", help="consulta SQL libre (solo lectura)")
    p.add_argument("consulta"); p.add_argument("--ancho", type=int, default=60)
    p.add_argument("--csv", action="store_true")
    p.set_defaults(f=cmd_sql)

    p = sub.add_parser("exportar", help="vuelca todo a CSV")
    p.add_argument("--carpeta"); p.set_defaults(f=cmd_exportar, csv=False)

    a = ap.parse_args()
    con = abrir()
    a.f(con, a)


if __name__ == "__main__":
    main()

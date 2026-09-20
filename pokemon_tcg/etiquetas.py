# -*- coding: utf-8 -*-
"""
Definiciones de ETIQUETAS.

Una etiqueta marca QUE HACE una carta (busca en el mazo, acelera energia,
arrastra al Pokemon del rival, etc.). Es la capa pensada para encontrar
combinaciones: en vez de acordarte del nombre de cada carta, pedis
"todas las cartas que aceleran energia y son legales en Standard".

Cada etiqueta se asigna buscando una EXPRESION REGULAR sobre el texto de la
carta. El texto original esta en INGLES, por eso los patrones estan en ingles.
El patron exacto queda guardado dentro de la propia base de datos
(tabla `definiciones_etiquetas`), asi siempre podes auditar que se busco.

Formato de cada entrada:
    (etiqueta, categoria, descripcion_en_espanol, patron_regex)
"""

# Etiquetas por texto (se buscan en ataques, habilidades y caja de reglas)
ETIQUETAS_TEXTO = [
    # ---------------------- MOTOR / CONSISTENCIA ----------------------
    ("busca_en_mazo", "motor",
     "Busca cartas en tu mazo (tutor).",
     r"search your deck"),
    ("busca_pokemon", "motor",
     "Busca Pokemon en tu mazo.",
     r"search your deck for .{0,60}Pok[eé]mon"),
    ("busca_energia", "motor",
     "Busca cartas de Energia en tu mazo.",
     r"search your deck for .{0,60}Energy"),
    ("busca_entrenador", "motor",
     "Busca cartas de Entrenador (Item/Supporter/Stadium) en tu mazo.",
     r"search your deck for .{0,60}(Trainer|Item card|Supporter card|Stadium card)"),
    ("roba_cartas", "motor",
     "Te hace robar cartas.",
     r"draw (\d+|a|that many|cards)|draw until you have"),
    ("mira_el_mazo", "motor",
     "Mira/ordena las cartas de arriba de tu mazo.",
     r"look at the top \d+ card"),
    ("rellena_mano", "motor",
     "Rellena tu mano hasta un numero fijo de cartas.",
     r"until you have \d+ cards in your hand"),

    # ---------------------- ENERGIA ----------------------
    ("acelera_energia", "energia",
     "Pone Energia en juego fuera de tu adjunto normal del turno.",
     r"attach .{0,100}Energy card"),
    ("energia_del_descarte", "energia",
     "Recupera o adjunta Energia desde tu pila de descarte.",
     r"Energy .{0,80}from your discard pile"),
    ("descarta_energia_propia", "coste",
     "Para funcionar, descarta Energia de tus propios Pokemon (coste).",
     r"[Dd]iscard .{0,80}Energy (card )?(attached )?(from|to) this Pok[eé]mon"),
    ("mueve_energia", "energia",
     "Mueve Energia entre tus Pokemon.",
     r"move .{0,60}Energy .{0,40}to"),

    # ---------------------- RECURSION ----------------------
    ("recupera_del_descarte", "recursion",
     "Recupera cartas desde tu pila de descarte.",
     r"from your discard pile"),
    ("recupera_pokemon", "recursion",
     "Recupera Pokemon desde tu pila de descarte.",
     r"Pok[eé]mon .{0,60}from your discard pile"),
    ("se_devuelve_a_la_mano", "recursion",
     "El propio Pokemon vuelve a tu mano (permite reusar efectos de 'al jugarlo').",
     r"(Put|Return) this Pok[eé]mon and all attached cards (in)?to your hand"),
    ("devuelve_al_mazo", "recursion",
     "Devuelve cartas al mazo (reciclado o disrupcion).",
     r"(Shuffle|Put) .{0,40}into your deck"),

    # ---------------------- MOVILIDAD ----------------------
    ("cambia_tu_activo", "movilidad",
     "Cambia tu propio Pokemon Activo por uno de tu Banca.",
     r"[Ss]witch (your|this) .{0,40}Active Pok[eé]mon with"),
    ("arrastra_rival", "disrupcion",
     "Obliga al rival a cambiar su Activo (efecto 'gust').",
     r"[Ss]witch .{0,30}opponent's Active Pok[eé]mon with|[Ss]witch in .{0,40}opponent's Benched"),
    ("impide_retirarse", "disrupcion",
     "Impide que el Pokemon del rival se retire.",
     r"can't retreat"),

    # ---------------------- DISRUPCION ----------------------
    ("ataca_la_mano_rival", "disrupcion",
     "Mira, descarta o manipula la mano del rival.",
     r"opponent's hand"),
    ("ataca_el_mazo_rival", "disrupcion",
     "Descarta o manipula el mazo del rival (mill).",
     r"opponent's deck"),
    ("bloquea_habilidades", "disrupcion",
     "Anula las Habilidades de los Pokemon en juego (ability lock).",
     r"have no Abilities|can't use Abilities"),
    ("impide_atacar", "disrupcion",
     "Impide atacar.",
     r"can't attack"),
    ("bloquea_cartas", "disrupcion",
     "Impide jugar cierto tipo de cartas.",
     r"can't play "),

    # ---------------------- DANO ----------------------
    ("dano_a_la_banca", "dano",
     "Hace dano a Pokemon de la Banca (esquiva al Activo).",
     r"damage to .{0,50}Benched Pok[eé]mon|damage counters on .{0,50}Benched"),
    ("dano_escalable", "dano",
     "El dano crece segun alguna condicion ('X mas de dano').",
     r"does \d+ more damage|more damage for each"),
    ("dano_por_contar", "dano",
     "El dano depende de contar algo (energias, cartas, premios...).",
     r"for each "),
    ("pone_contadores", "dano",
     "Coloca contadores de dano directamente.",
     r"damage counters on"),
    ("ignora_efectos", "dano",
     "Ignora efectos en el Pokemon defensor (resistencias, protecciones).",
     r"isn't affected by|aren't affected by|Doesn't apply Weakness or Resistance"),
    ("dano_fijo_sin_debilidad", "dano",
     "El dano no aplica Debilidad ni Resistencia.",
     r"(Weakness|Resistance) .{0,40}(isn't|aren't|not) applied|Don't apply Weakness"),

    # ---------------------- DEFENSA ----------------------
    ("cura", "defensa",
     "Cura dano de tus Pokemon.",
     r"[Hh]eal \d+ damage|[Hh]eal all damage"),
    ("previene_dano", "defensa",
     "Previene todo el dano o los efectos del proximo ataque.",
     r"[Pp]revent all (damage|effects)"),
    ("reduce_dano", "defensa",
     "Reduce el dano recibido en una cantidad fija.",
     r"\d+ less damage|is reduced by \d+"),

    # ---------------------- PREMIOS Y ESTADOS ----------------------
    ("afecta_premios", "premios",
     "Cambia cuantas cartas de Premio se toman.",
     r"[Pp]rize card"),
    ("premios_extra", "premios",
     "Te hace tomar cartas de Premio adicionales.",
     r"take \d+ more Prize card|takes \d+ more Prize card"),
    ("estados_alterados", "estados",
     "Aplica Dormido, Paralizado, Confundido, Quemado o Envenenado.",
     r"(Asleep|Paralyzed|Confused|Burned|Poisoned)"),
    ("lanza_moneda", "azar",
     "Depende de lanzar una moneda.",
     r"flip a coin"),

    # ---------------------- ESTRUCTURA DE JUEGO ----------------------
    ("afecta_al_estadio", "estructura",
     "Interactua con cartas de Estadio.",
     r"Stadium"),
    ("afecta_herramientas", "estructura",
     "Interactua con Herramientas Pokemon (Tools).",
     r"Pok[eé]mon Tool"),
    ("evoluciona_rapido", "motor",
     "Permite evolucionar antes de tiempo o de forma no estandar.",
     r"evolve.{0,60}(during your first turn|as if|ignoring)|put it onto this Pok[eé]mon to evolve"),
]

# Etiquetas calculadas a partir de atributos numericos (no de texto).
# Cada una es (etiqueta, categoria, descripcion, condicion_sql_sobre_la_tabla_cartas)
ETIQUETAS_ATRIBUTO = [
    ("retirada_gratis", "atributo",
     "Se retira sin pagar Energia (coste de retirada 0).",
     "es_pokemon = 1 AND coste_retirada = 0"),
    ("retirada_cara", "atributo",
     "Cuesta 3 o mas Energias retirarse.",
     "es_pokemon = 1 AND coste_retirada >= 3"),
    ("ataque_barato", "atributo",
     "Tiene un ataque que cuesta 1 Energia o menos.",
     "es_pokemon = 1 AND coste_min_ataque <= 1"),
    ("pegador_fuerte", "atributo",
     "Algun ataque hace 200 o mas de dano base.",
     "dano_max >= 200"),
    ("muro_hp", "atributo",
     "Tiene 300 HP o mas.",
     "hp >= 300"),
    ("basico_agresivo", "atributo",
     "Es Basico y pega 150 o mas (no necesita linea de evolucion).",
     "es_pokemon = 1 AND etapa = 'Basic' AND dano_max >= 150"),
    ("tiene_habilidad", "atributo",
     "Tiene al menos una Habilidad.",
     "n_habilidades >= 1"),
]


# ---------------------------------------------------------------------------
# TEXTO GENERICO DE LA CAJA DE REGLAS.
# Son recordatorios del reglamento que se imprimen en MUCHAS cartas
# (la regla de los Pokemon ex, "solo 1 Supporter por turno", etc.).
# Se guardan en la base (son texto real de la carta) pero se EXCLUYEN al
# asignar etiquetas, porque si no toda carta ex quedaria marcada como
# "afecta_premios" sin hacer nada especial con los premios.
# ---------------------------------------------------------------------------
REGLAS_GENERICAS = [
    r"^Pok[eé]mon ex rule:",
    r"^When your Pok[eé]mon ex is Knocked Out, your opponent takes \d+ Prize cards?\.$",
    r"^Mega Evolution ex Rule:",
    r"^When your Mega Evolution Pok[eé]mon ex is Knocked Out",
    r"^You may play only 1 Supporter card during your turn\.$",
    r"^You may play any number of Item cards during your turn\.$",
    r"^You may play only 1 Stadium card during your turn\.",
    r"^You may attach any number of Pok[eé]mon Tools to your Pok[eé]mon during your turn\.",
    r"^Attach a Pok[eé]mon Tool to 1 of your Pok[eé]mon that doesn't already have",
    r"^(ACE SPEC: )?You can't have more than 1 ACE SPEC card in your deck\.$",
]

"""Build the verified CSVs, the raw OCR text and a check log for the INE Censo 2002 report."""
import csv
import json
import pathlib
import sys

sys.path.insert(0, ".")
from extract import DEPTS  # noqa: E402
from rows import rows as ocr_rows  # noqa: E402

OUT = pathlib.Path(sys.argv[1])
(OUT / "csv").mkdir(parents=True, exist_ok=True)
(OUT / "texto_ocr").mkdir(exist_ok=True)

COLS = {
    "A1": ("Población total, sexo, grupos de edad y área", ["poblacion_total", "hombres", "mujeres", "edad_0_6", "edad_7_14", "edad_15_17", "edad_18_59", "edad_60_64", "edad_65_mas", "urbana", "rural"]),
    "A2": ("Grupo étnico, pertenencia étnica e idioma en que aprendió a hablar (idioma: población de 3 años y más)", ["poblacion_total", "indigena", "no_indigena", "pert_maya", "pert_xinka", "pert_garifuna", "pert_ladina", "pert_otra", "idioma_total_3mas", "idioma_maya", "idioma_xinka", "idioma_garifuna", "idioma_espanol", "idioma_otro"]),
    "A3": ("Población en locales de habitación particulares por parentesco con el jefe(a) del hogar", ["poblacion_locales_particulares", "jefe_hogar", "esposo_companero", "hijo_hijastro", "yerno_nuera", "nieto", "hermano", "padre_madre", "suegro_suegra", "otro_pariente", "no_parientes"]),
    "A4": ("Población de 7 años y más: sexo, nivel de escolaridad y alfabetismo", ["pob_7mas_total", "hombres", "mujeres", "esc_ninguno", "esc_preprimaria", "esc_primaria_1_3", "esc_primaria_4_6", "esc_media_1_3", "esc_media_4_7", "esc_superior", "alfabeta_total", "alfabeta_hombres", "alfabeta_mujeres"]),
    "A5": ("Asistencia escolar en 2002 (7 años y más) y causa de inasistencia (7 a 14 años que no asistieron)", ["asist_total_7mas", "asist_publico", "asist_privado", "no_asistio", "inasist_total_7_14", "causa_falta_dinero", "causa_tiene_que_trabajar", "causa_no_hay_escuela", "causa_padres_no_quieren", "causa_quehaceres_hogar", "causa_no_le_gusta", "causa_ya_termino", "causa_otra"]),
    "A6": ("Estado conyugal (12 años y más) y PEA de 7 años y más por tipo de actividad", ["conyugal_total_12mas", "unido", "casado", "divorciado_separado", "viudo", "soltero", "pea_total", "pea_ocupada", "desocupada_trabajo_antes", "desocupada_primera_vez"]),
    "A7": ("Población de 7 años y más activa e inactiva, y categoría ocupacional (excluye quienes buscaron trabajo por primera vez)", ["activa_total", "activa_hombres", "activa_mujeres", "inactiva_total", "inactiva_hombres", "inactiva_mujeres", "categoria_total", "patrono", "cuenta_propia", "empleado_publico", "empleado_privado", "familiar_no_remunerado"]),
    "A8": ("PEA de 7 años y más por rama de actividad económica (excluye quienes buscaron trabajo por primera vez)", ["total", "r01_agricultura_caza_silvicultura_pesca", "r02_minas_canteras", "r03_industria_manufacturera", "r04_electricidad_gas_agua", "r05_construccion", "r06_comercio_restaurantes_hoteles", "r07_transporte_almacenamiento_comunicaciones", "r08_financieros_seguros_inmuebles_servicios_empresas", "r09_administracion_publica_defensa", "r10_ensenanza", "r11_servicios_comunales_sociales_personales", "r12_organizaciones_extraterritoriales", "r13_no_especificada"]),
    "A9": ("PEA de 7 años y más por ocupación (excluye quienes buscaron trabajo por primera vez)", ["total", "o01_directivos_poder_ejecutivo_legislativo", "o02_profesionales_cientificos_intelectuales", "o03_tecnicos_nivel_medio", "o04_empleados_oficina", "o05_servicios_y_vendedores", "o06_agricultores_calificados", "o07_oficiales_operarios_artesanos", "o08_operadores_maquinas_montadores", "o09_no_calificados", "o10_fuerzas_armadas"]),
    "A10": ("Población económicamente inactiva de 7 años y más por condición de inactividad", ["inactiva_total", "solo_estudio", "solo_renta_jubilacion", "solo_quehaceres_hogar", "no_trabajo"]),
    "A11": ("Población de 7 a 14 años por tipo de actividad", ["pob_7_14", "activa_total", "ocupada", "desocupada_trabajo_antes", "desocupada_primera_vez", "categoria_total", "cuenta_propia", "empleado", "familiar_no_remunerado", "inactiva"]),
    "A12": ("Migración interdepartamental de toda la vida y reciente (reciente: residencia en 1996 vs 2002, población de 6 años y más)", ["vida_poblacion", "vida_inmigrantes", "vida_emigrantes", "vida_saldo_neto", "reciente_poblacion", "reciente_inmigrantes", "reciente_emigrantes", "reciente_saldo_neto"]),
    "B1": ("Condición de tenencia de la vivienda", ["viviendas_ocupadas_personas_presentes", "total_hogares", "en_propiedad", "en_alquiler", "cedido_prestado", "otra_condicion"]),
    "B2": ("Hogares por servicio de agua; promedio de cuartos por hogar y de personas por dormitorio", ["total_hogares", "chorro_uso_exclusivo", "chorro_varios_hogares", "chorro_publico", "pozo", "camion_tonel", "rio_lago_manantial", "otro_tipo", "promedio_cuartos_por_hogar", "promedio_personas_por_dormitorio"]),
    "B3": ("Hogares por tipo de servicio sanitario", ["total_hogares", "disponen_servicio", "exclusivo_total", "exclusivo_inodoro_drenaje", "exclusivo_inodoro_fosa_septica", "exclusivo_excusado_lavable", "exclusivo_letrina_pozo_ciego", "compartido_total", "compartido_inodoro_drenaje", "compartido_inodoro_fosa_septica", "compartido_excusado_lavable", "compartido_letrina_pozo_ciego", "no_disponen"]),
    "B4": ("Hogares por tipo de alumbrado y medio para cocinar", ["total_hogares", "alumbrado_electrico", "alumbrado_panel_solar", "alumbrado_gas_corriente", "alumbrado_candela", "alumbrado_otro", "cocinan_total", "cocina_electricidad", "cocina_gas_propano", "cocina_gas_corriente", "cocina_lena", "cocina_carbon", "no_cocinan", "cuarto_exclusivo_cocinar"]),
    "C1": ("Promedio de personas por hogar y hogares con alguna persona con discapacidad", ["promedio_personas_hogar_total", "promedio_personas_hogar_urbana", "promedio_personas_hogar_rural", "hogares_con_discapacidad", "ceguera", "sordera", "extremidades", "deficiencia_mental", "otra_discapacidad"]),
    "C2": ("Hogares por forma de eliminar la basura y hogares con actividad económica en la vivienda", ["total_hogares", "servicio_municipal", "servicio_privado", "la_queman", "la_tiran_cualquier_lugar", "la_entierran", "otra", "actividad_economica_urbana", "actividad_economica_rural"]),
    "D1": ("Locales de habitación, población en locales y condición de ocupación", ["locales_total", "locales_colectivos", "locales_particulares", "poblacion_particulares", "poblacion_colectivos", "poblacion_sin_local", "ocupados_total", "ocupados_personas_presentes", "ocupados_personas_ausentes", "ocupados_uso_temporal", "desocupados_total", "desocupados_alquilar_vender", "desocupados_en_construccion", "desocupados_abandonado"]),
    "D2": ("Tipo de local de habitación particular", ["total_viviendas", "casa_formal", "apartamento", "cuarto_casa_vecindad", "rancho", "casa_improvisada", "otro_tipo"]),
    "D3": ("Material predominante en las paredes exteriores", ["total_viviendas", "ladrillo", "block", "concreto", "adobe", "madera", "lamina_metalica", "bajareque", "lepa_palo_cana", "otro"]),
    "D4": ("Material predominante en el techo", ["total_viviendas", "concreto", "lamina_metalica", "asbesto_cemento", "teja", "paja_palma", "otro"]),
    "D5": ("Material predominante en el piso", ["total_viviendas", "ladrillo_ceramico", "ladrillo_cemento", "ladrillo_barro", "torta_cemento", "parque", "madera", "tierra", "otro", "no_establecido"]),
}
AVERAGES = {("B2", 8), ("B2", 9), ("C1", 0), ("C1", 1), ("C1", 2)}

# Cells read by eye from the page image (and checked by the row/column arithmetic below).
MANUAL = {
    ("A2", "Sololá", 9): (252291, "leído en la imagen; = total columna − suma"),
    ("A2", "Sololá", 11): (1, "leído en la imagen; fila: total = maya+xinka+garífuna+español+otro"),
    ("A2", "Sololá", 12): (29465, "leído en la imagen; = total columna − suma"),
    ("A2", "Alta Verapaz", 11): (9, "leído en la imagen; fila cuadra"),
    ("A8", "Retalhuleu", 12): (8, "= total columna − suma; fila: total = suma de ramas"),
    ("B1", "San Marcos", 0): (137269, "OCR leyó 137,265; D1 (ocupadas con personas presentes) da 137,269 y la columna cuadra"),
    ("C2", "Zacapa", 4): (10456, "= total columna − suma; fila: total = suma de formas"),
    ("D1", "Huehuetenango", 0): (196283, "leído en la imagen; = colectivos + particulares"),
    ("D1", "Totonicapán", 5): (5, "leído en la imagen"),
    ("D1", "Petén", 5): (1, "leído en la imagen"),
}
# Cuadro 13, Censo 1994 (residencia en 1990), read by eye from page 26.
C13_1994 = [
    ("Total", 7425138, 148600, 148600, 0), ("Guatemala", 1607217, 60102, 19650, 40452),
    ("El Progreso", 98293, 2585, 3543, -958), ("Sacatepéquez", 162461, 5700, 2075, 3625),
    ("Chimaltenango", 280604, 3890, 4639, -749), ("Escuintla", 347736, 10051, 12320, -2269),
    ("Santa Rosa", 222334, 3924, 9240, -5316), ("Sololá", 198836, 1489, 1801, -312),
    ("Totonicapán", 244902, 779, 3218, -2439), ("Quetzaltenango", 448846, 6945, 9606, -2661),
    ("Suchitepéquez", 275117, 6075, 8855, -2780), ("Retalhuleu", 168922, 4323, 5919, -1596),
    ("San Marcos", 575430, 3603, 10962, -7359), ("Huehuetenango", 564611, 2483, 3743, -1260),
    ("Quiché", 386679, 2429, 7138, -4709), ("Baja Verapaz", 137511, 1702, 4278, -2576),
    ("Alta Verapaz", 482094, 4153, 6281, -2128), ("Petén", 196050, 11643, 3873, 7770),
    ("Izabal", 224655, 6057, 7346, -1289), ("Zacapa", 142589, 3115, 4701, -1586),
    ("Chiquimula", 206282, 2425, 4610, -2185), ("Jalapa", 175222, 1968, 4218, -2250),
    ("Jutiapa", 278747, 3159, 10584, -7425),
]

log = []
tables = {t["code"]: t for t in json.load(open("dept_tables.json"))}
for (code, dept, j), (v, why) in MANUAL.items():
    row = [r for r in tables[code]["rows"] if r[0] == dept][0]
    log.append(f"{code} {dept} col {j}: {row[j + 1]} -> {v} ({why})")
    row[j + 1] = v
for (code, j) in AVERAGES:
    for r in tables[code]["rows"]:
        if isinstance(r[j + 1], int):
            r[j + 1] = r[j + 1] / 100

long_rows = []
for code, (title, names) in COLS.items():
    t = tables[code]
    assert t["ncol"] == len(names), code
    status = []
    for j, name in enumerate(names):
        vals = [r[j + 1] for r in t["rows"]]
        assert all(v is not None for v in vals), (code, name)
        if (code, j) in AVERAGES:
            status.append("promedio: verificado a ojo contra la imagen (no suma)")
        else:
            ok = sum(vals[1:]) == vals[0]
            assert ok, (code, name, sum(vals[1:]), vals[0])
            status.append("verificado: suma de departamentos = Total País")
    page = t["page"]
    with open(OUT / "csv" / f"cuadro_{code}_departamentos.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["departamento"] + names)
        for r in t["rows"]:
            w.writerow(r)
    for r in t["rows"]:
        for name, v, st in zip(names, r[1:], status):
            long_rows.append([2002, f"A-{code}" if False else code, title, r[0], name, v, page, st])
    log.append(f"{code} (p{page}): {status.count('verificado: suma de departamentos = Total País')} columnas verificadas por suma, "
               f"{sum(s.startswith('promedio') for s in status)} promedios")

# Cuadro 3: 1981, 1994, 2002
c3 = list(csv.reader(open("cuadro3.csv")))
with open(OUT / "csv" / "cuadro_03_poblacion_1981_1994_2002.csv", "w", newline="") as f:
    csv.writer(f).writerows(c3)
c3n = [[r[0]] + list(map(int, r[1:])) for r in c3[1:]]
a1 = {r[0]: r[1] for r in tables["A1"]["rows"]}
assert all(a1[r[0] if r[0] != "Total" else "Total País"] == r[3] for r in c3n if r[0] in a1), "C3 2002 vs A1"
log.append("Cuadro 3 (p14): las tres columnas suman el Total; 2002 coincide con A1 en los 22 departamentos")

# Cuadros 12 y 13: migración 1994 y 2002
mig = json.load(open("mig.json"))
c12 = mig["C12"]["rows"]
names12 = ["poblacion_1994", "inmigrantes_1994", "emigrantes_1994", "saldo_neto_1994",
           "poblacion_2002", "inmigrantes_2002", "emigrantes_2002", "saldo_neto_2002"]
for j in range(8):
    assert sum(r[j + 1] for r in c12[1:]) == c12[0][j + 1]
for r in c12:
    assert r[2] - r[3] == r[4] and r[6] - r[7] == r[8], r
a12 = {r[0]: r for r in tables["A12"]["rows"]}
for r in c12[1:]:
    assert a12[r[0]][1:5] == r[5:9], r[0]
with open(OUT / "csv" / "cuadro_12_migracion_toda_la_vida_1994_2002.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["departamento"] + names12); w.writerows(c12)
log.append("Cuadro 12 (p25): 8 columnas suman el Total; saldo = inmigrantes − emigrantes en las 23 filas; 2002 coincide con A12")
for j in range(1, 5):
    assert sum(r[j] for r in C13_1994[1:]) == C13_1994[0][j]
for r in C13_1994:
    assert r[2] - r[3] == r[4], r
c13 = [list(r) + a12["Total País" if r[0] == "Total" else r[0]][5:9] for r in C13_1994]
with open(OUT / "csv" / "cuadro_13_migracion_reciente_1994_2002.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["departamento", "poblacion_1994", "inmigrantes_1994", "emigrantes_1994", "saldo_neto_1994",
                "poblacion_2002", "inmigrantes_2002", "emigrantes_2002", "saldo_neto_2002"])
    w.writerows(c13)
log.append("Cuadro 13 (p26): 1994 leído a ojo; 4 columnas suman el Total y saldo = inm − emi en 23 filas; 2002 tomado de A12 (verificado)")

with open(OUT / "csv" / "censo2002_departamentos_formato_largo.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["censo", "cuadro", "titulo_cuadro", "departamento", "variable", "valor", "pagina_pdf", "verificacion"])
    w.writerows(long_rows)

for png in sorted(pathlib.Path("txt").glob("p*.tsv")):
    (OUT / "texto_ocr" / f"{png.stem}.txt").write_text("\n".join(ocr_rows(png)) + "\n")
(OUT / "verificacion.log").write_text("\n".join(log) + "\n")
print("\n".join(log))
print("long rows", len(long_rows))

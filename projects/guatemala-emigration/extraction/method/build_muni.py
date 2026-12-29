"""Write the municipal CSVs (INE Censo 2002 annex tables, except A12) with a status for every cell.

Inputs: muni_verified.json (OCR + sum verification), muni_a1.json (amendment A1 result for failing columns),
the department CSVs (column names). usage: build_muni.py <data/ine2002 dir> [verified.json a1.json]
(with recovered rows: muni_verified_r.json muni_a1_r.json from merge_rows.py). An A1 entry for a cell
overrides the column status: it is how a recovered row's cells, and a re-read derived cell, are written.
"""
import csv
import json
import sys

out_dir = sys.argv[1]
ver = json.load(open(sys.argv[2] if len(sys.argv) > 2 else "muni_verified.json"))
a1 = json.load(open(sys.argv[3] if len(sys.argv) > 3 else "muni_a1.json"))

long_rows, doubtful, counts = [], [], {}
for code in sorted(ver, key=lambda c: (c[0], int(c[1:]))):
    if code == "A12":
        continue  # migration between municipalities: not extracted yet
    header = next(csv.reader(open(f"{out_dir}/cuadro_{code}_departamentos.csv")))
    names = header[1:]
    t = ver[code]
    wide = []
    for b in t["blocks"]:
        for i, label in enumerate(b["labels"]):
            row = {"departamento": b["dept"], "municipio_ocr": label, "fila": i}
            for j, s in enumerate(b["colstat"]):
                v = b["cells"][i][j]
                how = b["status"][i][j]
                readers = ""
                key = f"{code}|{b['dept']}|{i}|{j}"
                if s == "verificado" and key not in a1:
                    st = "verificado: suma de municipios = departamento" + (f" ({how})" if how else "")
                elif s == "promedio":
                    st = "promedio: no verificable por suma"
                else:
                    r = a1[key]
                    v, readers = r["value"], r["readers"]
                    st = ({"verificado A1": "verificado A1: dos lectores + suma",
                           "verificado A4": "verificado A4: identidad de fila + suma de columna"}
                          .get(r["status"], "dudoso: sin valor aceptado")) + (f" ({r['nota']})" if r.get("nota") else "")
                    if r["status"] == "verificado A4":
                        readers = "A4 (lecturas: " + ", ".join(map(str, r.get("lecturas_A4", []))) + ")"
                    if r["status"] not in ("verificado A1", "verificado A4"):
                        doubtful.append({"cuadro": code, "departamento": b["dept"], "municipio_ocr": label,
                                         "fila": i, "variable": names[j], "pagina_pdf": b["pages"][i],
                                         "vision": r["V"], "qwen4": r["Q"], "ojo": r["E"],
                                         **{f: r[f] for f in ("relectura_ciega", "hugo", "hugo_2", "V_inclinacion", "Q_inclinacion", "ojo_ciego_inclinacion") if f in r}})
                counts[st.split(":")[0]] = counts.get(st.split(":")[0], 0) + 1
                row[names[j]] = "" if v is None else v
                long_rows.append({"cuadro": code, "departamento": b["dept"], "municipio_ocr": label, "fila": i,
                                  "variable": names[j], "valor": "" if v is None else v,
                                  "pagina_pdf": b["pages"][i], "estado": st, "lectores": readers})
            wide.append(row)
    with open(f"{out_dir}/cuadro_{code}_municipios.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["departamento", "municipio_ocr", "fila"] + names)
        w.writeheader()
        w.writerows(wide)

with open(f"{out_dir}/censo2002_municipios_formato_largo.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(long_rows[0]))
    w.writeheader()
    w.writerows(long_rows)
with open(f"{out_dir}/municipios_celdas_dudosas.jsonl", "w") as f:
    for d in doubtful:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")
print("cells", len(long_rows), counts, "doubtful", len(doubtful))

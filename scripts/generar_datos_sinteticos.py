"""
Genera los datos sintéticos del proyecto (se ejecuta una sola vez).

Salidas:
  - data/notas.csv        -> dataset inicial (con errores a propósito para practicar limpieza)
  - sql/estudiantes.sql   -> script SQL con la tabla `estudiantes` y sus registros

Uso:
  python scripts/generar_datos_sinteticos.py
"""
from pathlib import Path
import random

import numpy as np
import pandas as pd

SEMILLA = 42
random.seed(SEMILLA)
rng = np.random.default_rng(SEMILLA)

RAIZ = Path(__file__).resolve().parents[1]
(RAIZ / "data").mkdir(exist_ok=True)
(RAIZ / "sql").mkdir(exist_ok=True)

# ---------------------------------------------------------------- estudiantes
NOMBRES_F = ["Ana", "María", "Lucía", "Valeria", "Camila", "Sofía", "Daniela",
             "Fernanda", "Alejandra", "Ximena", "Andrea", "Gabriela", "Milagros", "Rosa"]
NOMBRES_M = ["Luis", "José", "Carlos", "Diego", "Jorge", "Miguel", "Renzo", "Bruno",
             "Mateo", "Sebastián", "Piero", "Rodrigo", "Kevin", "Fabricio"]
APELLIDOS = ["Quispe", "Mamani", "Flores", "Huamán", "Rodríguez", "Gutiérrez",
             "Condori", "Chávez", "Torres", "Ramos", "Vargas", "Salas", "Paredes",
             "Delgado", "Zúñiga", "Cáceres", "Medina", "Valdivia", "Linares", "Rivera"]
DISTRITOS = ["Cercado", "Cayma", "Yanahuara", "Cerro Colorado", "Paucarpata",
             "Socabaya", "J. L. Bustamante y Rivero", "Miraflores"]
SECCIONES = ["A", "B", "C", "D"]
N_ESTUDIANTES = 120

estudiantes = []
for i in range(1, N_ESTUDIANTES + 1):
    sexo = random.choice(["F", "M"])
    estudiantes.append({
        "id_estudiante": i,
        "nombres": random.choice(NOMBRES_F if sexo == "F" else NOMBRES_M),
        "apellidos": f"{random.choice(APELLIDOS)} {random.choice(APELLIDOS)}",
        "sexo": sexo,
        "seccion": SECCIONES[(i - 1) % 4],
        "distrito": random.choice(DISTRITOS),
        "anio_ingreso": random.choice([2022, 2023, 2024]),
    })
df_est = pd.DataFrame(estudiantes)

# ---------------------------------------------------------------- notas
CURSOS = {  # curso: (media base, desviación)
    "Matemática": (12.5, 3.2),
    "Comunicación": (14.0, 2.6),
    "Ciencia y Tecnología": (13.2, 2.9),
    "Inglés": (13.6, 3.0),
    "Historia": (14.3, 2.4),
}
EFECTO_SECCION = {"A": 0.8, "B": 0.0, "C": -0.4, "D": -1.0}
EFECTO_BIMESTRE = {1: -0.6, 2: 0.0, 3: 0.3, 4: 0.7}  # mejora a lo largo del año

filas = []
for _, est in df_est.iterrows():
    habilidad = rng.normal(0, 1.5)  # rendimiento propio de cada alumno
    for curso, (media, desv) in CURSOS.items():
        for bim in range(1, 5):
            nota = media + EFECTO_SECCION[est.seccion] + EFECTO_BIMESTRE[bim] \
                   + habilidad + rng.normal(0, desv * 0.6)
            filas.append({
                "id_estudiante": int(est.id_estudiante),
                "curso": curso,
                "bimestre": bim,
                "nota": int(np.clip(round(nota), 0, 20)),
            })
df_notas = pd.DataFrame(filas)

# ---------------------------------------------------------------- "ensuciar" el dataset
# Se introducen errores típicos de un registro real para practicar la limpieza.
df_notas["nota"] = df_notas["nota"].astype(object)

idx = rng.choice(df_notas.index, 25, replace=False)          # notas vacías
df_notas.loc[idx, "nota"] = np.nan

idx = rng.choice(df_notas.index, 6, replace=False)           # notas fuera de rango (0-20)
df_notas.loc[idx, "nota"] = rng.choice([25, 32, -1, 99], 6)

idx = rng.choice(df_notas.index, 8, replace=False)           # texto en lugar de número
df_notas.loc[idx, "nota"] = rng.choice(["AD", "s/n", "--"], 8)

idx = rng.choice(df_notas.index, 40, replace=False)          # nombres de curso inconsistentes
variantes = {"Matemática": [" matematica", "MATEMÁTICA"], "Inglés": ["ingles ", "INGLES"],
             "Comunicación": ["comunicacion"], "Historia": ["historia "],
             "Ciencia y Tecnología": ["Ciencia y tecnologia"]}
for i in idx:
    df_notas.loc[i, "curso"] = random.choice(variantes[df_notas.loc[i, "curso"]])

duplicados = df_notas.sample(15, random_state=SEMILLA)       # filas duplicadas
df_notas = pd.concat([df_notas, duplicados]).sample(frac=1, random_state=SEMILLA)

df_notas.to_csv(RAIZ / "data" / "notas.csv", index=False, encoding="utf-8")

# ---------------------------------------------------------------- script SQL
def q(v):
    return "'" + str(v).replace("'", "''") + "'"

lineas = [
    "-- Base de datos: estudiantes (SQLite)",
    "-- Proyecto: Análisis de notas de estudiantes",
    "",
    "DROP TABLE IF EXISTS estudiantes;",
    "",
    "CREATE TABLE estudiantes (",
    "    id_estudiante INTEGER PRIMARY KEY,",
    "    nombres       TEXT    NOT NULL,",
    "    apellidos     TEXT    NOT NULL,",
    "    sexo          TEXT    CHECK (sexo IN ('F', 'M')),",
    "    seccion       TEXT    NOT NULL,",
    "    distrito      TEXT    NOT NULL,",
    "    anio_ingreso  INTEGER",
    ");",
    "",
    "INSERT INTO estudiantes (id_estudiante, nombres, apellidos, sexo, seccion, distrito, anio_ingreso) VALUES",
]
valores = [
    f"    ({e.id_estudiante}, {q(e.nombres)}, {q(e.apellidos)}, {q(e.sexo)}, "
    f"{q(e.seccion)}, {q(e.distrito)}, {e.anio_ingreso})"
    for e in df_est.itertuples()
]
lineas.append(",\n".join(valores) + ";")
(RAIZ / "sql" / "estudiantes.sql").write_text("\n".join(lineas) + "\n", encoding="utf-8")

print(f"notas.csv: {len(df_notas)} filas | estudiantes.sql: {len(df_est)} registros")

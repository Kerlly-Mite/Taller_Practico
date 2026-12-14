"""Cálculo de métricas de Campus360. Datos de origen: carpeta data/ (sin modificar)."""
from pathlib import Path
import pandas as pd

D = Path(__file__).parent / "data"
BASE, PRESUPUESTO, INV0 = 100, 12000, 34
CRITICIDAD = {"AUT": "Alta", "MAT": "Alta", "CAL": "Alta", "ASI": "Media", "REP": "Media"}
MINIMO = {"Alta": 0.80, "Media": 0.75}
MODULOS = list(CRITICIDAD)


def bajo(v, g, y):  # menor es mejor
    return "Verde" if v <= g else "Amarillo" if v <= y else "Rojo"


def alto(v, g, y):  # mayor es mejor
    return "Verde" if v >= g else "Amarillo" if v >= y else "Rojo"


def cargar():
    return tuple(pd.read_csv(D / f"{n}.csv") for n in ("producto", "proceso", "proyecto"))


def producto(df):
    d = df.copy()
    d["criticidad"] = d.modulo.map(CRITICIDAD)
    d["minimo"] = d.criticidad.map(MINIMO)
    d["kloc"] = d.LOC / 1000
    d["densidad"] = d.abiertos / d.kloc
    d["cobertura"] = d.cubiertas / d.evaluables
    d["pct_criticos"] = (d.criticos / d.abiertos.where(d.abiertos > 0) * 100)  # NaN = No aplica
    d["est_densidad"] = d.densidad.apply(lambda v: bajo(v, 3, 5))
    d["est_cc"] = d.cc_max.apply(lambda v: bajo(v, 15, 25))
    d["cumple_cobertura"] = d.cobertura >= d.minimo
    d["cero_criticos"] = d.criticos == 0
    return d


def globales(df):
    g = df.groupby("iteracion")[["LOC", "evaluables", "cubiertas", "abiertos", "criticos"]].sum()
    g["cobertura"] = g.cubiertas / g.evaluables          # ponderada por líneas evaluables
    g["densidad"] = g.abiertos / (g.LOC / 1000)          # ponderada por tamaño
    return g


def proceso(q):
    p = q.copy()
    p["mttr"] = p.dias / p.cerrados
    p["reapertura"] = p.reabiertos / p.cerrados
    p["cob_pr"] = p.revisiones / p.pr_elegibles
    p["cumplimiento"] = p.act_completadas / p.act_previstas
    p["pts_integrante"] = p.puntos / p.integrantes
    p["variacion_neta"] = p.nuevos + p.reabiertos - p.cerrados
    return p


def consistencia(q, df):
    c = q[["iteracion", "nuevos", "reabiertos", "cerrados"]].copy()
    inv, fin = INV0, []
    for _, r in c.iterrows():
        inv = inv + r.nuevos + r.reabiertos - r.cerrados
        fin.append(inv)
    c["inventario_calculado"] = fin
    c["suma_modulos"] = df.groupby("iteracion").abiertos.sum().values
    c["diferencia"] = c.inventario_calculado - c.suma_modulos
    return c


def proyecto(j):
    p = j.copy()
    p["avance_real"] = p.pts_acept * 100 / BASE
    p["avance_plan"] = p.pts_plan * 100 / BASE
    p["brecha_pp"] = p.avance_real - p.avance_plan
    p["desv_esfuerzo"] = p.esf_real - p.esf_plan
    p["desv_esfuerzo_rel"] = p.desv_esfuerzo / p.esf_plan
    p["desv_costo"] = p.costo_real - p.costo_plan
    p["desv_costo_rel"] = p.desv_costo / p.costo_plan
    p["presupuesto_consumido"] = p.costo_real * 100 / PRESUPUESTO
    p["pendientes"] = BASE - p.pts_acept
    return p


def ranking(d, pesos=(0.25, 0.30, 0.15, 0.15, 0.15)):
    """d: producto() de una sola iteración. Escala 1 (bajo riesgo) a 3 (alto)."""
    n = {"Verde": 1, "Amarillo": 2, "Rojo": 3}
    r = d.copy()
    r["p_dens"] = r.est_densidad.map(n)
    r["p_crit"] = r.criticos.apply(lambda c: 1 if c == 0 else 2 if c == 1 else 3)
    r["p_cob"] = r.apply(lambda x: 1 if x.cobertura >= x.minimo else 2 if round(x.cobertura - x.minimo, 9) >= -0.05 else 3, axis=1)
    r["p_cc"] = r.est_cc.map(n)
    r["p_criticidad"] = r.criticidad.map({"Alta": 3, "Media": 2})
    r["riesgo"] = sum(w * r[c] for w, c in zip(pesos, ["p_dens", "p_crit", "p_cob", "p_cc", "p_criticidad"]))
    r["ranking"] = r.riesgo.rank(ascending=False, method="min").astype(int)
    r["incumple"] = r.apply(lambda x: " y ".join(t for t, ok in [("cobertura", x.cumple_cobertura), ("críticos abiertos", x.cero_criticos)] if not ok) or "ninguno", axis=1)
    return r.sort_values("ranking")

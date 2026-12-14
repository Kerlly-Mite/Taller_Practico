import pandas as pd
import plotly.express as px
import streamlit as st
import metricas as M

st.set_page_config(page_title="Campus360 – Dashboard de calidad", layout="wide")
P, Q, J = M.cargar()
prod, glob, proc, proy = M.producto(P), M.globales(P), M.proceso(Q), M.proyecto(J)
ICON = {"Verde": "🟢", "Amarillo": "🟡", "Rojo": "🔴", "Cumple": "🟢", "No cumple": "🔴", "Informativo": "⚪", "Por módulo": "⚪"}

st.title("Dashboard de calidad: Campus360")
st.caption("Evaluación independiente para el comité de liberación. Datos sintéticos del taller. Producto filtra por módulo; proceso y proyecto son globales.")
it = st.sidebar.selectbox("Iteración", [1, 2, 3, 4], index=3)
mod = st.sidebar.selectbox("Módulo (solo producto)", ["Todos"] + M.MODULOS)


def kpi(col, nombre, valor, unidad, estado, criterio):
    col.metric(nombre, valor, help=criterio)
    col.caption(f"{ICON.get(estado, '⚪')} {estado} · {unidad}")


sel = prod[(prod.iteracion == it) & ((prod.modulo == mod) | (mod == "Todos"))]
ab, kl, cu, ev = sel.abiertos.sum(), sel.LOC.sum() / 1000, sel.cubiertas.sum(), sel.evaluables.sum()
dens, cob, cr, cc = ab / kl, cu / ev, int(sel.criticos.sum()), int(sel.cc_max.max())
pr_, pc_, py_ = proc[proc.iteracion == it].iloc[0], proc[proc.iteracion == it].iloc[0], proy[proy.iteracion == it].iloc[0]
pct = lambda v: f"{v * 100:.1f} %"

tab1, tab2, tab3, tab4 = st.tabs(["Resumen", "Gráficos", "Matriz y ranking", "Decisión"])

with tab1:
    st.subheader(f"Producto · iteración {it} · {mod}")
    c = st.columns(4)
    kpi(c[0], "Densidad de defectos", f"{dens:.2f}", "defectos/KLOC", M.bajo(dens, 3, 5), "Verde ≤ 3 · Amarillo ≤ 5 · Rojo > 5")
    est_cob = "Por módulo" if mod == "Todos" else ("Cumple" if cob >= M.MINIMO[M.CRITICIDAD[mod]] else "No cumple")
    kpi(c[1], "Cobertura de líneas", pct(cob), "% de líneas evaluables", est_cob, "Mínimo: 80 % criticidad alta, 75 % media")
    kpi(c[2], "Defectos críticos abiertos", cr, "defectos", "Cumple" if cr == 0 else "No cumple", "Obligatorio: 0 en cada módulo incluido")
    kpi(c[3], "Complejidad ciclomática máx.", cc, "CC de la unidad más compleja", M.bajo(cc, 15, 25), "Verde ≤ 15 · Amarillo ≤ 25 · Rojo > 25")
    st.subheader(f"Proceso · iteración {it} · global")
    c = st.columns(4)
    kpi(c[0], "Tiempo medio de resolución", f"{pr_.mttr:.2f}", "días", M.bajo(pr_.mttr, 3, 5), "Verde ≤ 3 · Amarillo ≤ 5")
    kpi(c[1], "Tasa de reapertura", pct(pr_.reapertura), "% de cerrados", M.bajo(pr_.reapertura, .1, .2), "Verde ≤ 10 % · Amarillo ≤ 20 %")
    kpi(c[2], "Cobertura de revisión de PR", pct(pr_.cob_pr), "% de PR elegibles", M.alto(pr_.cob_pr, .9, .75), "Verde ≥ 90 % · Amarillo ≥ 75 %")
    kpi(c[3], "Cumplimiento del plan de calidad", pct(pr_.cumplimiento), "% de actividades", M.alto(pr_.cumplimiento, .9, .75), "Verde ≥ 90 % · Amarillo ≥ 75 %")
    st.subheader(f"Proyecto · iteración {it} · global")
    c = st.columns(4)
    kpi(c[0], "Brecha de avance", f"{py_.brecha_pp:+.1f}", "puntos porcentuales", M.alto(py_.brecha_pp, 0, -5), "Verde ≥ 0 · Amarillo ≥ -5")
    kpi(c[1], "Desviación relativa de costo", pct(py_.desv_costo_rel), "sobre costo planificado", M.bajo(py_.desv_costo_rel, 0, .1), "Verde ≤ 0 % · Amarillo ≤ 10 %")
    kpi(c[2], "Presupuesto consumido", f"{py_.presupuesto_consumido:.1f} %", "del presupuesto total", "Informativo", "Referencia: no superar 100 %")
    kpi(c[3], "Puntos pendientes", int(py_.pendientes), "de 100 puntos de alcance", "Informativo", "Alcance base fijo")
    st.divider()
    st.caption("Control de consistencia del inventario de defectos (inicio: 34)")
    st.dataframe(M.consistencia(Q, P), hide_index=True, use_container_width=True)

with tab2:
    t = prod[prod.iteracion == it]
    a, b = st.columns(2)
    a.plotly_chart(px.bar(t, x="modulo", y="abiertos", title="Defectos abiertos por módulo", labels={"modulo": "Módulo", "abiertos": "Defectos"}, text="abiertos"), use_container_width=True)
    f = px.bar(t, x="modulo", y="densidad", title="Densidad de defectos por módulo (rojo sobre 5)", labels={"modulo": "Módulo", "densidad": "Defectos/KLOC"}, color="est_densidad",
               color_discrete_map={"Verde": "#1c7c3a", "Amarillo": "#d99a00", "Rojo": "#a4161a"})
    f.add_hline(y=5, line_dash="dash"); b.plotly_chart(f, use_container_width=True)
    a, b = st.columns(2)
    f = px.line(prod, x="iteracion", y="cobertura", color="modulo", markers=True, title="Cobertura de líneas por módulo (mínimos 80 % y 75 %)", labels={"cobertura": "Cobertura", "iteracion": "Iteración"})
    f.add_hline(y=.8, line_dash="dash"); f.add_hline(y=.75, line_dash="dot"); f.update_yaxes(tickformat=".0%"); a.plotly_chart(f, use_container_width=True)
    f = px.line(proc, x="iteracion", y="mttr", markers=True, title="Tiempo medio de resolución (rojo sobre 5 días)", labels={"mttr": "Días", "iteracion": "Iteración"})
    f.add_hline(y=5, line_dash="dash"); b.plotly_chart(f, use_container_width=True)
    a, b = st.columns(2)
    f = px.line(proc.melt("iteracion", ["reapertura", "cob_pr"], "indicador", "valor"), x="iteracion", y="valor", color="indicador", markers=True, title="Tasa de reapertura y cobertura de revisión de PR", labels={"valor": "Porcentaje", "iteracion": "Iteración"})
    f.update_yaxes(tickformat=".0%", range=[0, 1]); a.plotly_chart(f, use_container_width=True)
    f = px.line(proy.melt("iteracion", ["avance_real", "avance_plan"], "serie", "valor"), x="iteracion", y="valor", color="serie", markers=True, title="Avance real frente al planificado (% del alcance)", labels={"valor": "%", "iteracion": "Iteración"})
    b.plotly_chart(f, use_container_width=True)
    f = px.bar(proy.melt("iteracion", ["costo_plan", "costo_real"], "serie", "valor"), x="iteracion", y="valor", color="serie", barmode="group", title="Costo real frente al planificado (USD acumulados)", labels={"valor": "USD", "iteracion": "Iteración"})
    st.plotly_chart(f, use_container_width=True)

with tab3:
    r = M.ranking(prod[prod.iteracion == it])
    st.dataframe(r[["modulo", "criticidad", "abiertos", "densidad", "cobertura", "minimo", "criticos", "cc_max", "incumple", "riesgo", "ranking"]]
                 .style.format({"densidad": "{:.2f}", "cobertura": "{:.1%}", "minimo": "{:.0%}", "riesgo": "{:.2f}"}), hide_index=True, use_container_width=True)
    st.caption("Riesgo de 1 a 3 con pesos: críticos 30 %, densidad 25 %, cobertura 15 %, complejidad 15 %, criticidad 15 %. Un puntaje bajo no oculta críticos: manda la columna de incumplimientos.")

with tab4:
    u = prod[prod.iteracion == 4]
    mc, mv = list(u[~u.cero_criticos].modulo), list(u[~u.cumple_cobertura].modulo)
    c = st.columns(3)
    kpi(c[0], "Cero defectos críticos", "No cumple" if mc else "Cumple", f"críticos: {u.criticos.sum()} en {', '.join(mc) or 'ninguno'}", "No cumple" if mc else "Cumple", "Condición obligatoria 1")
    kpi(c[1], "Cobertura mínima por criticidad", "No cumple" if mv else "Cumple", f"bajo el mínimo: {', '.join(mv) or 'ninguno'}", "No cumple" if mv else "Cumple", "Condición obligatoria 2")
    kpi(c[2], "Pruebas funcionales esenciales", "No evaluable", "el caso no entrega evidencia", "Informativo", "Condición obligatoria 3")
    st.error("Recomendación: NO AUTORIZAR TODAVÍA. Hay condiciones obligatorias incumplidas y una sin evidencia.")
    st.markdown(f"- La cobertura global sube a {glob.cobertura[4]:.1%}, pero {' y '.join(mv)} siguen bajo su mínimo y concentran los críticos.\n"
                f"- El proceso se deterioró (tiempo de resolución {proc.mttr.iloc[0]:.1f} → {proc.mttr.iloc[-1]:.1f} días; reapertura {proc.reapertura.iloc[0]:.1%} → {proc.reapertura.iloc[-1]:.1%}). Es correlación, no causa demostrada.\n"
                f"- Brecha de avance {proy.brecha_pp.iloc[-1]:+.0f} p.p., sobrecosto {proy.desv_costo_rel.iloc[-1]:.1%} y {proy.pendientes.iloc[-1]} puntos pendientes.\n"
                "- Una liberación parcial no elude la política ni permite asumir independencia entre módulos sin comprobarla.")

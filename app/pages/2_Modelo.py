import pandas as pd
import streamlit as st

import common as C
from src.config import PROCESSED_DIR
from src.features.build_features import FEATURES, STATE_NAMES, STATE_TO_REGION, haversine_km
from src.visualization import plots as P

MONTH_NAMES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",
    7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}

C.setup("Modelo de retrasos", "Un clasificador que estima, al momento de la compra, qué pedidos tienen riesgo de llegar tarde.")

m = C.metrics_json()
imp = C.csv_file(PROCESSED_DIR / "feature_importance.csv")
tt = C.csv_file(PROCESSED_DIR / "threshold_table.csv")
df = C.deliveries()
test_df = df[df["is_test"]]

threshold = st.slider("Umbral de probabilidad para activar alerta", 0.15, 0.85, float(m["threshold"]), 0.05)

pred = test_df["late_probability"] >= threshold
y = test_df["is_late"]
tp = int((pred & (y == 1)).sum())
fp = int((pred & (y == 0)).sum())
precision = tp / (tp + fp) if (tp + fp) else 0.0
recall = tp / int(y.sum()) if y.sum() else 0.0
alert_rate = float(pred.mean())

C.metrics(
    [
        ("AUC", f"{m['roc_auc']:.3f}", "separa tardíos de puntuales", False),
        ("Precisión", f"{precision:.1%}", f"en {alert_rate:.1%} pedidos señalados", False),
        ("Cobertura", f"{recall:.1%}", "tardíos detectados", True),
        ("Base de comparación", f"{m['late_rate']:.1%}", "tasa de retraso sin modelo", False),
    ]
)

left, right = st.columns(2)
with left:
    C.chart(P.importance_bar(imp))
with right:
    C.chart(P.threshold_curve(tt, threshold))

st.subheader("Simular riesgo de un pedido nuevo")
cats = sorted(df["product_category"].unique())
states = sorted(df["customer_state"].unique())
r1c1, r1c2, r1c3 = st.columns(3)
sim_cat = r1c1.selectbox("Categoría de producto", cats, index=cats.index("Muebles de oficina") if "Muebles de oficina" in cats else 0)
sim_orig = r1c2.selectbox("Estado de origen", states, index=states.index("SP") if "SP" in states else 0, format_func=C.state_label)
sim_dest = r1c3.selectbox("Estado de destino", states, index=states.index("RJ") if "RJ" in states else 0, format_func=C.state_label)

r2c1, r2c2, r2c3 = st.columns(3)
sim_month = r2c1.selectbox("Mes de compra", list(range(1, 13)), index=2, format_func=lambda k: MONTH_NAMES[k])
sim_promised = r2c2.slider("Plazo prometido (días)", 4, 45, 15, 1)
sim_weight = r2c3.slider("Peso del paquete (kg)", 0.5, 30.0, 5.0, 0.5)

cent_c = df.groupby("customer_state")[["customer_lat", "customer_lng"]].median()
cent_s = df.groupby("seller_state")[["seller_lat", "seller_lng"]].median()
s_lat, s_lng = cent_s.loc[sim_orig] if sim_orig in cent_s.index else cent_c.loc[sim_orig]
c_lat, c_lng = cent_c.loc[sim_dest]
sim_dist = float(haversine_km(s_lat, s_lng, c_lat, c_lng))
cat_meds = df[df["product_category"] == sim_cat][["price", "freight_value"]].median()
sim_price = float(cat_meds["price"])
sim_freight = float(cat_meds["freight_value"])

row = pd.DataFrame(
    [
        {
            "customer_state": sim_dest,
            "seller_state": sim_orig,
            "customer_region": STATE_TO_REGION.get(sim_dest, "Otro"),
            "product_category": sim_cat,
            "distance_km": sim_dist,
            "same_state": int(sim_orig == sim_dest),
            "promised_days": float(sim_promised),
            "promised_bdays": max(1, round(sim_promised * 5 / 7)),
            "purchase_hour": 14,
            "purchase_dow": 2,
            "purchase_month": sim_month,
            "is_peak_season": int(sim_month in (11, 12)),
            "price": sim_price,
            "freight_value": sim_freight,
            "freight_ratio": sim_freight / max(sim_price, 1.0),
            "n_items": 1,
            "weight_kg": float(sim_weight),
        }
    ]
)
prob = float(C.model().predict_proba(row[FEATURES])[0, 1])
alerta = "Supera el umbral activo: activar seguimiento." if prob >= threshold else "Por debajo del umbral activo: riesgo controlado."
C.callout(
    f"Probabilidad estimada de retraso: <b>{prob:.1%}</b> ({alerta}) "
    f"Distancia aproximada: {sim_dist:,.0f} km entre {STATE_NAMES.get(sim_orig, sim_orig)} y {STATE_NAMES.get(sim_dest, sim_dest)}."
)

st.subheader("Pedidos de mayor riesgo")
st.caption(
    "En Olist el número original de pedido está anonimizado como un código hash (por ejemplo #47770e). "
    "Cada fila cruza ese código con el catálogo de productos para mostrar qué tipo de artículo es, su peso, la ruta origen-destino y el valor del envío."
)

f1, f2, f3, f4 = st.columns(4)
f_cat = f1.selectbox("Categoría", ["Todas"] + cats)
f_state = f2.selectbox("Estado destino", ["Todos"] + states, format_func=lambda s: "Todos" if s == "Todos" else C.state_label(s))
f_res = f3.selectbox("Resultado real", ["Todos", "Llegaron tarde", "Llegaron a tiempo"])
f_limit = f4.selectbox("Mostrar", [15, 30, 50], index=0)

sub = test_df
if f_cat != "Todas":
    sub = sub[sub["product_category"] == f_cat]
if f_state != "Todos":
    sub = sub[sub["customer_state"] == f_state]
if f_res == "Llegaron tarde":
    sub = sub[sub["is_late"] == 1]
elif f_res == "Llegaron a tiempo":
    sub = sub[sub["is_late"] == 0]

top = sub.sort_values("late_probability", ascending=False).head(f_limit).copy()
top["Ruta"] = top.apply(lambda r: f"{r['seller_state']} → {STATE_NAMES.get(r['customer_state'], r['customer_state'])} ({r['customer_state']})", axis=1)
top["Compra"] = top["order_purchase_timestamp"].dt.strftime("%Y-%m-%d")
top["Valor (R$)"] = top["price"] + top["freight_value"]
top["ID Olist"] = "#" + top["order_id"].str[:6]
top["Llegó tarde"] = top["is_late"].map({1: "Sí", 0: "No"})

view = top[
    ["product_category", "weight_kg", "Ruta", "Compra", "Valor (R$)", "distance_km", "promised_days", "late_probability", "Llegó tarde", "ID Olist"]
].rename(
    columns={
        "product_category": "Categoría",
        "weight_kg": "Peso (kg)",
        "distance_km": "Distancia (km)",
        "promised_days": "Plazo (días)",
        "late_probability": "Riesgo",
    }
)
st.dataframe(
    view.style.format({"Peso (kg)": "{:.1f}", "Valor (R$)": "{:,.0f}", "Distancia (km)": "{:,.0f}", "Plazo (días)": "{:.1f}", "Riesgo": "{:.0%}"}),
    use_container_width=True,
    hide_index=True,
)
st.caption("Solo pedidos del conjunto de prueba, que el modelo no vio durante el entrenamiento.")
C.source_note()

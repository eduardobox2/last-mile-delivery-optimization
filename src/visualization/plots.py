import pandas as pd
import plotly.graph_objects as go

INK = "#1F2A30"
PETROL = "#14505C"
CLAY = "#C4622D"
SAGE = "#7FA39B"
SAND = "#E4DDD0"
PAPER = "#F6F3EE"
MUTED = "#6F7F85"
SERIES = [PETROL, CLAY, SAGE, "#D9A441", "#5C6B9A", "#8C4A5A"]
FONT = "Inter, 'Segoe UI', sans-serif"

FEATURE_LABELS = {
    "purchase_month": "Mes de compra",
    "customer_state": "Estado del cliente",
    "promised_days": "Plazo prometido",
    "promised_bdays": "Días hábiles prometidos",
    "distance_km": "Distancia (km)",
    "same_state": "Mismo estado",
    "freight_value": "Costo de envío",
    "freight_ratio": "Envío / precio",
    "seller_state": "Estado del vendedor",
    "customer_region": "Región del cliente",
    "n_items": "Cantidad de ítems",
    "price": "Precio",
    "is_peak_season": "Temporada alta",
    "purchase_dow": "Día de la semana",
    "purchase_hour": "Hora de compra",
    "product_category": "Categoría de producto",
    "weight_kg": "Peso del paquete (kg)",
}

_LAYOUT = dict(
    font=dict(family=FONT, color=INK, size=13),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(showgrid=False, linecolor=SAND, ticks="outside", tickcolor=SAND, zeroline=False),
    yaxis=dict(gridcolor=SAND, zeroline=False, linecolor="rgba(0,0,0,0)"),
    hoverlabel=dict(bgcolor=INK, font_color=PAPER, bordercolor=INK),
    colorway=SERIES,
    legend=dict(orientation="h", y=1.01, yanchor="bottom", x=0, xanchor="left", bgcolor="rgba(0,0,0,0)", font=dict(size=12)),
)


def _style(fig, title="", height=380, has_legend=False):
    fig.update_layout(
        **_LAYOUT,
        height=height,
        margin=dict(l=10, r=22, t=92 if has_legend else 46, b=24),
        title=dict(
            text=title,
            font=dict(family="Fraunces, Georgia, serif", size=15, color=INK),
            x=0,
            xanchor="left",
            y=0.98,
            yref="container",
            yanchor="top",
        ),
    )
    return fig


def late_rate_by_state(df, min_orders=100, title="Tasa de retraso por estado"):
    raw = df.groupby("customer_state").agg(orders=("is_late", "size"), late=("is_late", "mean")).reset_index()
    g = raw[raw["orders"] >= min_orders]
    if g.empty:
        g = raw
    g = g.sort_values("late")
    fig = go.Figure(
        go.Bar(
            x=g["late"],
            y=g["customer_state"],
            orientation="h",
            marker=dict(color=g["late"], colorscale=[[0, SAGE], [1, CLAY]]),
            customdata=g["orders"],
            hovertemplate="%{y}: %{x:.1%}<br>%{customdata:,} pedidos<extra></extra>",
        )
    )
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(showgrid=False, automargin=True)
    return _style(fig, title, height=max(320, 22 * len(g) + 80), has_legend=False)


def late_rate_by_category(df, min_orders=100, top=14, title="Retrasos por categoría"):
    raw = df.groupby("product_category").agg(orders=("is_late", "size"), late=("is_late", "mean")).reset_index()
    g = raw[raw["orders"] >= min_orders]
    if len(g) < 3:
        g = raw
    g = g.sort_values("late").tail(top)
    fig = go.Figure(
        go.Bar(
            x=g["late"],
            y=g["product_category"],
            orientation="h",
            marker=dict(color=g["late"], colorscale=[[0, SAGE], [1, CLAY]]),
            customdata=g["orders"],
            hovertemplate="%{y}: %{x:.1%}<br>%{customdata:,} pedidos<extra></extra>",
        )
    )
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(showgrid=False, automargin=True, tickfont=dict(size=11))
    _style(fig, title, height=max(340, 24 * len(g) + 80), has_legend=False)
    fig.update_layout(margin=dict(l=150, r=18, t=46, b=24))
    return fig


def monthly_trend(df, title="Pedidos tardíos por mes"):
    m = (
        df.assign(month=df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp())
        .groupby("month")
        .agg(late=("is_late", "mean"), orders=("is_late", "size"))
        .reset_index()
    )
    sub_m = m[m["orders"] >= 200]
    m = sub_m if not sub_m.empty else m
    fig = go.Figure()
    fig.add_bar(x=m["month"], y=m["orders"], name="Pedidos", marker_color=SAND, yaxis="y2", hovertemplate="%{y:,} pedidos<extra></extra>")
    fig.add_scatter(
        x=m["month"],
        y=m["late"],
        name="Tasa de retraso",
        mode="lines+markers",
        line=dict(color=CLAY, width=3),
        marker=dict(size=6),
        hovertemplate="%{y:.1%}<extra></extra>",
    )
    fig.update_layout(
        yaxis=dict(tickformat=".0%", gridcolor=SAND),
        yaxis2=dict(overlaying="y", side="right", showgrid=False, showticklabels=False),
    )
    return _style(fig, title, has_legend=True)


def delivery_distribution(df, title="Entrega real frente al plazo prometido"):
    fig = go.Figure()
    fig.add_histogram(x=df["delivery_days"], nbinsx=60, name="Entrega real", marker_color=PETROL, opacity=0.9)
    fig.add_histogram(x=df["promised_days"], nbinsx=60, name="Plazo prometido", marker_color=CLAY, opacity=0.55)
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title_text="Días desde la compra", range=[0, 50])
    return _style(fig, title, has_legend=True)


def distance_effect(df, title="Distancia y entregas tardías"):
    bins = [0, 100, 300, 600, 1000, 1500, 2000, 3000, 5000]
    d = (
        df.assign(band=pd.cut(df["distance_km"], bins))
        .groupby("band", observed=True)
        .agg(days=("delivery_days", "median"), late=("is_late", "mean"))
        .reset_index()
    )
    labels = [f"{int(i.left)}-{int(i.right)}" for i in d["band"]]
    fig = go.Figure()
    fig.add_bar(x=labels, y=d["days"], name="Mediana de días", marker_color=PETROL, hovertemplate="%{y:.1f} días<extra></extra>")
    fig.add_scatter(
        x=labels,
        y=d["late"],
        name="Tasa de retraso",
        yaxis="y2",
        mode="lines+markers",
        line=dict(color=CLAY, width=3),
        hovertemplate="%{y:.1%}<extra></extra>",
    )
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", tickformat=".0%", showgrid=False))
    fig.update_xaxes(title_text="Distancia vendedor-cliente (km)")
    return _style(fig, title, has_legend=True)


def importance_bar(imp, top=10, title="Variables que explican el retraso"):
    d = imp.head(top).iloc[::-1].copy()
    d["label"] = d["feature"].map(lambda f: FEATURE_LABELS.get(f, f))
    fig = go.Figure(go.Bar(x=d["importance"], y=d["label"], orientation="h", marker_color=PETROL))
    fig.update_yaxes(showgrid=False, automargin=True)
    return _style(fig, title, height=380, has_legend=False)


def threshold_curve(tt, chosen, title="Precisión y cobertura por umbral"):
    fig = go.Figure()
    for col, name, color in (("precision", "Precisión", PETROL), ("recall", "Cobertura", CLAY), ("f1", "F1", SAGE)):
        fig.add_scatter(x=tt["threshold"], y=tt[col], name=name, mode="lines", line=dict(color=color, width=3))
    fig.add_vline(x=chosen, line=dict(color=MUTED, dash="dot"))
    fig.update_layout(yaxis=dict(tickformat=".0%", gridcolor=SAND))
    fig.update_xaxes(title_text="Umbral de probabilidad")
    return _style(fig, title, has_legend=True)


def route_comparison(summary, title="Distancia (km)"):
    fig = go.Figure(
        go.Bar(
            x=["Por zonas", "Optimizado"],
            y=[summary["baseline_km"], summary["optimized_km"]],
            marker_color=[SAND, PETROL],
            text=[f"{summary['baseline_km']:.0f}", f"{summary['optimized_km']:.0f}"],
            textposition="outside",
        )
    )
    _style(fig, title, height=340, has_legend=False)
    fig.update_layout(margin=dict(l=4, r=8, t=46, b=24))
    fig.update_yaxes(visible=False, range=[0, summary["baseline_km"] * 1.18])
    fig.update_xaxes(tickangle=0, tickfont=dict(size=11))
    return fig

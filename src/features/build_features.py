import numpy as np
import pandas as pd

REGIONS = {
    "Sudeste": ["SP", "RJ", "MG", "ES"],
    "Sur": ["PR", "SC", "RS"],
    "Centro-Oeste": ["DF", "GO", "MT", "MS"],
    "Nordeste": ["BA", "PE", "CE", "MA", "AL", "SE", "PB", "RN", "PI"],
    "Norte": ["AM", "PA", "RR", "AP", "AC", "RO", "TO"],
}
STATE_TO_REGION = {uf: r for r, ufs in REGIONS.items() for uf in ufs}

STATE_NAMES = {
    "SP": "São Paulo", "RJ": "Río de Janeiro", "MG": "Minas Gerais", "RS": "Río Grande del Sur",
    "PR": "Paraná", "SC": "Santa Catarina", "BA": "Bahía", "DF": "Distrito Federal",
    "GO": "Goiás", "ES": "Espírito Santo", "PE": "Pernambuco", "CE": "Ceará",
    "PA": "Pará", "MT": "Mato Grosso", "MA": "Maranhão", "MS": "Mato Grosso del Sur",
    "PB": "Paraíba", "RN": "Río Grande del Norte", "AL": "Alagoas", "PI": "Piauí",
    "SE": "Sergipe", "TO": "Tocantins", "RO": "Rondônia", "AM": "Amazonas",
    "AC": "Acre", "AP": "Amapá", "RR": "Roraima",
}

CATEGORY_ES = {
    "cama_mesa_banho": "Hogar y ropa de cama",
    "casa_conforto": "Hogar y ropa de cama",
    "casa_conforto_2": "Hogar y ropa de cama",
    "beleza_saude": "Salud y belleza",
    "esporte_lazer": "Deportes y ocio",
    "moveis_decoracao": "Muebles y decoración",
    "moveis_sala": "Muebles y decoración",
    "moveis_quarto": "Muebles y decoración",
    "moveis_colchao_e_estofado": "Muebles y decoración",
    "moveis_cozinha_area_de_servico_jantar_e_jardim": "Muebles y decoración",
    "moveis_escritorio": "Muebles de oficina",
    "informatica_acessorios": "Informática y accesorios",
    "pcs": "Informática y accesorios",
    "tablets_impressao_imagem": "Informática y accesorios",
    "utilidades_domesticas": "Cocina y menaje",
    "la_cuisine": "Cocina y menaje",
    "portateis_casa_forno_e_cafe": "Cocina y menaje",
    "relogios_presentes": "Relojes y regalos",
    "cool_stuff": "Relojes y regalos",
    "telefonia": "Telefonía",
    "telefonia_fixa": "Telefonía",
    "ferramentas_jardim": "Jardín y herramientas",
    "construcao_ferramentas_jardim": "Jardín y herramientas",
    "flores": "Jardín y herramientas",
    "automotivo": "Automotriz",
    "brinquedos": "Juguetes",
    "perfumaria": "Perfumería",
    "bebes": "Bebés",
    "fraldas_higiene": "Bebés",
    "eletronicos": "Electrónica y audio",
    "audio": "Electrónica y audio",
    "consoles_games": "Electrónica y audio",
    "cine_foto": "Electrónica y audio",
    "musica": "Electrónica y audio",
    "cds_dvds_musicais": "Electrónica y audio",
    "dvds_blu_ray": "Electrónica y audio",
    "instrumentos_musicais": "Electrónica y audio",
    "eletrodomesticos": "Electrodomésticos",
    "eletrodomesticos_2": "Electrodomésticos",
    "eletroportateis": "Electrodomésticos",
    "climatizacao": "Electrodomésticos",
    "papelaria": "Libros y papelería",
    "livros_interesse_geral": "Libros y papelería",
    "livros_tecnicos": "Libros y papelería",
    "livros_importados": "Libros y papelería",
    "artes": "Libros y papelería",
    "artes_e_artesanato": "Libros y papelería",
    "construcao_ferramentas_construcao": "Construcción e iluminación",
    "casa_construcao": "Construcción e iluminación",
    "construcao_ferramentas_ferramentas": "Construcción e iluminación",
    "construcao_ferramentas_iluminacao": "Construcción e iluminación",
    "construcao_ferramentas_seguranca": "Construcción e iluminación",
    "sinalizacao_e_seguranca": "Construcción e iluminación",
    "fashion_bolsas_e_acessorios": "Moda y accesorios",
    "fashion_calcados": "Moda y accesorios",
    "fashion_roupa_masculina": "Moda y accesorios",
    "fashion_roupa_feminina": "Moda y accesorios",
    "fashion_underwear_e_moda_praia": "Moda y accesorios",
    "fashion_esporte": "Moda y accesorios",
    "fashion_roupa_infanto_juvenil": "Moda y accesorios",
    "malas_acessorios": "Moda y accesorios",
    "pet_shop": "Mascotas",
    "alimentos": "Alimentos y bebidas",
    "alimentos_bebidas": "Alimentos y bebidas",
    "bebidas": "Alimentos y bebidas",
}

CATEGORICAL = ["customer_state", "seller_state", "customer_region", "product_category"]
NUMERIC = [
    "distance_km", "same_state", "promised_days", "promised_bdays",
    "purchase_hour", "purchase_dow", "purchase_month", "is_peak_season",
    "price", "freight_value", "freight_ratio", "n_items", "weight_kg",
]
FEATURES = CATEGORICAL + NUMERIC


def haversine_km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(np.radians, (lat1, lng1, lat2, lng2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def business_days(start, end):
    """Días hábiles (lunes a viernes) entre dos series de fechas."""
    s = start.dt.normalize().values.astype("datetime64[D]")
    e = end.dt.normalize().values.astype("datetime64[D]")
    return np.busday_count(s, e)


def build_features(df):
    out = df.copy()
    purchase = out["order_purchase_timestamp"]

    out["distance_km"] = haversine_km(out["seller_lat"], out["seller_lng"], out["customer_lat"], out["customer_lng"])
    out["same_state"] = (out["customer_state"] == out["seller_state"]).astype(int)
    out["customer_region"] = out["customer_state"].map(STATE_TO_REGION).fillna("Otro")

    if "product_category_name" in out.columns:
        out["product_category"] = out["product_category_name"].map(CATEGORY_ES).fillna("Otros productos")
    elif "product_category" not in out.columns:
        out["product_category"] = "Otros productos"

    if "product_weight_g" in out.columns:
        med = out["product_weight_g"].median()
        out["weight_kg"] = (out["product_weight_g"].fillna(1000.0 if pd.isna(med) else med) / 1000).clip(lower=0.05)
    elif "weight_kg" not in out.columns:
        out["weight_kg"] = 1.0

    out["promised_days"] = (out["order_estimated_delivery_date"] - purchase).dt.total_seconds() / 86400
    out["promised_bdays"] = business_days(purchase, out["order_estimated_delivery_date"])

    out["purchase_hour"] = purchase.dt.hour
    out["purchase_dow"] = purchase.dt.dayofweek
    out["purchase_month"] = purchase.dt.month
    out["is_peak_season"] = purchase.dt.month.isin([11, 12]).astype(int)
    out["freight_ratio"] = out["freight_value"] / out["price"]

    # Variables objetivo: se calculan al final y no entran al modelo
    out["delivery_days"] = (out["order_delivered_customer_date"] - purchase).dt.total_seconds() / 86400
    out["delay_days"] = (
        out["order_delivered_customer_date"].dt.normalize() - out["order_estimated_delivery_date"].dt.normalize()
    ).dt.days
    out["is_late"] = (out["delay_days"] > 0).astype(int)
    return out

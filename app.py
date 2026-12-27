"""Painel da balneabilidade das praias da Grande São Luís."""

import pandas as pd
import pydeck as pdk
import streamlit as st

from balneabilidade.analise import ao_longo_do_tempo, carregar, por_ponto, por_praia

st.set_page_config(page_title="Balneabilidade · Grande São Luís", layout="wide")
st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    .selo {display:inline-block; padding:2px 10px; border-radius:10px; font-size:13px; font-weight:600;}
    .ok {background:#e3f1e8; color:#1d6b3a;} .nao {background:#fbe9e4; color:#9a3a1f;}
    </style>
    """,
    unsafe_allow_html=True,
)

historico, pontos = carregar()
resumo = por_ponto(historico, pontos)
ultima = historico["data_coleta"].max()
atual = resumo[resumo["ultima_coleta"] == ultima.date()]

st.title("Balneabilidade das praias da Grande São Luís")
st.caption(
    f"Dados dos laudos oficiais da SEMA-MA · {historico['data_coleta'].nunique()} laudos lidos, "
    f"de {historico['data_coleta'].min():%d/%m/%Y} a {ultima:%d/%m/%Y}"
)

proprios = int((atual["condicao_atual"] == "Próprio").sum())
c1, c2, c3 = st.columns(3)
c1.metric("Pontos próprios no último laudo", f"{proprios} de {len(atual)}")
c2.metric("Última coleta", f"{ultima:%d/%m/%Y}")
c3.metric("Ponto com mais laudos impróprios", resumo.sort_values("proprio_pct").iloc[0]["ponto"]
          + " · " + resumo.sort_values("proprio_pct").iloc[0]["praia"])

st.subheader("Situação no último laudo")
mapa = resumo.assign(
    cor=resumo["condicao_atual"].map({"Próprio": [46, 139, 87], "Impróprio": [217, 90, 43]}),
    texto=resumo["ponto"] + " · " + resumo["praia"] + " · " + resumo["condicao_atual"],
)
st.pydeck_chart(pdk.Deck(
    map_style=None,
    initial_view_state=pdk.ViewState(latitude=-2.475, longitude=-44.24, zoom=11),
    layers=[pdk.Layer("ScatterplotLayer", data=mapa, get_position="[longitude, latitude]",
                      get_fill_color="cor", get_radius=260, pickable=True, stroked=True,
                      get_line_color=[255, 255, 255], line_width_min_pixels=2)],
    tooltip={"text": "{texto}\n{referencia}"},
))
st.caption("Verde: próprio para banho · laranja: impróprio. Passe o mouse para ver o ponto de referência.")

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Por praia")
    tabela = por_praia(resumo).rename(columns={"praia": "Praia", "municipio": "Município", "pontos": "Pontos",
                                               "proprio_pct": "Laudos próprios (%)"})
    st.dataframe(tabela, hide_index=True, width="stretch")
with col_b:
    st.subheader("Pontos próprios por laudo")
    serie = ao_longo_do_tempo(historico).set_index("data_coleta")["pontos_proprios"]
    st.line_chart(serie, color="#1f4e63")

st.subheader("Por ponto")
detalhe = resumo[["ponto", "praia", "municipio", "referencia", "condicao_atual", "laudos_seguidos_na_condicao",
                  "proprio_pct", "laudos"]].rename(columns={
    "ponto": "Ponto", "praia": "Praia", "municipio": "Município", "referencia": "Referência",
    "condicao_atual": "Condição atual", "laudos_seguidos_na_condicao": "Laudos seguidos nessa condição",
    "proprio_pct": "Laudos próprios (%)", "laudos": "Laudos"})
st.dataframe(detalhe, hide_index=True, width="stretch")

st.info("Após chuvas, a SEMA recomenda evitar o banho de mar nas 24 horas seguintes, mesmo em pontos próprios.")

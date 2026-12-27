"""Indicadores do histórico de balneabilidade por ponto e ao longo do tempo."""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent


def carregar(pasta: Path = RAIZ / "dados") -> tuple[pd.DataFrame, pd.DataFrame]:
    historico = pd.read_csv(pasta / "historico.csv", parse_dates=["data_coleta"])
    pontos = pd.read_csv(pasta / "pontos.csv")
    # se o site publicar dois laudos com a mesma data de coleta, vale o último processado
    historico = historico.drop_duplicates(["data_coleta", "ponto"], keep="last")
    return historico, pontos


def por_ponto(historico: pd.DataFrame, pontos: pd.DataFrame) -> pd.DataFrame:
    """Percentual de laudos próprios, condição mais recente e semanas seguidas na condição atual."""
    historico = historico.sort_values("data_coleta")
    linhas = []
    for ponto, grupo in historico.groupby("ponto"):
        condicoes = grupo["condicao"].tolist()
        atual = condicoes[-1]
        seguidas = 0
        for condicao in reversed(condicoes):
            if condicao != atual:
                break
            seguidas += 1
        linhas.append({
            "ponto": ponto,
            "laudos": len(condicoes),
            "proprio_pct": round(100 * condicoes.count("Próprio") / len(condicoes), 1),
            "condicao_atual": atual,
            "laudos_seguidos_na_condicao": seguidas,
            "ultima_coleta": grupo["data_coleta"].iloc[-1].date(),
        })
    return pontos.merge(pd.DataFrame(linhas), on="ponto", how="left")


def por_praia(resumo_pontos: pd.DataFrame) -> pd.DataFrame:
    return (resumo_pontos.groupby(["praia", "municipio"], as_index=False)
            .agg(pontos=("ponto", "count"), proprio_pct=("proprio_pct", "mean"))
            .round({"proprio_pct": 1})
            .sort_values("proprio_pct", ascending=False))


def ao_longo_do_tempo(historico: pd.DataFrame) -> pd.DataFrame:
    """Quantos dos 22 pontos estavam próprios em cada laudo."""
    return (historico.assign(proprio=historico["condicao"].eq("Próprio"))
            .groupby("data_coleta", as_index=False)
            .agg(pontos_proprios=("proprio", "sum"), pontos=("proprio", "size")))

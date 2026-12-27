"""Gera docs/historico.png: a condição de cada ponto em cada laudo."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from balneabilidade.analise import RAIZ, ao_longo_do_tempo, carregar

VERDE, LARANJA, SEM_DADO = "#2e8b57", "#d95a2b", "#eef0f3"


def main() -> None:
    historico, pontos = carregar()
    tabela = (historico.assign(valor=historico["condicao"].map({"Próprio": 1, "Impróprio": 0}))
              .pivot(index="ponto", columns="data_coleta", values="valor")
              .reindex(pontos["ponto"]))
    rotulos = [f"{p} · {pr}" for p, pr in zip(pontos["ponto"], pontos["praia"])]
    largura = min(max(6, 0.11 * tabela.shape[1] + 3.5), 16)
    fig, ax = plt.subplots(figsize=(largura, 6.2))
    dados = np.ma.masked_invalid(tabela.to_numpy(dtype=float))
    ax.set_facecolor(SEM_DADO)
    ax.imshow(dados, aspect="auto", cmap=ListedColormap([LARANJA, VERDE]), vmin=0, vmax=1, interpolation="none")
    ax.set_yticks(range(len(rotulos)), rotulos, fontsize=8)
    datas = tabela.columns
    passo = max(1, len(datas) // 10)
    ax.set_xticks(range(0, len(datas), passo), [d.strftime("%m/%Y") for d in datas[::passo]], fontsize=8)
    for lado in ax.spines.values():
        lado.set_visible(False)
    ax.tick_params(length=0, colors="#45505a")
    ax.set_title("Condição de cada ponto em cada laudo da SEMA-MA", loc="left", fontsize=12, fontweight="bold",
                 color="#1f272b", pad=28)
    ax.text(0, 1.015, f"{len(datas)} laudos · {datas.min():%d/%m/%Y} a {datas.max():%d/%m/%Y}",
            transform=ax.transAxes, fontsize=9, color="#6b7780")
    ax.legend(handles=[Patch(color=VERDE, label="Próprio"), Patch(color=LARANJA, label="Impróprio")],
              loc="upper right", bbox_to_anchor=(1, 1.09), ncol=2, frameon=False, fontsize=8.5)
    fig.tight_layout()
    (RAIZ / "docs").mkdir(exist_ok=True)
    fig.savefig(RAIZ / "docs" / "historico.png", dpi=130)
    plt.close(fig)


def sazonalidade() -> None:
    """Gera docs/sazonalidade.png: percentual médio de pontos próprios por mês do ano."""
    historico, _ = carregar()
    tempo = ao_longo_do_tempo(historico)
    tempo["mes"] = tempo["data_coleta"].dt.month
    media = tempo.groupby("mes").apply(lambda g: 100 * g["pontos_proprios"].sum() / g["pontos"].sum())
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    cores = [LARANJA if v < 50 else VERDE for v in media.reindex(range(1, 13)).to_numpy()]
    barras = ax.bar(meses, media.reindex(range(1, 13)).to_numpy(), color=cores, width=0.62)
    for barra in barras:
        ax.text(barra.get_x() + barra.get_width() / 2, barra.get_height() + 1.5, f"{barra.get_height():.0f}%",
                ha="center", fontsize=8.5, color="#1f272b")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Pontos próprios (%)", color="#6b7780")
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.spines["left"].set_color("#e3e7ea")
    ax.spines["bottom"].set_color("#e3e7ea")
    ax.tick_params(colors="#6b7780")
    ax.grid(axis="y", color="#e3e7ea", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Percentual de pontos próprios por mês do ano", loc="left", fontsize=12, fontweight="bold",
                 color="#1f272b", pad=24)
    ax.text(0, 1.03, f"média de {tempo['data_coleta'].nunique()} laudos · em laranja, menos da metade dos pontos próprios",
            transform=ax.transAxes, fontsize=9, color="#6b7780")
    fig.tight_layout()
    fig.savefig(RAIZ / "docs" / "sazonalidade.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
    sazonalidade()

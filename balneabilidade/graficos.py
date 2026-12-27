"""Gera docs/historico.png: a condição de cada ponto em cada laudo."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from balneabilidade.analise import RAIZ, carregar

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


if __name__ == "__main__":
    main()

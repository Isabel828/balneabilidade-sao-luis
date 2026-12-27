import shutil
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from balneabilidade.analise import ao_longo_do_tempo, por_ponto, por_praia
from balneabilidade.coleta import listar_pdfs
from balneabilidade.leitor import LaudoIlegivel, interpretar, ler_laudo

AMOSTRAS = Path(__file__).resolve().parent / "amostras"
PONTOS = pd.read_csv(Path(__file__).resolve().parent.parent / "dados" / "pontos.csv")


def test_le_laudo_com_texto():
    laudo = ler_laudo(AMOSTRAS / "laudo_texto_22_12_2026.pdf")
    assert laudo.metodo == "texto"
    assert laudo.data_coleta == date(2026, 12, 22)
    assert laudo.inicio_monitoramento == date(2026, 11, 23)
    assert len(laudo.condicoes) == 22
    assert [p for p, c in laudo.condicoes.items() if c == "Impróprio"] == ["P07", "P08"]


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract não instalado")
def test_le_laudo_escaneado_com_ocr():
    laudo = ler_laudo(AMOSTRAS / "laudo_escaneado_14_12_2026.pdf")
    assert laudo.metodo == "OCR"
    assert laudo.data_coleta == date(2026, 12, 14)
    assert [p for p, c in laudo.condicoes.items() if c == "Impróprio"] == ["P07", "P08", "P10", "P12"]


def test_recusa_laudo_incompleto():
    with pytest.raises(LaudoIlegivel):
        interpretar("Data da última coleta 01/01/2026 PRÓPRIO IMPRÓPRIO", "texto")


def test_lista_pdfs_da_pagina():
    html = """
    <a href="/uploads/sema/docs/Laudo_de_Balneabilidade_22_12_2026_.pdf">Laudo nº 255/26</a>
    <a href="https://www.sema.ma.gov.br/uploads/sema/docs/Laudo_de_Balneabilidade_07_07_2025.pdf">clique</a>
    <a href="/uploads/sema/docs/Laudo_de_Balneabilidade_22_12_2026_.pdf">repetido</a>
    <a href="https://drive.google.com/file/d/abc/view">Drive</a>
    <a href="https://outro-site.com/arquivo.pdf">externo</a>
    """
    assert listar_pdfs(html) == [
        "https://www.sema.ma.gov.br/uploads/sema/docs/Laudo_de_Balneabilidade_22_12_2026_.pdf",
        "https://www.sema.ma.gov.br/uploads/sema/docs/Laudo_de_Balneabilidade_07_07_2025.pdf",
    ]


def _historico():
    linhas = []
    for data, improprios in [("2026-01-05", {"P01", "P02"}), ("2026-01-12", {"P02"}), ("2026-01-19", {"P02"})]:
        for ponto in PONTOS["ponto"]:
            linhas.append({"data_coleta": pd.Timestamp(data), "ponto": ponto,
                           "condicao": "Impróprio" if ponto in improprios else "Próprio"})
    return pd.DataFrame(linhas)


def test_indicadores_por_ponto():
    r = por_ponto(_historico(), PONTOS).set_index("ponto")
    assert r.loc["P01", "proprio_pct"] == pytest.approx(66.7)
    assert r.loc["P01", "condicao_atual"] == "Próprio"
    assert r.loc["P01", "laudos_seguidos_na_condicao"] == 2
    assert r.loc["P02", "proprio_pct"] == 0
    assert r.loc["P02", "laudos_seguidos_na_condicao"] == 3


def test_indicadores_por_praia_e_tempo():
    praias = por_praia(por_ponto(_historico(), PONTOS)).set_index("praia")
    assert praias.loc["Ponta d'Areia", "proprio_pct"] == pytest.approx(55.6)
    assert ao_longo_do_tempo(_historico())["pontos_proprios"].tolist() == [20, 21, 21]


def test_pdf_corrompido_vira_ilegivel(tmp_path):
    from balneabilidade.coleta import registrar

    quebrado = tmp_path / "quebrado.pdf"
    quebrado.write_bytes(b"%PDF-1.4 conteudo cortado")
    historico, processados = [], []
    assert registrar("https://exemplo/quebrado.pdf", quebrado, historico, processados) == "ilegivel"
    assert historico == []
    assert processados[0]["situacao"] == "ilegivel"

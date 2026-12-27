"""Lê um laudo de balneabilidade da SEMA-MA em PDF, com texto ou escaneado."""

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from pypdf import PdfReader

TOTAL_PONTOS = 22
CONDICAO = re.compile(r"\b(IMPR[OÓ0]PRIO|PR[OÓ0]PRIO)\b")
DATA_COLETA = re.compile(r"[uú]ltima\s+coleta\s*(\d{2}/\d{2}/\d{4})", re.IGNORECASE)
PERIODO = re.compile(r"per[ií]odo\s+de\s+(\d{2}/\d{2}/\d{4})\s+a\s+(\d{2}/\d{2}/\d{4})", re.IGNORECASE)
QUALQUER_DATA = re.compile(r"\b(\d{2}/\d{2}/20\d{2})\b")


class LaudoIlegivel(ValueError):
    """O PDF não tem as 22 condições ou a data da coleta."""


@dataclass
class Laudo:
    data_coleta: date
    condicoes: dict[str, str]  # "P01" -> "Próprio" ou "Impróprio"
    metodo: str  # "texto" ou "OCR"
    inicio_monitoramento: date | None = None


def _data(texto: str) -> date:
    return datetime.strptime(texto, "%d/%m/%Y").date()


def _texto_pdf(caminho: Path) -> str:
    return "\n".join(pagina.extract_text() or "" for pagina in PdfReader(caminho).pages)


def _texto_ocr(caminho: Path) -> str:
    """Converte as páginas em imagem e aplica OCR em português (precisa de pdftoppm e tesseract)."""
    if not shutil.which("pdftoppm") or not shutil.which("tesseract"):
        raise LaudoIlegivel("Laudo escaneado: instale o poppler (pdftoppm) e o tesseract com o idioma por.")
    with tempfile.TemporaryDirectory() as pasta:
        subprocess.run(["pdftoppm", "-r", "200", "-png", str(caminho), f"{pasta}/p"], check=True)
        textos = []
        for imagem in sorted(Path(pasta).glob("p-*.png")):
            saida = subprocess.run(["tesseract", str(imagem), "-", "-l", "por", "--psm", "6"],
                                   check=True, capture_output=True, text=True)
            textos.append(saida.stdout)
    return "\n".join(textos)


def interpretar(texto: str, metodo: str) -> Laudo:
    """Extrai a data da coleta e a condição dos 22 pontos, na ordem em que aparecem na tabela."""
    achadas = CONDICAO.findall(texto.upper())
    if len(achadas) != TOTAL_PONTOS:
        raise LaudoIlegivel(f"Foram encontradas {len(achadas)} condições; o laudo tem {TOTAL_PONTOS} pontos.")
    coleta = DATA_COLETA.search(texto)
    periodo = PERIODO.search(texto)
    if coleta:
        data_coleta = _data(coleta.group(1))
    elif periodo:
        data_coleta = _data(periodo.group(2))
    else:
        datas = QUALQUER_DATA.findall(texto)
        if not datas:
            raise LaudoIlegivel("Data da coleta não encontrada.")
        data_coleta = _data(datas[0])
    condicoes = {f"P{i:02d}": ("Impróprio" if c.startswith("IM") else "Próprio") for i, c in enumerate(achadas, 1)}
    inicio = _data(periodo.group(1)) if periodo else None
    return Laudo(data_coleta, condicoes, metodo, inicio)


def ler_laudo(caminho: str | Path) -> Laudo:
    """Tenta primeiro o texto do PDF; se não houver a tabela, usa OCR."""
    caminho = Path(caminho)
    texto = _texto_pdf(caminho)
    if len(CONDICAO.findall(texto.upper())) == TOTAL_PONTOS:
        return interpretar(texto, "texto")
    return interpretar(_texto_ocr(caminho), "OCR")

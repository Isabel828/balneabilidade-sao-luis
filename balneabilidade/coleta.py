"""Baixa os laudos novos do site da SEMA-MA, lê cada um e atualiza o histórico.

Uso: python -m balneabilidade.coleta [--limite N]
"""

import argparse
import csv
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from balneabilidade.leitor import LaudoIlegivel, ler_laudo

PAGINA = "https://www.sema.ma.gov.br/laudos-de-balneabilidade"
RAIZ = Path(__file__).resolve().parent.parent
HISTORICO = RAIZ / "dados" / "historico.csv"
PROCESSADOS = RAIZ / "dados" / "laudos_processados.csv"
CABECALHO_HISTORICO = ["data_coleta", "ponto", "condicao", "metodo", "url"]
CABECALHO_PROCESSADOS = ["url", "situacao", "data_coleta", "detalhe", "processado_em"]
AGENTE = "Mozilla/5.0 (projeto de portfolio; balneabilidade-sao-luis)"


def listar_pdfs(html: str, base: str = PAGINA) -> list[str]:
    """Links para PDFs hospedados no próprio site da SEMA, sem repetir, na ordem da página."""
    vistos, urls = set(), []
    for href in re.findall(r'href="([^"]+?\.pdf)"', html, flags=re.IGNORECASE):
        url = urllib.parse.urljoin(base, href.replace("&amp;", "&"))
        if urllib.parse.urlparse(url).netloc.endswith("sema.ma.gov.br") and url not in vistos:
            vistos.add(url)
            urls.append(url)
    return urls


def _baixar(url: str, tentativas: int = 3) -> bytes:
    """O site às vezes derruba a conexão: tenta de novo com espera crescente."""
    pedido = urllib.request.Request(urllib.parse.quote(url, safe=":/?=&%~()"), headers={"User-Agent": AGENTE})
    for tentativa in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(pedido, timeout=60) as resposta:
                return resposta.read()
        except Exception:
            if tentativa == tentativas:
                raise
            time.sleep(5 * tentativa)
    raise RuntimeError("não alcançado")


def _ler_csv(caminho: Path) -> list[dict]:
    if not caminho.exists():
        return []
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def _gravar_csv(caminho: Path, linhas: list[dict], cabecalho: list[str]) -> None:
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=cabecalho)
        escritor.writeheader()
        escritor.writerows(linhas)


def registrar(url: str, caminho_pdf: Path, historico: list[dict], processados: list[dict]) -> str:
    """Lê um PDF e acrescenta as 22 linhas ao histórico. Devolve a situação."""
    hoje = date.today().isoformat()
    try:
        laudo = ler_laudo(caminho_pdf)
    except Exception as erro:  # PDF corrompido, ilegível ou fora do padrão: registra e segue
        detalhe = str(erro) if isinstance(erro, LaudoIlegivel) else f"{type(erro).__name__}: {erro}"
        processados.append({"url": url, "situacao": "ilegivel", "data_coleta": "", "detalhe": detalhe[:200],
                            "processado_em": hoje})
        return "ilegivel"
    for ponto, condicao in laudo.condicoes.items():
        historico.append({"data_coleta": laudo.data_coleta.isoformat(), "ponto": ponto, "condicao": condicao,
                          "metodo": laudo.metodo, "url": url})
    processados.append({"url": url, "situacao": "ok", "data_coleta": laudo.data_coleta.isoformat(),
                        "detalhe": laudo.metodo, "processado_em": hoje})
    return "ok"


def _salvar(historico: list[dict], processados: list[dict]) -> None:
    historico.sort(key=lambda linha: (linha["data_coleta"], linha["ponto"]))
    _gravar_csv(HISTORICO, historico, CABECALHO_HISTORICO)
    _gravar_csv(PROCESSADOS, processados, CABECALHO_PROCESSADOS)


def atualizar(limite: int | None = None) -> None:
    historico, processados = _ler_csv(HISTORICO), _ler_csv(PROCESSADOS)
    # laudos lidos ou ilegíveis não são baixados de novo; os que deram erro de download são tentados outra vez
    ja_vistos = {linha["url"] for linha in processados if linha["situacao"] in ("ok", "ilegivel")}
    processados = [linha for linha in processados if linha["situacao"] in ("ok", "ilegivel")]
    html = _baixar(PAGINA).decode("utf-8", errors="replace")
    novos = [url for url in listar_pdfs(html) if url not in ja_vistos]
    if limite:
        novos = novos[:limite]
    print(f"{len(novos)} laudos novos para processar")
    contagem = {"ok": 0, "ilegivel": 0, "erro": 0}
    for numero, url in enumerate(novos, start=1):
        try:
            conteudo = _baixar(url)
            if not conteudo.startswith(b"%PDF"):
                raise ValueError("o link não devolveu um PDF")
        except Exception as erro:  # link quebrado no site: registra e segue
            processados.append({"url": url, "situacao": "erro", "data_coleta": "", "detalhe": str(erro)[:200],
                                "processado_em": date.today().isoformat()})
            contagem["erro"] += 1
            continue
        with tempfile.NamedTemporaryFile(suffix=".pdf") as arquivo:
            arquivo.write(conteudo)
            arquivo.flush()
            contagem[registrar(url, Path(arquivo.name), historico, processados)] += 1
        if numero % 10 == 0:
            _salvar(historico, processados)  # guarda o progresso no meio do caminho
        time.sleep(2)  # não sobrecarregar o site
    _salvar(historico, processados)
    print(f"Lidos: {contagem['ok']} · ilegíveis: {contagem['ilegivel']} · com erro de download: {contagem['erro']}")


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("--limite", type=int, help="processa no máximo N laudos novos")
    sys.exit(atualizar(argumentos.parse_args().limite))

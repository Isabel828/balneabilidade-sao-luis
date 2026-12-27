# Balneabilidade das Praias da Grande São Luís

**Histórico e painel da qualidade da água das praias, a partir dos laudos oficiais da SEMA-MA**

`Python 3.12` · `OCR (Tesseract)` · `pandas` · `Streamlit` · `GitHub Actions` · `7 testes automatizados`

A Secretaria de Meio Ambiente do Maranhão (SEMA-MA) publica toda semana um laudo em PDF dizendo quais dos 22 pontos das praias da Grande São Luís estão próprios ou impróprios para banho. Cada laudo mostra só a semana atual, e alguns são imagens escaneadas. Este projeto baixa todos os laudos, lê cada um (com OCR quando é imagem), monta um histórico e mostra num painel quais praias costumam estar próprias e quais vivem impróprias.

<img src="docs/historico.png" alt="Condição de cada ponto de praia em cada laudo" width="820">

## Sumário

- [Problema](#problema)
- [Como resolve](#como-resolve)
- [Resultados](#resultados)
- [Painel](#painel)
- [Tecnologias](#tecnologias)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Instalação e execução](#instalação-e-execução)
- [Modelo de dados](#modelo-de-dados)
- [Regras de leitura](#regras-de-leitura)
- [Decisões técnicas](#decisões-técnicas)
- [Testes automatizados](#testes-automatizados)
- [Limitações](#limitações)
- [Fonte dos dados e licença](#fonte-dos-dados-e-licença)

## Problema

- Os laudos saem um por semana, em PDF, numa lista longa: não há como ver o histórico de uma praia.
- Parte dos PDFs é imagem escaneada, sem texto para copiar.
- Quem vai à praia, quem tem barraca e quem cobra saneamento não consegue responder perguntas simples, como "esse ponto costuma estar próprio?" ou "há quantas semanas está impróprio?".

## Como resolve

1. **Coleta:** lê a página de laudos da SEMA, encontra os links dos PDFs e baixa só os que ainda não foram processados.
2. **Leitura:** extrai o texto do PDF. Se o laudo for uma imagem, converte as páginas e aplica OCR em português.
3. **Validação:** aceita o laudo só se encontrar a data da coleta e exatamente 22 condições, uma por ponto, na ordem da tabela. Laudos fora disso ficam registrados como ilegíveis, sem entrar no histórico.
4. **Histórico:** guarda uma linha por ponto e por laudo em `dados/historico.csv`.
5. **Atualização automática:** um workflow do GitHub Actions repete tudo toda terça-feira e salva os dados novos no repositório.
6. **Painel:** mapa dos 22 pontos com a condição mais recente, ranking das praias e evolução ao longo do tempo.

## Resultados

Com 207 laudos lidos automaticamente, de mar/2022 a dez/2026 (44 linhas vieram de laudos escaneados, lidos por OCR):

1. **A chuva manda na balneabilidade.** De fevereiro a junho, época de chuvas em São Luís, só 27% a 39% dos pontos ficam próprios, em média. De setembro a dezembro, são 73% a 86%. Em 2022, houve laudos seguidos com nenhum dos 22 pontos próprio, de maio a julho.
2. **São Marcos é a praia mais crítica.** O ponto P08 (em frente à Banca de Jornal da Litorânea) esteve próprio em só 10,6% dos laudos, e o P07 (prédio do Heliporto) em 23,7%. O P07 está impróprio há 23 laudos seguidos.
3. **As praias mais urbanas de São Luís são as piores.** São Marcos (34,6% de laudos próprios), Ponta d'Areia (45,1%) e Olho d'Água (52,5%) ficam abaixo das praias de Raposa, Paço do Lumiar e São José de Ribamar, que vão de 65% a 88%.
4. **O Mangue Seco, na Raposa, é o ponto mais estável:** próprio em 87,9% dos laudos.

<img src="docs/sazonalidade.png" alt="Percentual de pontos próprios por mês do ano" width="820">

Os resultados acima são do histórico disponível em dez/2026 e mudam a cada coleta semanal.

## Painel

```bash
streamlit run app.py
```

| Seção | O que mostra |
|---|---|
| Indicadores | Pontos próprios no último laudo, data da coleta e ponto com mais laudos impróprios |
| Mapa | Os 22 pontos em verde (próprio) ou laranja (impróprio), com a referência de cada um |
| Por praia | Percentual de laudos próprios de cada praia e município |
| Pontos próprios por laudo | Quantos dos 22 pontos estavam próprios em cada semana |
| Por ponto | Condição atual, há quantos laudos está nela e percentual histórico de laudos próprios |

<img src="docs/painel.png" alt="Painel com indicadores, ranking das praias e evolução semanal" width="820">

O mapa com os 22 pontos aparece logo abaixo dos indicadores quando o painel roda no seu computador.

## Tecnologias

| Tecnologia | Uso |
|---|---|
| pypdf | Texto dos laudos digitais |
| Tesseract e Poppler | OCR dos laudos escaneados |
| pandas | Histórico e indicadores |
| Streamlit e pydeck | Painel e mapa |
| matplotlib | Gráfico do histórico |
| GitHub Actions | Coleta semanal automática e testes |

## Estrutura do projeto

```
balneabilidade-sao-luis/
├── balneabilidade/
│   ├── leitor.py       # Lê um laudo (texto ou OCR) e valida as 22 condições
│   ├── coleta.py       # Encontra e baixa os laudos novos e atualiza o histórico
│   ├── analise.py      # Indicadores por ponto, por praia e no tempo
│   └── graficos.py     # Gera docs/historico.png
├── app.py              # Painel
├── dados/
│   ├── pontos.csv                # Os 22 pontos: praia, município, referência e coordenadas
│   ├── historico.csv             # Condição de cada ponto em cada laudo
│   └── laudos_processados.csv    # Laudos já lidos, ilegíveis ou com erro de download
├── testes/
│   ├── amostras/                 # Um laudo com texto e um escaneado
│   └── test_balneabilidade.py
└── .github/workflows/            # CI e atualização semanal
```

## Instalação e execução

Requisitos: Python 3.10+, e para os laudos escaneados, Tesseract com o idioma português e Poppler.

```bash
git clone https://github.com/Isabel828/balneabilidade-sao-luis.git
cd balneabilidade-sao-luis
pip install -r requirements.txt
python -m balneabilidade.coleta      # baixa e lê os laudos novos
python -m balneabilidade.graficos    # atualiza o gráfico do histórico
streamlit run app.py
```

No Linux: `sudo apt install tesseract-ocr tesseract-ocr-por poppler-utils`. No Windows, instale o Tesseract (com o idioma português) e o Poppler e adicione os dois ao PATH.

## Modelo de dados

**`dados/historico.csv`**

| Coluna | Descrição |
|---|---|
| `data_coleta` | Data da última coleta informada no laudo |
| `ponto` | Código do ponto, de P01 a P22 |
| `condicao` | Próprio ou Impróprio |
| `metodo` | texto ou OCR |
| `url` | Endereço do laudo no site da SEMA |

**`dados/pontos.csv`**: código, praia, município, referência e coordenadas (convertidas de graus, minutos e segundos para decimal).

## Regras de leitura

| Situação | Tratamento |
|---|---|
| PDF com a tabela em texto | Leitura direta do texto |
| PDF escaneado | OCR em português, 200 dpi |
| Número de condições diferente de 22 | Laudo marcado como ilegível |
| Sem "Data da última coleta" | Usa a data final do período de monitoramento |
| Falha de download | Três tentativas com espera crescente; se ainda falhar, fica como erro e é tentado de novo na próxima execução |
| Dois laudos com a mesma data de coleta | Vale o último processado |

O critério de próprio ou impróprio é o da Resolução CONAMA nº 274/2000, aplicado pela SEMA.

## Decisões técnicas

| Decisão | Motivo |
|---|---|
| Validação pelas 22 condições | O OCR pode errar; é melhor deixar um laudo de fora do que gravar uma condição trocada |
| Condições lidas na ordem da tabela | A ordem P01 a P22 é a mesma em todos os laudos, o que dispensa ler o código de cada linha no OCR |
| Registro dos laudos processados | Cada execução baixa só o que é novo e não sobrecarrega o site |
| Coleta no GitHub Actions | O histórico se atualiza sozinho, sem depender de um computador ligado |

## Testes automatizados

```bash
python -m pytest
```

Os 7 testes conferem: leitura de um laudo com texto, leitura de um laudo escaneado por OCR, recusa de laudo incompleto, PDF corrompido registrado como ilegível, extração dos links de PDF da página (com links repetidos, externos e do Google Drive), indicadores por ponto e indicadores por praia e no tempo.

## Limitações

- Laudos publicados como link do Google Drive (parte de 2023) não são baixados.
- O OCR depende da qualidade da digitalização; laudos com imagem ruim ficam registrados como ilegíveis.
- O laudo informa só próprio ou impróprio, não a contagem de bactérias, então não dá para ver se um ponto está perto do limite.
- A condição vale para a semana da coleta. Depois de chuva, a SEMA recomenda evitar o banho por 24 horas mesmo em pontos próprios.

## Fonte dos dados e licença

Laudos de balneabilidade da [Secretaria de Estado do Meio Ambiente e Recursos Naturais do Maranhão](https://www.sema.ma.gov.br/laudos-de-balneabilidade). O conteúdo do portal é publicado sob a licença Creative Commons Atribuição 4.0. Este projeto não tem vínculo com a SEMA.

Código sob a licença MIT.

## Autora

**Isabel Conceição Sousa** · [LinkedIn](https://www.linkedin.com/in/isabel-sousa-49b588197/) · [GitHub](https://github.com/Isabel828) · [Portfólio](https://isabel828.github.io)

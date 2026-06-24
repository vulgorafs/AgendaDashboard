"""
calendar_loader.py
Carrega eventos do Google Calendar de três fontes:
  1. Arquivo .ics (exportado do Google Calendar)
  2. Arquivo JSON (exportado via Google Takeout ou API)
  3. Dados de demonstração gerados sinteticamente
"""

# pandas: estrutura de tabela (DataFrame) usada para guardar os eventos.
import pandas as pd
# numpy: usado aqui só para gerar números aleatórios com distribuição
# de Poisson (quantidade de eventos por dia) de forma mais realista.
import numpy as np
# json: para ler arquivos .json (formato de texto estruturado).
import json
# re: expressões regulares (não chegou a ser usado de fato neste arquivo,
# mas foi importado para eventual uso).
import re
# datetime/timedelta: para trabalhar com datas e somar/subtrair dias,
# horas, minutos etc.
from datetime import datetime, timedelta
# random: para sortear valores aleatórios (usado na geração dos dados demo).
import random


# ── ICS Parser ─────────────────────────────────────────────────────────────────
# Um arquivo .ics é um arquivo de texto simples no formato "iCalendar".
# Ele não é JSON nem CSV — tem seu próprio formato de "CHAVE:VALOR" por linha,
# com blocos demarcados por BEGIN:VEVENT / END:VEVENT para cada evento.
# As funções abaixo fazem a leitura manual (sem biblioteca externa) desse formato.

def parse_ics_datetime(value: str) -> datetime | None:
    """
    Converte uma data/hora no formato usado pelo .ics (ex: "20250115T140000Z")
    para um objeto datetime do Python. Se não conseguir converter em nenhum
    dos formatos conhecidos, devolve None.
    """
    # Datas no .ics podem vir com parâmetros extras depois de ";", como
    # "TZID=America/Sao_Paulo;20250115T140000". Aqui descartamos tudo que
    # vem depois do primeiro ";", mantendo só a parte da data/hora em si.
    value = value.split(";")[0]

    # Lista de formatos possíveis que o valor pode ter:
    # - "%Y%m%dT%H%M%SZ" → data e hora em UTC (termina com Z), ex: 20250115T140000Z
    # - "%Y%m%dT%H%M%S"  → data e hora sem fuso explícito
    # - "%Y%m%d"         → só a data (evento de dia inteiro), ex: 20250115
    formats = ["%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d"]

    # Tenta converter usando cada formato, um por um.
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            # Se esse formato não bateu com o valor, ignora o erro e tenta
            # o próximo formato da lista.
            continue

    # Se nenhum formato funcionou, retorna None (data inválida/desconhecida).
    return None


def load_ics(path: str | None = None, ics_string: str | None = None) -> pd.DataFrame:
    """
    Lê um arquivo .ics (por caminho de arquivo OU por conteúdo já em string)
    e devolve um DataFrame com as colunas: title, start, end, description, location.
    """
    # Se foi passado um CAMINHO de arquivo, abrimos e lemos o conteúdo dele.
    if path:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    else:
        # Caso contrário, assumimos que o conteúdo já foi passado diretamente
        # como texto (isso é usado, por exemplo, quando o usuário faz upload
        # do arquivo pelo navegador, sem salvar em disco).
        content = ics_string

    # Lista que vai acumular um dicionário para cada evento encontrado.
    events = []
    # Dicionário temporário com os dados do evento que está sendo lido agora.
    current = {}
    # Flag que indica se estamos "dentro" de um bloco BEGIN:VEVENT...END:VEVENT.
    inside_event = False

    # Percorre o conteúdo do arquivo linha por linha.
    for line in content.splitlines():
        # .strip() remove espaços/quebras de linha extras no início/fim.
        line = line.strip()

        if line == "BEGIN:VEVENT":
            # Início de um novo evento: começamos a "escutar" as próximas
            # linhas e zeramos o dicionário temporário.
            inside_event = True
            current = {}
        elif line == "END:VEVENT":
            # Fim do evento atual: paramos de "escutar" e, se o dicionário
            # tiver algum dado, adicionamos ele à lista de eventos.
            inside_event = False
            if current:
                events.append(current)
        elif inside_event:
            # Estamos dentro de um evento — cada linha aqui é "CHAVE:VALOR"
            # (ex: "SUMMARY:Reunião de equipe").
            if ":" in line:
                # .partition(":") separa a linha em 3 partes: o que vem antes
                # do ":", o próprio ":" e o que vem depois. Usamos "_" para
                # descartar a parte do meio (o separador), que não precisamos.
                key, _, value = line.partition(":")

                # Algumas chaves vêm com parâmetros, ex: "DTSTART;TZID=...".
                # Aqui pegamos só a parte antes do ";" (o nome real da chave).
                key = key.split(";")[0]

                # Mapeia cada chave do formato .ics para o nome de coluna
                # que vamos usar no nosso DataFrame:
                if key == "SUMMARY":
                    current["title"] = value
                elif key == "DTSTART":
                    current["start"] = parse_ics_datetime(value)
                elif key == "DTEND":
                    current["end"] = parse_ics_datetime(value)
                elif key == "DESCRIPTION":
                    # No .ics, quebras de linha dentro da descrição são
                    # escritas como "\\n" (barra invertida + n). Aqui
                    # convertemos isso de volta para uma quebra de linha real.
                    current["description"] = value.replace("\\n", "\n")
                elif key == "LOCATION":
                    current["location"] = value

    # Transforma a lista de dicionários (um por evento) em um DataFrame.
    df = pd.DataFrame(events)

    # Se não encontramos nenhum evento, devolve uma tabela vazia já com as
    # colunas certas (evita erros depois no resto do programa).
    if df.empty:
        return _empty_df()

    # Garante que a coluna "title" existe; se um evento não tiver título,
    # usa "Sem título" como valor padrão. .fillna() troca valores vazios
    # (NaN) por esse texto padrão também.
    df["title"] = df.get("title", "Sem título").fillna("Sem título")

    # Converte a coluna "start" (que está como texto/datetime do Python)
    # para o tipo de data nativo do pandas (facilita cálculos depois).
    df["start"] = pd.to_datetime(df.get("start"))

    # Se não houver coluna "end", usamos a própria data de início como fim
    # (evento sem duração definida).
    df["end"] = pd.to_datetime(df.get("end", df["start"]))

    # Preenche descrição e local vazios com string vazia em vez de NaN.
    df["description"] = df.get("description", "").fillna("")
    df["location"] = df.get("location", "").fillna("")

    # Remove linhas onde a data de início não pôde ser interpretada
    # (ou seja, ficou nula/NaN).
    df = df.dropna(subset=["start"])

    # Devolve só as colunas que nos interessam, na ordem certa.
    return df[["title", "start", "end", "description", "location"]]


# ── JSON / Takeout Parser ──────────────────────────────────────────────────────

def load_json(path: str) -> pd.DataFrame:
    """
    Lê um arquivo JSON exportado do Google Calendar (via API ou Google
    Takeout) e devolve um DataFrame no mesmo formato usado pelo restante
    do programa (title, start, end, description, location).
    """
    # Abre e decodifica o conteúdo JSON do arquivo para estruturas Python
    # (listas e dicionários).
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    # O JSON pode vir em formatos diferentes:
    # 1) Uma lista direta de eventos: [ {...}, {...} ]
    # 2) Um objeto com a chave "items": { "items": [ {...}, {...} ] }
    # 3) Um único evento solto: { ... } (sem lista)
    # Este bloco normaliza tudo para sempre termos uma lista chamada "items".
    if isinstance(data, list):
        items = data
    elif "items" in data:
        items = data["items"]
    else:
        items = [data]

    # Lista que vai acumular um dicionário "limpo" por evento, já no formato
    # que usamos internamente (title, start, end, description, location).
    rows = []
    for item in items:
        # No formato do Google Calendar, "start" e "end" são objetos, não
        # strings diretas. Eles podem ter "dateTime" (evento com hora) ou
        # "date" (evento de dia inteiro, sem hora). Usamos {} como valor
        # padrão caso a chave não exista, para não dar erro no próximo passo.
        start_raw = item.get("start", {})
        end_raw = item.get("end", {})

        # Tenta pegar "dateTime" primeiro; se não existir, usa "date";
        # se nenhum dos dois existir, usa string vazia.
        start = start_raw.get("dateTime") or start_raw.get("date", "")
        end = end_raw.get("dateTime") or end_raw.get("date", "")

        rows.append({
            "title": item.get("summary", "Sem título"),
            "start": start,
            "end": end,
            "description": item.get("description", ""),
            "location": item.get("location", ""),
        })

    # Converte a lista de dicionários em um DataFrame.
    df = pd.DataFrame(rows)
    if df.empty:
        return _empty_df()

    # Converte as colunas de texto de data para datas reais do pandas.
    # utc=True trata os valores como UTC; depois .dt.tz_localize(None)
    # remove a informação de fuso horário (deixa a data "sem fuso", para
    # ficar compatível com o resto do código que não trabalha com timezone).
    # errors="coerce" faz com que datas inválidas virem NaN em vez de
    # quebrar o programa com um erro.
    df["start"] = pd.to_datetime(df["start"], utc=True, errors="coerce").dt.tz_localize(None)
    df["end"] = pd.to_datetime(df["end"], utc=True, errors="coerce").dt.tz_localize(None)

    # Remove eventos cuja data de início não pôde ser interpretada.
    df = df.dropna(subset=["start"])
    return df


# ── Public API ─────────────────────────────────────────────────────────────────
# Esta é a função "porta de entrada" usada pelo resto do programa (app.py).
# Com base em quais argumentos foram passados, ela decide qual fonte de
# dados usar.

def load_calendar_data(
    ics_path: str | None = None,
    ics_string: str | None = None,
    json_path: str | None = None,
) -> pd.DataFrame:
    # Se foi passado um caminho de .ics OU o conteúdo de um .ics como texto,
    # carregamos pelo parser de ICS.
    if ics_path or ics_string:
        return load_ics(path=ics_path, ics_string=ics_string)
    # Se foi passado um caminho de JSON, carregamos pelo parser de JSON.
    if json_path:
        return load_json(json_path)
    # Se nada foi passado, caímos no modo de demonstração (dados fictícios).
    return get_demo_data()


def _empty_df() -> pd.DataFrame:
    """Cria um DataFrame vazio, mas já com as colunas certas definidas —
    assim o resto do código pode usar df["title"], df["start"] etc. sem
    quebrar, mesmo que não haja nenhuma linha de dado."""
    return pd.DataFrame(columns=["title", "start", "end", "description", "location"])


# ── Demo Data Generator ────────────────────────────────────────────────────────
# Estrutura de exemplos de títulos de eventos por categoria, usada só para
# gerar dados FALSOS (de demonstração) quando o usuário ainda não carregou
# nenhum arquivo real.
DEMO_EVENTS = {
    "Consultas Médicas": [
        "Consulta cardiologista", "Exame de sangue", "Dentista — limpeza",
        "Retorno dermatologia", "Consulta clínico geral", "Exame de vista",
        "Fisioterapia", "Consulta nutricionista", "Ultrassonografia",
    ],
    "Trabalho": [
        "Reunião de equipe", "1:1 com o líder", "Revisão de sprint",
        "Apresentação para cliente", "Call de alinhamento", "Daily standup",
        "Planejamento Q3", "Entrevista candidato", "Review de código",
        "Workshop design", "Retrospectiva", "Demo day",
    ],
    "Tarefas/Entregas": [
        "Entrega relatório mensal", "Prazo proposta comercial",
        "Deadline projeto X", "Enviar documentos RH", "Pagar boleto IPTU",
        "Renovar CNH", "Declaração IR", "Entrega TCC", "Prazo inscrição",
    ],
    "Pessoal": [
        "Academia — treino A", "Corrida no parque", "Meditação",
        "Leitura noturna", "Diário semanal", "Yoga", "Pilates",
        "Natação", "Musculação",
    ],
    "Social/Lazer": [
        "Jantar com amigos", "Aniversário da Maria", "Cinema",
        "Churrasco na casa do João", "Happy hour", "Show de rock",
        "Viagem de fim de semana", "Almoço familiar", "Casamento dos primos",
    ],
    "Estudo": [
        "Aula de inglês", "Curso Python online", "Estudo certificação AWS",
        "Leitura artigo técnico", "Revisão para prova", "Mentoria",
        "Webinar Machine Learning", "Workshop Figma",
    ],
}


def get_demo_data(n_months: int = 18) -> pd.DataFrame:
    """
    Gera uma tabela de eventos FICTÍCIOS, espalhados pelos últimos
    'n_months' meses, simulando um calendário real (mais eventos em dias
    de semana, menos em finais de semana, categorias com pesos diferentes).
    """
    # random.seed / np.random.seed fixam a "semente" do gerador aleatório.
    # Isso garante que, toda vez que rodarmos esta função, os mesmos números
    # "aleatórios" sejam sorteados — ou seja, os dados demo são sempre os
    # mesmos entre execuções (resultado reprodutível, útil para testes).
    random.seed(42)
    np.random.seed(42)

    # Data final do período: o momento atual (agora).
    end_date = datetime.now()
    # Data inicial: 'n_months' meses atrás (aproximando cada mês a 30 dias).
    start_date = end_date - timedelta(days=n_months * 30)

    # Lista que vai acumular um dicionário por evento gerado.
    rows = []

    # 'current' é o "dia" que estamos processando no loop; começa na data
    # inicial e vai avançando dia a dia até chegar na data final.
    current = start_date
    while current <= end_date:
        # weekday() devolve 0=segunda ... 6=domingo. >= 5 significa
        # sábado ou domingo (fim de semana).
        is_weekend = current.weekday() >= 5

        # Sorteia quantos eventos esse dia vai ter, usando uma distribuição
        # de Poisson (gera números inteiros não-negativos, concentrados perto
        # da média informada). Em finais de semana, a média é menor (1.2
        # eventos) do que em dias de semana (2.5 eventos) — simulando uma
        # agenda mais cheia durante a semana de trabalho.
        n_events = np.random.poisson(1.2 if is_weekend else 2.5)

        # Para cada evento sorteado para esse dia...
        for _ in range(n_events):
            # Sorteia uma categoria, com pesos diferentes (probabilidades):
            # "Trabalho" tem peso 0.35 (mais comum), "Consultas Médicas"
            # tem peso 0.08 (mais raro), etc. A ordem dos pesos corresponde
            # à ordem das chaves do dicionário DEMO_EVENTS.
            cat = random.choices(
                list(DEMO_EVENTS.keys()),
                weights=[0.08, 0.35, 0.15, 0.18, 0.12, 0.12],
            )[0]  # random.choices devolve uma LISTA com 1 item; [0] pega esse item.

            # Sorteia um título de evento dentro da categoria escolhida.
            title = random.choice(DEMO_EVENTS[cat])

            # Sorteia um horário de início entre 7h e 20h, em minutos
            # "redondos" (0, 15, 30 ou 45).
            hour = random.randint(7, 20)
            # Sorteia uma duração entre as opções mais comuns (em minutos).
            duration = random.choice([30, 45, 60, 90, 120])

            # Monta a data/hora de início substituindo a hora e o minuto
            # no dia "current" que estamos processando.
            start_dt = current.replace(hour=hour, minute=random.choice([0, 15, 30, 45]))
            # A data/hora de término é o início + a duração sorteada.
            end_dt = start_dt + timedelta(minutes=duration)

            # Adiciona o evento gerado à lista de linhas. "_hint_category"
            # é uma coluna especial que diz ao categorizer.py qual categoria
            # usar diretamente, sem precisar adivinhar por palavras-chave.
            rows.append({
                "title": title,
                "start": start_dt,
                "end": end_dt,
                "description": "",
                "location": "",
                "_hint_category": cat,
            })

        # Avança para o próximo dia e repete o processo.
        current += timedelta(days=1)

    # Transforma a lista de eventos gerados em um DataFrame e devolve.
    df = pd.DataFrame(rows)
    return df

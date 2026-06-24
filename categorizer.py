"""
categorizer.py
Categoriza eventos automaticamente por palavras-chave no título/descrição.
Você pode editar DEFAULT_CATEGORIES para adicionar suas próprias regras.
"""

# 're' é o módulo de expressões regulares do Python — usamos para procurar
# palavras-chave dentro do texto do evento (título + descrição).
import re

# 'pandas' é a biblioteca usada para manipular tabelas de dados (DataFrame).
# Aqui ela é usada só para o "type hint" da função (indicar que o parâmetro
# e o retorno são um DataFrame), e para percorrer as linhas da tabela.
import pandas as pd


# ── Edite aqui para personalizar suas categorias ──────────────────────────────
# Este é o "dicionário" (mapa chave → valor) que define as regras de categorização.
# Cada CHAVE é o nome da categoria (ex: "Trabalho").
# Cada VALOR é uma LISTA de palavras-chave que, se encontradas no texto do evento,
# fazem esse evento ser classificado naquela categoria.
DEFAULT_CATEGORIES = {
    # Categoria "Consultas Médicas": qualquer evento que contenha uma destas
    # palavras (médico, dentista, exame, etc.) cai aqui.
    "Consultas Médicas": [
        "médico", "medico", "doutor", "dr.", "dra.", "consulta", "dentista",
        "exame", "fisioterapia", "nutricionista", "psicólogo", "psicologia",
        "cardio", "dermat", "oftalmo", "ortoped", "ultrassom", "raio-x",
        "cirurgia", "internação", "hospital", "clínica", "clinica",
        "vacina", "check-up", "checkup",
    ],
    # Categoria "Trabalho": reuniões, calls, sprints, entrevistas, etc.
    "Trabalho": [
        "reunião", "reuniao", "meeting", "call", "daily", "standup",
        "sprint", "review", "demo", "apresentação", "apresentacao",
        "cliente", "proposta", "entrevista", "onboarding", "1:1", "one-on-one",
        "workshop", "treinamento", "capacitação", "capacitacao", "projeto",
        "planning", "retro", "retrospectiva", "alinhamento",
    ],
    # Categoria "Tarefas/Entregas": prazos, pagamentos, entregas burocráticas.
    "Tarefas/Entregas": [
        "deadline", "prazo", "entrega", "enviar", "pagar", "boleto",
        "declaração", "declaracao", "imposto", "ir ", "renovar", "protocolo",
        "inscrição", "inscricao", "submeter", "submissão",
    ],
    # Categoria "Pessoal": cuidados pessoais, exercícios, hábitos.
    "Pessoal": [
        "academia", "treino", "corrida", "caminhada", "pilates", "yoga",
        "natação", "natacao", "musculação", "musculacao", "ginástica",
        "meditação", "meditacao", "diário", "diario", "leitura", "spa",
    ],
    # Categoria "Social/Lazer": festas, jantares, viagens, eventos sociais.
    "Social/Lazer": [
        "aniversário", "aniversario", "festa", "jantar", "almoço", "almoco",
        "churrasco", "happy hour", "cinema", "teatro", "show", "concerto",
        "casamento", "formatura", "viagem", "passeio", "amigos", "família",
        "familia", "confraternização",
    ],
    # Categoria "Estudo": aulas, cursos, provas, certificações.
    "Estudo": [
        "aula", "curso", "estudo", "prova", "vestibular", "faculdade",
        "universidade", "webinar", "palestra", "mentoria", "coaching",
        "certificação", "certificacao", "inglês", "ingles", "idioma",
    ],
}


def categorize_events(df: pd.DataFrame) -> pd.DataFrame:
    """
    Função principal do arquivo: recebe uma tabela (DataFrame) de eventos
    e devolve a MESMA tabela, mas com uma coluna nova chamada "category"
    preenchida com o nome da categoria de cada evento.
    """
    # Fazemos uma cópia do DataFrame recebido. Isso evita modificar por engano
    # a tabela original que está sendo usada em outro lugar do programa
    # (boa prática ao trabalhar com pandas: evitar "side effects" inesperados).
    df = df.copy()

    # Os dados de DEMONSTRAÇÃO (gerados por get_demo_data, em calendar_loader.py)
    # já vêm com uma coluna "_hint_category" — ou seja, a categoria "correta"
    # já foi decidida no momento da geração dos dados fake.
    # Se essa coluna existir, não precisamos rodar a lógica de palavras-chave:
    # apenas copiamos o valor dela direto para a coluna "category".
    if "_hint_category" in df.columns:
        df["category"] = df["_hint_category"]
        # Removemos a coluna auxiliar "_hint_category" pois ela não deve
        # aparecer no resultado final (era só uma "dica" interna).
        df = df.drop(columns=["_hint_category"])
        return df

    # Caso NÃO haja a dica (ex: dados vieram de um arquivo .ics ou .json reais),
    # aplicamos a função _classify_row em CADA LINHA do DataFrame (axis=1 significa
    # "percorrer linha por linha, não coluna por coluna") e guardamos o resultado
    # (a categoria escolhida) na nova coluna "category".
    df["category"] = df.apply(_classify_row, axis=1)
    return df


def _classify_row(row) -> str:
    """
    Recebe UMA linha da tabela (um evento) e devolve o nome da categoria
    encontrada, ou "Outros" se nenhuma palavra-chave bater.
    O "_" no início do nome indica (por convenção) que é uma função interna/
    auxiliar, não pensada para ser chamada de fora deste arquivo.
    """
    # Junta o título e a descrição do evento em um único texto, separados por
    # espaço. Usamos row.get("title", "") para pegar o valor da coluna "title"
    # — e, se ela não existir, usar uma string vazia "" em vez de dar erro.
    # str(...) garante que, mesmo que o valor seja um número ou None, ele seja
    # convertido para texto antes de juntar.
    text = " ".join([
        str(row.get("title", "")),
        str(row.get("description", "")),
    ]).lower()  # .lower() deixa tudo em minúsculas, para a busca não
                # diferenciar "Reunião" de "reunião".

    # Percorre cada categoria do dicionário DEFAULT_CATEGORIES...
    for category, keywords in DEFAULT_CATEGORIES.items():
        # ...e, dentro de cada categoria, percorre cada palavra-chave dela.
        for kw in keywords:
            # re.search procura a palavra-chave dentro do texto.
            # r"\b" é uma "borda de palavra" (word boundary) — garante que,
            # por exemplo, a palavra "ir" não combine com "destino" ou
            # "diretor", só com a palavra "ir" isolada.
            # re.escape(kw.lower()) protege caracteres especiais da palavra-
            # chave (como o ponto em "dr.") para que não sejam interpretados
            # como símbolos de regex.
            if re.search(r"\b" + re.escape(kw.lower()) + r"\b", text):
                # Assim que a PRIMEIRA palavra-chave bater, já retornamos essa
                # categoria — não precisamos continuar procurando nas outras.
                return category

    # Se nenhuma palavra de nenhuma categoria foi encontrada, cai aqui:
    # o evento é classificado como "Outros".
    return "Outros"


def add_category_rule(category: str, keywords: list[str]):
    """
    Função utilitária (não usada automaticamente pelo app, mas disponível
    para quem quiser adicionar regras via código) que adiciona novas
    palavras-chave a uma categoria existente, ou cria a categoria do zero
    se ela ainda não existir no dicionário.
    """
    # Se a categoria ainda não existe no dicionário, cria uma lista vazia
    # para ela antes de adicionar as palavras.
    if category not in DEFAULT_CATEGORIES:
        DEFAULT_CATEGORIES[category] = []
    # .extend() adiciona todos os itens da lista "keywords" à lista já
    # existente da categoria (diferente de .append(), que adicionaria a
    # lista inteira como um único item).
    DEFAULT_CATEGORIES[category].extend(keywords)

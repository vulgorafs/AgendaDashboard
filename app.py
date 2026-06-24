"""
Google Calendar Dashboard
Rode com: python app.py
Acesse em: http://localhost:8050
"""

# ── IMPORTS ──────────────────────────────────────────────────────────────────
# 'dash' é o framework usado para construir o dashboard (cria um site
# interativo controlado por Python, sem precisar escrever HTML/JS na mão).
import dash
# 'dcc' (Dash Core Components) = componentes "avançados" tipo gráfico,
#   seletor de datas, dropdown, upload de arquivo, e os "Store" (memória).
# 'html' = componentes que representam tags HTML simples (div, h1, p, table...).
# 'Input', 'Output', 'State' = usados para declarar os "callbacks" (funções
#   que reagem a cliques/mudanças na tela e atualizam outra parte da tela).
# 'callback_context' = informação sobre QUAL componente disparou o callback
#   que está rodando agora (útil quando vários botões chamam a mesma função).
from dash import dcc, html, Input, Output, State, callback_context
# 'dash_bootstrap_components' fornece componentes prontos com visual do
# Bootstrap (ex: botões — dbc.Button).
import dash_bootstrap_components as dbc
# 'plotly.graph_objects' é a biblioteca usada para desenhar os gráficos
# (linhas, barras, pizza, mapa de calor) que aparecem no dashboard.
import plotly.graph_objects as go
# 'pandas' é a biblioteca de tabelas (DataFrame) — usamos para filtrar,
# agrupar e somar os eventos.
import pandas as pd
# 'os' é usado aqui só para verificar se um arquivo existe no disco
# (os.path.exists).
import os
# 'datetime' não é usado diretamente neste arquivo no momento, mas fica
# disponível para eventuais cálculos de data.
from datetime import datetime
# Importa as funções que carregam os dados de calendário (de outro arquivo
# do projeto: calendar_loader.py).
from calendar_loader import load_calendar_data, get_demo_data
# Importa a função que decide a categoria de cada evento (de categorizer.py).
from categorizer import categorize_events
# 'StringIO' permite tratar uma string Python como se fosse um "arquivo",
# o que o pandas precisa para ler um JSON que já está em memória (e não
# salvo em disco).
from io import StringIO


# ── CRIAÇÃO DO APP ────────────────────────────────────────────────────────────
# Aqui criamos a instância principal do Dash. Tudo (layout, callbacks) vai
# "pendurado" nesse objeto chamado 'app'.
app = dash.Dash(
    __name__,
    # 'external_stylesheets' são folhas de CSS carregadas de fora (via link),
    # neste caso o Bootstrap (estilos prontos) e a fonte Montserrat do Google
    # Fonts (necessária para o navegador conseguir baixar e usar essa fonte).
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        "https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600;700;800&display=swap"
    ],
    title="Agenda Dashboard",          # título que aparece na aba do navegador
    suppress_callback_exceptions=True  # evita erro quando um callback referencia
                                        # um componente que só existe em outra página
)

# CSS embutido diretamente no HTML (não depende da pasta assets/ estar no lugar certo)
# 'app.index_string' substitui o HTML "modelo" que o Dash usa por padrão.
# As partes como {%css%}, {%app_entry%}, {%config%} etc. são "marcadores"
# que o próprio Dash substitui automaticamente pelo conteúdo de verdade
# (CSS carregado, o app renderizado, configuração JS, etc.) — nós só
# adicionamos um bloco <style> extra no meio do <head>.
app.index_string = """<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            /* Força TODOS os elementos da página a usar a fonte Montserrat,
               sobrescrevendo qualquer outra fonte definida em estilos inline
               ou em bibliotecas externas (Plotly, react-dates, Bootstrap). */
            * { font-family: 'Montserrat', sans-serif !important; }

            /* Cada classe abaixo (.theme-dark, .theme-light, .theme-sunset)
               define um conjunto de "CSS variables" (--bg, --surface, etc.).
               Essas variáveis funcionam como "apelidos" para cores — quando
               trocamos a classe do elemento pai (#app-root), todos os filhos
               que usam var(--bg), var(--surface)... mudam de cor automaticamente,
               sem precisar reconstruir o HTML inteiro. */
            .theme-dark {
                --bg:#0F1117; --surface:#1A1D27; --surface2:#22263A;
                --accent:#5B8DEF; --accent2:#A78BFA; --accent3:#34D399;
                --text:#E8EAF0; --muted:#9AA1B5; --border:#2A2F45;
            }
            .theme-light {
                --bg:#F4F5F7; --surface:#FFFFFF; --surface2:#EEF0F4;
                --accent:#3D6FE0; --accent2:#7C5CFC; --accent3:#0F9D6C;
                --text:#1A1D27; --muted:#5B6072; --border:#DDE1E8;
            }
            .theme-sunset {
                --bg:#1F1640; --surface:#2A1B5E; --surface2:#3A2378;
                --accent:#FF6B6B; --accent2:#FFD166; --accent3:#06D6A0;
                --text:#FFF1E6; --muted:#C9A8E0; --border:#4A2F8C;
            }

            /* Aplica as variáveis de cor do tema atual nos blocos "fixos"
               da tela (que não são redesenhados pelo Python a cada troca de
               tema, como a barra lateral e a barra de filtros). */
            #app-root { background: var(--bg) !important; }
            #sidebar { background: var(--surface) !important; border-right: 1px solid var(--border) !important; }
            #filters-bar { background: var(--surface) !important; border-bottom: 1px solid var(--border) !important; }
            #main-wrapper { background: var(--bg) !important; color: var(--text) !important; }
            #filter-search input, #filter-search {
                background: var(--surface2) !important; border: 1px solid var(--border) !important; color: var(--text) !important;
            }

            /* ===== DatePickerRange — força texto/numeros escuros (sempre, em qualquer tema) =====
               O componente de calendário (dcc.DatePickerRange) usa a
               biblioteca "react-dates" por baixo, que vem com cores claras
               por padrão. As classes abaixo (.DateInput, .CalendarDay__default
               etc.) são nomes fixos definidos por essa biblioteca — nós só
               sobrescrevemos a cor do texto para preto, com !important para
               garantir que vença qualquer estilo padrão dela. */
            .DateInput, .DateInput_input, .DateInput_input_1 {
                color: #111111 !important;
                background: #FFFFFF !important;
                font-weight: 600 !important;
                -webkit-text-fill-color: #111111 !important; /* alguns navegadores
                    (baseados em Webkit/Chrome) ignoram "color" em campos de
                    texto e só respeitam esta propriedade específica */
                opacity: 1 !important;
            }
            .DateInput_input::placeholder {
                color: #111111 !important;
                opacity: 1 !important;
                -webkit-text-fill-color: #111111 !important;
            }
            .CalendarDay__default, .CalendarMonth_caption, .DayPicker_weekHeader,
            .DayPickerNavigation_button, .DayPicker, .DayPicker_transitionContainer {
                color: #111111 !important;
            }
            .CalendarDay__selected, .CalendarDay__selected:hover {
                background: #5B8DEF !important;
                color: #FFFFFF !important;
                border: none !important;
            }
            .CalendarDay__selected_span {
                background: rgba(91, 141, 239, 0.35) !important;
                color: #111111 !important;
            }
            .DateRangePickerInput_arrow_svg, .DateRangePickerInput_arrow {
                fill: #111111 !important;
                color: #111111 !important;
            }

            /* ===== Swatches de tema =====
               Estilo das 3 "bolinhas" clicáveis que aparecem na barra
               lateral, usadas para trocar entre os temas dark/light/sunset. */
            .theme-swatch {
                width: 26px; height: 26px; border-radius: 50%; cursor: pointer;
                display: inline-block; box-sizing: border-box;
                transition: transform 0.12s ease, box-shadow 0.12s ease;
                border: 2px solid rgba(255,255,255,0.15);
            }
            .theme-swatch:hover { transform: scale(1.1); }
            /* .active é adicionada via Python na bolinha do tema selecionado,
               para desenhar um "anel" de destaque em volta dela. */
            .theme-swatch.active { box-shadow: 0 0 0 2px #1A1D27, 0 0 0 4px var(--accent, #5B8DEF); }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>"""

# ── Temas disponíveis ──────────────────────────────────────────────────────────
# "dark"   → tema escuro original
# "light"  → tema claro novo
# "sunset" → terceiro tema (roxo/dourado)
#
# Esse dicionário tem um nível de "aninhamento": a chave externa é o nome do
# tema ("dark", "light", "sunset"); o valor de cada uma é OUTRO dicionário,
# com os "papéis" de cor (fundo, superfície, texto, etc.) e o código
# hexadecimal correspondente para aquele tema.
THEMES = {
    "dark": {
        "bg":       "#0F1117",  # cor de fundo geral da página
        "surface":  "#1A1D27",  # cor de fundo dos "cards"/painéis e da sidebar
        "surface2": "#22263A",  # uma variação um pouco mais clara da surface,
                                 # usada em elementos "dentro" de um card
        "accent":   "#5B8DEF",  # cor de destaque principal (azul)
        "accent2":  "#A78BFA",  # cor de destaque secundária (roxo)
        "accent3":  "#34D399",  # cor de destaque terciária (verde)
        "text":     "#E8EAF0",  # cor do texto principal
        "muted":    "#9AA1B5",  # cor de texto "apagado" (legendas, labels)
        "border":   "#2A2F45",  # cor das bordas/divisórias
    },
    "light": {
        "bg":       "#F4F5F7",
        "surface":  "#FFFFFF",
        "surface2": "#EEF0F4",
        "accent":   "#3D6FE0",
        "accent2":  "#7C5CFC",
        "accent3":  "#0F9D6C",
        "text":     "#1A1D27",
        "muted":    "#5B6072",
        "border":   "#DDE1E8",
    },
    "sunset": {
        "bg":       "#1F1640",
        "surface":  "#2A1B5E",
        "surface2": "#3A2378",
        "accent":   "#FF6B6B",
        "accent2":  "#FFD166",
        "accent3":  "#06D6A0",
        "text":     "#FFF1E6",
        "muted":    "#C9A8E0",
        "border":   "#4A2F8C",
    },
}

# Para cada tema, guarda um emoji (ícone) e um nome amigável em português,
# usados na interface (tooltip dos botões de tema, por exemplo).
THEME_LABELS = {
    "dark":   ("🌙", "Escuro"),
    "light":  ("☀️", "Claro"),
    "sunset": ("🌅", "Sunset"),
}

# Tema usado quando o app é aberto pela primeira vez.
DEFAULT_THEME = "dark"

# 'COLORS' é uma variável GLOBAL (do módulo) que aponta para o dicionário de
# cores do tema ATUALMENTE ativo. Ela começa apontando para o tema padrão,
# mas é REATRIBUÍDA dinamicamente dentro do callback render_page() sempre
# que o usuário troca de tema — assim, todas as funções que usam "COLORS"
# (em vez de receber a cor por parâmetro) automaticamente "veem" as cores
# do tema escolhido na próxima vez que forem chamadas.
COLORS = THEMES[DEFAULT_THEME]  # fallback/valor inicial

# Cor fixa associada a cada categoria de evento — não muda com o tema,
# para manter a "identidade visual" de cada categoria reconhecível em
# qualquer tema (ex: "Trabalho" é sempre azul).
CAT_COLORS = {
    "Consultas Médicas": "#F87171",
    "Trabalho":          "#5B8DEF",
    "Tarefas/Entregas":  "#FBBF24",
    "Pessoal":           "#34D399",
    "Social/Lazer":      "#A78BFA",
    "Estudo":            "#FB923C",
    "Outros":            "#6B7280",
}

# Lista com os identificadores internos de cada página/aba do dashboard,
# na ordem em que devem aparecer no menu lateral.
PAGES = ["overview", "frequency", "compare", "categories", "list"]
# Para cada identificador de página, guarda um emoji e o texto a ser exibido.
PAGE_LABELS = {
    "overview":   ("📊", "Visão Geral"),
    "frequency":  ("📈", "Frequência"),
    "compare":    ("🔀", "Comparações"),
    "categories": ("🏷️",  "Categorias"),
    "list":       ("📋", "Lista de Eventos"),
}


# ── helpers ──────────────────────────────────────────────────────────────────
# Funções auxiliares/reutilizáveis usadas para montar pedaços repetidos da
# interface (um "card", um "cartão de estatística", o layout padrão de um
# gráfico, etc.), evitando repetir o mesmo código em cada página.

def card(children, style=None, colors=None):
    """
    Cria um 'cartão' — uma caixa com fundo, borda e cantos arredondados —
    que envolve o conteúdo passado em 'children'.
    'children' pode ser um único componente Dash ou uma lista deles.
    'style' permite sobrescrever/adicionar estilos extras (ex: flex, largura).
    'colors' é o dicionário de cores do tema atual; se não for passado,
    usa a variável global COLORS (tema ativo no momento).
    """
    # Se 'colors' não foi informado (None), usa o tema global atual.
    colors = colors or COLORS
    # Estilo "base" que todo card tem.
    base = {
        "background": colors["surface"],
        "border": f"1px solid {colors['border']}",
        "borderRadius": "16px",
        "padding": "24px",
        "marginBottom": "16px",
    }
    # Se foi passado um 'style' extra, mesclamos ele por cima do estilo base
    # (permite, por exemplo, sobrescrever "flex" sem perder os outros estilos).
    if style:
        base.update(style)
    return html.Div(children, style=base)


def stat_card(label, value, subtitle="", color=None, colors=None):
    """
    Cria um dos pequenos "cartões de estatística" do topo da página
    (ex: "TOTAL DE EVENTOS — 1155 — no período").
    label    = título pequeno em cima (ex: "TOTAL DE EVENTOS")
    value    = o número/valor grande em destaque (ex: "1155")
    subtitle = texto pequeno embaixo (ex: "no período")
    color    = cor do número em destaque (se não passado, usa a cor de
               destaque ("accent") do tema atual)
    colors   = dicionário de cores do tema atual
    """
    colors = colors or COLORS
    color = color or colors["accent"]
    return html.Div([
        # Texto pequeno, em maiúsculas, espaçado (graças a letterSpacing).
        html.P(label, style={"color": colors["muted"], "fontSize": "11px",
                              "textTransform": "uppercase", "letterSpacing": "0.08em",
                              "marginBottom": "6px", "fontWeight": "500"}),
        # Número/valor principal, grande e em destaque.
        html.H2(value, style={"color": color, "fontFamily": "'Montserrat',sans-serif",
                               "fontSize": "2.2rem", "fontWeight": "700",
                               "margin": "0 0 4px 0", "lineHeight": "1"}),
        # Texto descritivo pequeno embaixo do valor.
        html.P(subtitle, style={"color": colors["muted"], "fontSize": "12px", "margin": "0"}),
    ], style={
        "background": colors["surface"],
        "border": f"1px solid {colors['border']}",
        "borderRadius": "16px",
        "padding": "24px",
        "flex": "1",          # permite que os 4 cartões dividam o espaço igualmente
        "minWidth": "160px",  # impede que fiquem extremamente estreitos em telas pequenas
    })


def plotly_layout(title="", height=360, colors=None):
    """
    Devolve um dicionário de configurações de layout PADRÃO para os gráficos
    Plotly (cor de fundo, fonte, cor das grades, tamanho, margens...), para
    não precisar repetir tudo isso em cada gráfico individualmente.
    O resultado é usado assim: fig.update_layout(**plotly_layout(...))
    """
    colors = colors or COLORS
    return dict(
        # Título do gráfico, alinhado à esquerda (x=0.01 = quase na borda esquerda).
        title=dict(text=title, font=dict(color=colors["text"], size=14,
                   family="'Montserrat',sans-serif"), x=0.01),
        # Fundo transparente (rgba com alpha 0) tanto na área externa do
        # gráfico (paper) quanto na área interna do gráfico (plot) — assim,
        # o gráfico "se mistura" com o fundo do card que o envolve.
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=colors["text"], family="'Montserrat',sans-serif"),
        height=height,
        # Margens internas do gráfico (esquerda, direita, topo, baixo) em pixels.
        margin=dict(l=16, r=16, t=40, b=40),
        # Configuração dos eixos X e Y: cor das linhas de grade e da linha
        # do eixo, com grade visível e sem uma linha de "zero" destacada.
        xaxis=dict(gridcolor=colors["border"], linecolor=colors["border"],
                   showgrid=True, zeroline=False),
        yaxis=dict(gridcolor=colors["border"], linecolor=colors["border"],
                   showgrid=True, zeroline=False),
        # Legenda com fundo transparente e texto na cor do tema.
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=colors["text"])),
        # Estilo do "balão" que aparece ao passar o mouse sobre um ponto/barra.
        hoverlabel=dict(bgcolor=colors["surface2"], font_color=colors["text"],
                        bordercolor=colors["border"]),
    )


def filter_df(data, start_date, end_date, categories, search):
    """
    Recebe os dados de eventos (em formato JSON/texto, guardados no
    dcc.Store) e os filtros escolhidos pelo usuário (período, categorias,
    texto de busca), e devolve um DataFrame já filtrado.
    """
    try:
        # Os dados chegam como uma STRING json (porque dcc.Store só guarda
        # tipos simples/serializáveis). StringIO(data) faz o pandas tratar
        # essa string como se fosse um arquivo, para poder ler com read_json.
        df = pd.read_json(StringIO(data), orient="records")
    except Exception as e:
        # Se o JSON estiver corrompido ou vazio de forma inesperada, evita
        # que o programa quebre: imprime o erro no terminal e devolve uma
        # tabela vazia.
        print(f"Erro ao ler JSON: {e}")
        return pd.DataFrame()

    # Se não há nenhuma linha, não tem o que filtrar — devolve direto.
    if df.empty:
        return df

    # Os "prints" abaixo são apenas para debug: aparecem no terminal onde o
    # servidor Dash está rodando, ajudando a acompanhar o que está
    # acontecendo a cada filtro aplicado (não afetam o que o usuário vê na tela).
    print("\n===== FILTER DEBUG =====")
    print("start_date:", start_date)
    print("end_date:", end_date)
    print("eventos antes do filtro:", len(df))

    # Converte as colunas de data (que vieram como texto do JSON) de volta
    # para o tipo datetime do pandas. utc=True trata como UTC, e
    # tz_localize(None) remove a informação de fuso horário, deixando a
    # data "neutra" (sem timezone), para podermos comparar com as datas do
    # seletor de período, que também não têm timezone.
    df["start"] = pd.to_datetime(df["start"], utc=True).dt.tz_localize(None)
    df["end"] = pd.to_datetime(df["end"], utc=True).dt.tz_localize(None)

    # Se o usuário escolheu uma data de início no filtro de período...
    if start_date:
        start_ts = pd.Timestamp(start_date)
        print("Filtro início:", start_ts)
        # ...mantém só os eventos que começam NA OU DEPOIS dessa data.
        df = df[df["start"] >= start_ts]

    # Se o usuário escolheu uma data de fim no filtro de período...
    if end_date:
        # Ajusta a data de fim para o ÚLTIMO instante daquele dia
        # (23:59:59), para que eventos que ocorrem EM qualquer horário do
        # dia final também sejam incluídos (e não só os que começam exatamente
        # à meia-noite).
        end_ts = pd.Timestamp(end_date).replace(
            hour=23,
            minute=59,
            second=59
        )
        print("Filtro fim:", end_ts)
        df = df[df["start"] <= end_ts]

    # Se o usuário selecionou uma ou mais categorias no dropdown, mantém só
    # os eventos cuja categoria está nessa lista. .isin() verifica se o
    # valor da coluna "category" está contido na lista 'categories'.
    if categories:
        df = df[df["category"].isin(categories)]

    # Se o usuário digitou algo no campo de busca, mantém só os eventos cujo
    # título contenha esse texto. case=False ignora maiúsculas/minúsculas;
    # na=False trata títulos vazios/nulos como "não corresponde" em vez de
    # gerar erro.
    if search:
        df = df[df["title"].str.contains(search, case=False, na=False)]

    print("eventos após filtro:", len(df))

    return df


# ── layout ────────────────────────────────────────────────────────────────────
# Funções que constroem pedaços de interface usados na montagem do
# 'app.layout' (a estrutura visual fixa do dashboard) e atualizados depois
# por callbacks.

def make_nav_item(page_id, current_page, colors=None):
    """
    Cria um item clicável do menu lateral (ex: "📊 Visão Geral").
    page_id      = identificador da página que esse item representa
    current_page = identificador da página que está ATIVA agora (para saber
                   se este item deve aparecer "destacado")
    colors       = dicionário de cores do tema atual
    """
    colors = colors or COLORS
    # Busca o ícone e o texto correspondentes a esse page_id no dicionário
    # PAGE_LABELS definido mais acima.
    icon, label = PAGE_LABELS[page_id]
    # 'active' é True se este item representa a página que está sendo
    # exibida no momento.
    active = page_id == current_page
    return html.Div(
        [html.Span(icon, style={"fontSize": "16px"}),
         html.Span(label, style={"fontSize": "13px", "fontWeight": "500"})],
        # O 'id' aqui não é uma string simples, é um DICIONÁRIO — isso é o
        # recurso de "pattern-matching IDs" do Dash. Ele permite que um
        # único callback "escute" cliques em VÁRIOS componentes parecidos
        # (todos com type="nav-btn"), identificando qual foi clicado pelo
        # campo "index" (aqui, o page_id).
        id={"type": "nav-btn", "index": page_id},
        n_clicks=0,  # contador de cliques, necessário para o Dash conseguir
                     # detectar quando este item específico foi clicado
        style={
            "display": "flex", "gap": "10px", "alignItems": "center",
            "padding": "10px 12px", "borderRadius": "10px", "cursor": "pointer",
            "marginBottom": "4px",
            # Se o item estiver ativo, usa um fundo destacado; senão, fundo
            # transparente. O texto também fica mais "forte" se estiver ativo.
            "background": colors["surface2"] if active else "transparent",
            "color": colors["text"] if active else colors["muted"],
        }
    )


def render_theme_buttons(active_theme):
    """
    Constrói as 3 "bolinhas" (swatches) clicáveis de seleção de tema que
    aparecem na barra lateral, com a bolinha do tema atualmente ativo
    destacada por um anel (classe CSS "active").
    """
    swatches = []
    # THEMES.items() percorre cada par (nome_do_tema, dicionário_de_cores).
    for theme_id, palette in THEMES.items():
        icon, label = THEME_LABELS[theme_id]
        is_active = theme_id == active_theme
        swatches.append(
            html.Div(
                title=label,  # tooltip ao passar o mouse (ex: "Claro")
                # Mesmo esquema de "id em dicionário" usado nos itens de
                # navegação, mas agora com type="theme-btn" — assim um único
                # callback consegue detectar qual bolinha de tema foi clicada.
                id={"type": "theme-btn", "index": theme_id},
                n_clicks=0,
                # Monta a string de classes CSS: sempre tem "theme-swatch",
                # e adiciona " active" só se esta for a bolinha do tema ativo.
                className=f"theme-swatch{' active' if is_active else ''}",
                # O fundo da bolinha é a cor de destaque ("accent") daquele
                # tema específico — assim cada bolinha já "mostra" a cor do
                # tema que representa.
                style={"background": palette["accent"]},
            )
        )
    return html.Div(swatches, style={"display": "flex", "gap": "10px",
                                      "alignItems": "center", "marginTop": "4px"})


# ── LAYOUT PRINCIPAL ───────────────────────────────────────────────────────────
# 'app.layout' define a estrutura HTML inicial de toda a página. É montada
# UMA VEZ, quando o servidor inicia. Partes que precisam mudar depois
# (conteúdo da página atual, lista de navegação, seletor de tema) usam
# 'id' próprios e são preenchidas/atualizadas pelos callbacks mais abaixo.
app.layout = html.Div([
    # ── "Stores" (memória do navegador) ───────────────────────────────────
    # dcc.Store guarda dados no NAVEGADOR do usuário (não em memória do
    # servidor), de forma invisível — funciona como uma "variável global"
    # compartilhada entre os callbacks desta sessão.
    dcc.Store(id="store-events"),                      # guarda os eventos carregados (JSON)
    dcc.Store(id="store-page", data="overview"),       # ← controla página atual
    dcc.Store(id="store-theme", data=DEFAULT_THEME),   # ← controla tema atual

    # ── sidebar ──────────────────────────────────────────────────────────────
    html.Div([
        # logo
        html.Div([
            html.Span("📅", style={"fontSize": "26px"}),
            html.Div([
                html.H1("Agenda", style={"margin": "0", "fontSize": "18px",
                                          "fontFamily": "'Montserrat',sans-serif",
                                          "fontWeight": "700", "color": COLORS["text"]}),
                html.P("Dashboard", style={"margin": "0", "fontSize": "11px",
                                            "color": COLORS["muted"]}),
            ])
        ], style={"display": "flex", "gap": "12px", "alignItems": "center",
                  "padding": "24px 20px 20px",
                  "borderBottom": f"1px solid {COLORS['border']}"}),

        # nav — renderizado dinamicamente para atualizar estilo do item ativo
        # Este <div> começa VAZIO (sem 'children' definido aqui) — quem
        # preenche o conteúdo dele é o callback "render_nav" mais abaixo,
        # que tem Output("sidebar-nav", "children").
        html.Div(id="sidebar-nav", style={"padding": "16px 12px", "flex": "1"}),

        # seletor de tema
        html.Div([
            html.P("TEMA", style={"color": COLORS["muted"], "fontSize": "10px",
                                   "letterSpacing": "0.1em", "marginBottom": "10px",
                                   "paddingLeft": "4px", "fontWeight": "600"}),
            # Também começa vazio; preenchido pelo callback "apply_theme"
            # (Output("theme-selector", "children")) com as 3 bolinhas de cor.
            html.Div(id="theme-selector"),
        ], style={"padding": "12px 12px 16px",
                  "borderTop": f"1px solid {COLORS['border']}"}),

        # fonte de dados
        html.Div([
            html.P("FONTE DE DADOS", style={"color": COLORS["muted"], "fontSize": "10px",
                                             "letterSpacing": "0.1em", "marginBottom": "10px",
                                             "paddingLeft": "4px", "fontWeight": "600"}),
            # Botão para carregar os dados de demonstração (fictícios).
            dbc.Button("🎲 Dados Demo", id="btn-demo", size="sm", className="w-100 mb-2",
                       n_clicks=0,
                       style={"background": COLORS["accent"], "border": "none",
                              "fontFamily": "'Montserrat',sans-serif", "fontSize": "13px"}),
            # Botão para tentar carregar um arquivo "calendar_export.json"
            # que deve estar na mesma pasta do app.
            dbc.Button("📂 Carregar JSON", id="btn-load-json", size="sm", className="w-100 mb-2",
                       n_clicks=0,
                       style={"background": COLORS["surface2"],
                              "border": f"1px solid {COLORS['border']}",
                              "fontFamily": "'Montserrat',sans-serif", "fontSize": "13px"}),
            # Componente de upload de arquivo: o usuário pode arrastar/escolher
            # um arquivo .ics (exportado do Google Calendar) para importar.
            dcc.Upload(
                id="upload-ics", accept=".ics",
                children=dbc.Button("📤 Importar .ics", size="sm", className="w-100",
                                    style={"background": COLORS["surface2"],
                                           "border": f"1px solid {COLORS['border']}",
                                           "fontFamily": "'Montserrat',sans-serif", "fontSize": "13px"}),
            ),
            # Mensagem de status (ex: "✅ Dados demo carregados"), preenchida
            # pelo callback "load_data" mais abaixo.
            html.Div(id="load-status",
                     style={"marginTop": "8px", "fontSize": "11px",
                            "color": COLORS["muted"], "paddingLeft": "4px"}),
        ], style={"padding": "12px 12px 24px",
                  "borderTop": f"1px solid {COLORS['border']}"}),

    # Esta sidebar inteira recebe id="sidebar" — usado pelo CSS embutido
    # acima para trocar a cor de fundo/borda conforme o tema ativo.
    ], id="sidebar", style={
        "width": "220px", "minWidth": "220px",
        "background": COLORS["surface"],
        "borderRight": f"1px solid {COLORS['border']}",
        # 'position: fixed' faz a sidebar ficar "colada" na tela mesmo que
        # o conteúdo principal seja rolado (scroll) verticalmente.
        "position": "fixed", "top": "0", "left": "0",
        "height": "100vh", "overflowY": "auto", "zIndex": "100",
        "display": "flex", "flexDirection": "column",
    }),

    # ── main ─────────────────────────────────────────────────────────────────
    html.Div([
        # filtros
        html.Div([
            html.Div([
                html.Label("Período", style={"color": COLORS["muted"], "fontSize": "11px",
                                              "display": "block", "marginBottom": "4px"}),
                # Componente pronto do Dash para selecionar um intervalo de
                # datas (data inicial → data final), exibindo um calendário
                # popup ao clicar.
                dcc.DatePickerRange(id="date-range", display_format="DD/MM/YYYY",
                                    start_date_placeholder_text="Início",
                                    end_date_placeholder_text="Fim"),
            ]),
            html.Div([
                html.Label("Categoria", style={"color": COLORS["muted"], "fontSize": "11px",
                                                "display": "block", "marginBottom": "4px"}),
                # Dropdown de seleção múltipla, com uma opção para cada
                # categoria definida em CAT_COLORS.
                dcc.Dropdown(
                    id="filter-category",
                    options=[{"label": c, "value": c} for c in CAT_COLORS],
                    multi=True,  # permite escolher mais de uma categoria
                    value=None,          # vazio = todas as categorias
                    placeholder="Todas as categorias",
                    style={"minWidth": "260px", "fontSize": "13px"},
                ),
            ]),
            html.Div([
                html.Label("Buscar", style={"color": COLORS["muted"], "fontSize": "11px",
                                             "display": "block", "marginBottom": "4px"}),
                # Campo de texto livre para buscar eventos pelo título.
                # debounce=True faz o Dash esperar o usuário "parar de
                # digitar" antes de disparar o callback (evita recalcular a
                # cada letra digitada, o que ficaria lento).
                dcc.Input(id="filter-search", placeholder="Buscar evento...", debounce=True,
                          style={"background": COLORS["surface2"],
                                 "border": f"1px solid {COLORS['border']}",
                                 "borderRadius": "8px", "color": COLORS["text"],
                                 "padding": "8px 12px", "fontSize": "13px", "minWidth": "180px"}),
            ]),
        # id="filters-bar" — também usado pelo CSS para reagir ao tema.
        ], id="filters-bar", style={"display": "flex", "gap": "24px", "alignItems": "flex-end",
                  "padding": "20px 32px", "background": COLORS["surface"],
                  "borderBottom": f"1px solid {COLORS['border']}", "flexWrap": "wrap"}),

        # Área onde o CONTEÚDO da página atual (Visão Geral, Frequência etc.)
        # é desenhado. Começa vazia; o callback "render_page" decide o que
        # colocar aqui dependendo da página/filtros selecionados.
        html.Div(id="page-content", style={"padding": "24px 32px"}),
    # id="main-wrapper" — engloba toda a área principal (filtros + conteúdo),
    # também reage à troca de tema via CSS.
    ], id="main-wrapper", style={"marginLeft": "220px", "minHeight": "100vh",
              "background": COLORS["bg"], "color": COLORS["text"],
              "fontFamily": "'Montserrat',sans-serif"}),

# Div externa que envolve TUDO (sidebar + main). Recebe:
# - id="app-root": usado pelo CSS para aplicar as variáveis de cor do tema
# - className=f"theme-{DEFAULT_THEME}": começa com a classe do tema padrão;
#   essa classe é TROCADA dinamicamente pelo callback "apply_theme" sempre
#   que o usuário escolhe outro tema.
], id="app-root", className=f"theme-{DEFAULT_THEME}",
   style={"display": "flex", "background": COLORS["bg"]})


# ── callbacks ─────────────────────────────────────────────────────────────────
# A partir daqui ficam as funções "reativas": cada uma é decorada com
# @app.callback(...), que diz ao Dash "quando ESTE input mudar, rode esta
# função e jogue o resultado dela NESTE output".

# 1. Atualiza página atual ao clicar no nav
@app.callback(
    Output("store-page", "data"),  # o que será atualizado: o "Store" que
                                    # guarda qual página está ativa
    # Input com ID em formato de dicionário + dash.ALL: "escute" o clique de
    # QUALQUER componente que tenha id={"type": "nav-btn", "index": ...},
    # não importa o valor de "index". n_clicks_list vai chegar como uma
    # LISTA com a contagem de cliques de cada item de navegação.
    Input({"type": "nav-btn", "index": dash.ALL}, "n_clicks"),
    # State funciona como um Input "silencioso": o callback pode LER o
    # valor atual, mas só é executado de novo quando algum Input (acima)
    # mudar — não quando o State muda.
    State("store-page", "data"),
    # prevent_initial_call=True evita que este callback rode automaticamente
    # quando a página carrega pela primeira vez (só roda após um clique real).
    prevent_initial_call=True,
)
def update_page(n_clicks_list, current_page):
    # 'callback_context' guarda informações sobre o que disparou ESTE
    # callback especificamente (qual componente, com qual valor).
    ctx = callback_context
    # Se nada foi realmente "triggered" (acionado), ou se todos os contadores
    # de clique na lista são 0/None (nenhum clique de verdade ainda),
    # simplesmente devolve a página atual sem mudar nada.
    if not ctx.triggered or not any(n_clicks_list):
        return current_page

    # 'ctx.triggered[0]["prop_id"]' é uma string parecida com:
    #   '{"type":"nav-btn","index":"frequency"}.n_clicks'
    # Ou seja, o ID do componente (como JSON) + ".n_clicks" no final.
    triggered_id = ctx.triggered[0]["prop_id"]

    # extrai o index do padrão {"type":"nav-btn","index":"overview"}.n_clicks
    import json as _json
    try:
        # .rsplit(".", 1)[0] corta a string a partir do ÚLTIMO ponto,
        # removendo o ".n_clicks" e deixando só a parte do ID em JSON.
        # _json.loads(...) converte essa string JSON de volta para um
        # dicionário Python, do qual pegamos a chave "index"
        # (o identificador da página clicada, ex: "frequency").
        id_dict = _json.loads(triggered_id.rsplit(".", 1)[0])
        return id_dict["index"]
    except Exception:
        # Se, por qualquer motivo, não conseguirmos interpretar o ID
        # corretamente, mantemos a página atual em vez de quebrar o app.
        return current_page


# 2. Renderiza sidebar com item ativo marcado
@app.callback(
    Output("sidebar-nav", "children"),  # substitui o conteúdo do <div id="sidebar-nav">
    Input("store-page", "data"),        # roda de novo sempre que a página mudar
    Input("store-theme", "data"),       # roda de novo sempre que o tema mudar
)
def render_nav(current_page, theme):
    # Busca o dicionário de cores correspondente ao tema atual (ou usa o
    # tema padrão, se por algum motivo o valor armazenado for inválido).
    colors = THEMES.get(theme, THEMES[DEFAULT_THEME])
    # Para cada página em PAGES, cria um item de navegação, marcando como
    # "ativo" aquele que corresponde à página atual.
    return [make_nav_item(p, current_page, colors) for p in PAGES]


# 2b. Atualiza tema ao clicar em um swatch
@app.callback(
    Output("store-theme", "data"),
    # Mesmo padrão usado nos itens de navegação, mas agora para os botões
    # de tema (id={"type": "theme-btn", "index": <nome_do_tema>}).
    Input({"type": "theme-btn", "index": dash.ALL}, "n_clicks"),
    State("store-theme", "data"),
    prevent_initial_call=True,
)
def update_theme(n_clicks_list, current_theme):
    ctx = callback_context
    if not ctx.triggered or not any(n_clicks_list):
        return current_theme
    triggered_id = ctx.triggered[0]["prop_id"]
    import json as _json
    try:
        id_dict = _json.loads(triggered_id.rsplit(".", 1)[0])
        # Aqui o "index" do ID é o NOME do tema (ex: "light"), em vez do
        # nome de uma página — devolvemos ele para ser salvo no Store.
        return id_dict["index"]
    except Exception:
        return current_theme


# 2c. Aplica o tema: atualiza className no app-root e redesenha os swatches
@app.callback(
    # Este callback tem DOIS outputs: atualiza a classe CSS da div
    # principal (o que muda as cores de fundo/borda dos blocos fixos via
    # CSS) E o conteúdo do seletor de tema (para marcar a bolinha correta
    # como "ativa" visualmente).
    Output("app-root", "className"),
    Output("theme-selector", "children"),
    Input("store-theme", "data"),
)
def apply_theme(theme):
    # Garante que, mesmo se o valor salvo no Store for inválido por algum
    # motivo, sempre caímos em um tema válido (o padrão).
    theme = theme if theme in THEMES else DEFAULT_THEME
    # Devolve a nova classe CSS (ex: "theme-light") e a lista de bolinhas
    # de tema redesenhada, com a bolinha certa marcada como ativa.
    return f"theme-{theme}", render_theme_buttons(theme)


# 3. Carrega dados
@app.callback(
    # Quatro saídas: os dados em si, a mensagem de status, e as datas
    # inicial/final do seletor de período (ajustadas automaticamente para
    # cobrir todo o intervalo dos dados carregados).
    Output("store-events", "data"),
    Output("load-status", "children"),
    Output("date-range", "start_date"),
    Output("date-range", "end_date"),
    # Três possíveis "gatilhos": clicar em "Dados Demo", clicar em
    # "Carregar JSON", ou terminar de fazer upload de um arquivo .ics.
    Input("btn-demo", "n_clicks"),
    Input("btn-load-json", "n_clicks"),
    Input("upload-ics", "contents"),
    # 'filename' não precisa disparar o callback por si só (por isso é
    # State, não Input) — só precisamos LER o nome do arquivo quando o
    # upload (Input acima) acontecer.
    State("upload-ics", "filename"),
    prevent_initial_call=False,  # roda também na primeira carga da página,
                                  # para já vir com dados demo por padrão
)
def load_data(n_demo, n_json, ics_content, ics_name):
    ctx = callback_context
    # Descobre QUAL dos três inputs foi o responsável por disparar esta
    # execução do callback (string com o ID + propriedade, ex: "btn-demo.n_clicks").
    trigger = ctx.triggered[0]["prop_id"] if ctx.triggered else ""

    # Por padrão (e também na primeira carga da página), usamos dados demo.
    df = get_demo_data()
    status = "✅ Dados demo carregados"

    # Se o gatilho foi o upload de um arquivo .ics E realmente há conteúdo...
    if "upload-ics" in trigger and ics_content:
        try:
            import base64
            # O conteúdo de um upload no Dash vem como uma string no formato
            # "data:<mime-type>;base64,<dados em base64>". Aqui:
            # 1) separamos pela vírgula e pegamos só a parte depois dela
            #    (os dados em base64 puro);
            # 2) decodificamos de base64 para bytes;
            # 3) decodificamos os bytes como texto UTF-8 (o conteúdo real do
            #    arquivo .ics).
            decoded = base64.b64decode(ics_content.split(",")[1]).decode("utf-8")
            df = load_calendar_data(ics_string=decoded)
            status = f"✅ {ics_name} ({len(df)} eventos)"
        except Exception as e:
            # Se algo der errado na leitura do arquivo, mostra uma mensagem
            # de erro resumida (até 50 caracteres) em vez de travar o app.
            status = f"❌ Erro: {str(e)[:50]}"

    # Se o gatilho foi o botão "Carregar JSON"...
    elif "btn-load-json" in trigger:
        path = "calendar_export.json"
        # Só tenta carregar se o arquivo realmente existir na pasta do projeto.
        if os.path.exists(path):
            df = load_calendar_data(json_path=path)
            status = f"✅ JSON carregado ({len(df)} eventos)"
        else:
            status = "⚠️ Coloque calendar_export.json na pasta"

    # Independentemente de onde os dados vieram, sempre aplicamos a
    # categorização automática antes de devolver.
    df = categorize_events(df)

    # Se não sobrou nenhum evento (ex: arquivo vazio ou inválido), devolve
    # os dados vazios e datas nulas, sem tentar calcular mínimo/máximo
    # (o que daria erro em uma tabela vazia).
    if df.empty:
        return df.to_json(date_format="iso", orient="records"), status, None, None

    # Calcula a primeira e a última data entre os eventos carregados, para
    # já deixar o seletor de período pré-selecionado cobrindo tudo.
    start = df["start"].min().strftime("%Y-%m-%d")
    end   = df["start"].max().strftime("%Y-%m-%d")

    # Mensagens de debug no terminal do servidor.
    print("\n===== LOAD DATA =====")
    print("Eventos:", len(df))
    print("Data mínima:", df["start"].min())
    print("Data máxima:", df["start"].max())
    print("Trigger:", trigger)

    # Converte o DataFrame para uma STRING JSON (formato que o dcc.Store
    # consegue guardar) antes de devolver. date_format="iso" grava as datas
    # no formato "AAAA-MM-DDTHH:MM:SS", fácil de reconverter depois.
    return df.to_json(date_format="iso", orient="records"), status, start, end


# 4. Renderiza página
@app.callback(
    Output("page-content", "children"),  # substitui o conteúdo da página
    # Lista de TODOS os "gatilhos" que fazem a página ser redesenhada:
    # mudança nos dados, na página ativa, no período, nas categorias, na
    # busca por texto, e agora também no TEMA escolhido.
    Input("store-events", "data"),
    Input("store-page", "data"),
    Input("date-range", "start_date"),
    Input("date-range", "end_date"),
    Input("filter-category", "value"),
    Input("filter-search", "value"),
    Input("store-theme", "data"),
    prevent_initial_call=False,
)
def render_page(data, page, start_date, end_date, categories, search, theme):
    # 'global COLORS' avisa ao Python que, dentro desta função, a variável
    # COLORS se refere à variável GLOBAL definida no topo do arquivo (e não
    # a uma variável local nova) — assim a reatribuição abaixo realmente
    # atualiza o "tema ativo" visto por TODAS as outras funções do arquivo
    # (page_overview, card, stat_card, plotly_layout etc.), que leem COLORS
    # sem receber o parâmetro 'colors' explicitamente.
    global COLORS
    COLORS = THEMES.get(theme, THEMES[DEFAULT_THEME])
    colors = COLORS

    print("\n===== RENDER PAGE =====")
    print("page =", page)

    # Se ainda não há nenhum dado carregado (ex: app recém-aberto, antes do
    # callback "load_data" terminar), mostra uma mensagem de carregamento.
    if not data:
        print("Sem dados")
        return html.P(
            "Carregando dados...",
            style={"color": colors["muted"]}
        )

    # Aplica todos os filtros escolhidos pelo usuário sobre os dados brutos.
    df = filter_df(
        data,
        start_date,
        end_date,
        categories,
        search or ""  # se 'search' for None (nada digitado), usa string vazia
    )

    print("Linhas após filter_df =", len(df))

    # Decide qual função de página chamar, de acordo com o identificador da
    # página ativa (page). Se não bater com nenhum dos casos especiais, cai
    # no "else" implícito (page_overview), que é a página padrão/inicial.
    if page == "frequency":  return page_frequency(df)
    if page == "compare":    return page_compare(df)
    if page == "categories": return page_categories(df)
    if page == "list":       return page_list(df)
    return page_overview(df)


# ── pages ─────────────────────────────────────────────────────────────────────
# Cada função abaixo monta o CONTEÚDO de uma página/aba específica do
# dashboard, a partir do DataFrame 'df' já filtrado. Todas usam a variável
# global COLORS (atualizada pelo render_page logo acima) para pintar textos,
# cards e gráficos com as cores do tema selecionado no momento.

def page_overview(df):
    # Se não houver nenhum evento depois dos filtros, mostra um aviso
    # simples em vez de tentar montar gráficos com uma tabela vazia
    # (o que causaria erros).
    if df.empty:
        return html.P("Nenhum evento encontrado para o período selecionado.",
                      style={"color": COLORS["muted"]})

    # ── cálculos para os 4 cartões de estatística do topo ────────────────
    total       = len(df)  # quantidade total de eventos no período filtrado
    # Quantidade de dias entre o primeiro e o último evento (no mínimo 1,
    # para nunca dividir por zero mais abaixo).
    days_span   = max((df["start"].max() - df["start"].min()).days, 1)
    # Média de eventos por semana = total dividido por (dias / 7 dias por semana).
    per_week    = round(total / (days_span / 7), 1)
    # Agrupa por dia (ignorando hora) e conta quantos eventos cada dia tem.
    day_counts  = df.groupby(df["start"].dt.date).size()
    # .idxmax() devolve a CHAVE (no caso, a data) que tem o maior valor —
    # ou seja, o dia com mais eventos.
    busiest_day = day_counts.idxmax()
    # Categoria que aparece com mais frequência entre os eventos filtrados.
    top_cat     = df["category"].value_counts().idxmax()

    # ── gráfico de linha: eventos por semana (tendência) ─────────────────
    # trend
    df_trend = df.groupby(
        # Agrupa cada evento pela SEMANA em que ele cai (to_period("W")
        # converte a data em um "período semanal"; .start_time pega o
        # primeiro dia dessa semana, para usar como rótulo no eixo X).
        df["start"].dt.to_period("W").apply(lambda r: r.start_time)
    ).size().reset_index()
    df_trend.columns = ["semana", "count"]
    fig_trend = go.Figure(go.Scatter(
        x=df_trend["semana"], y=df_trend["count"], mode="lines+markers",
        line=dict(color=COLORS["accent"], width=2.5),
        marker=dict(size=6, color=COLORS["accent"]),
        # 'fill="tozeroy"' pinta a área entre a linha e o eixo Y=0,
        # criando o efeito visual de "área preenchida" sob a curva.
        fill="tozeroy", fillcolor="rgba(91,141,239,0.12)",
        # O texto exibido ao passar o mouse: data formatada + número de eventos.
        # "<extra></extra>" remove um texto extra que o Plotly mostraria por padrão.
        hovertemplate="%{x|%d/%m/%Y}: %{y} eventos<extra></extra>",
    ))
    fig_trend.update_layout(**plotly_layout("Eventos por Semana", 260))

    # ── gráfico de rosca (donut): distribuição por categoria ─────────────
    # donut
    cc = df["category"].value_counts()
    fig_donut = go.Figure(go.Pie(
        labels=cc.index, values=cc.values,
        hole=0.55,  # tamanho do "buraco" no meio — quanto mais perto de 1,
                    # mais fino o anel (efeito "donut" em vez de pizza cheia)
        marker_colors=[CAT_COLORS.get(c, "#6B7280") for c in cc.index],
        textinfo="label+percent",  # mostra o nome da categoria e a % no gráfico
        hovertemplate="%{label}: %{value}<extra></extra>",
    ))
    fig_donut.update_layout(**plotly_layout("Por Categoria", 300))

    # ── mapa de calor: quantidade de eventos por (semana × dia da semana) ─
    # heatmap
    daily = (
        df.groupby(df["start"].dt.date)  # agrupa por dia (ignorando hora)
        .size()                          # conta quantos eventos em cada dia
        .reset_index(name="count")       # transforma o resultado em colunas: date, count
    )

    daily.columns = ["date", "count"]
    daily["date"] = pd.to_datetime(daily["date"])
    fig_heat = go.Figure(go.Heatmap(
        # Eixo X = número da semana do ano (1 a 52/53).
        x=daily["date"].dt.isocalendar().week,
        # Eixo Y = nome do dia da semana (Monday, Tuesday...).
        y=daily["date"].dt.day_name(),
        # Z = a "intensidade" da cor em cada célula = quantidade de eventos.
        z=daily["count"],
        # Escala de cores customizada: vai da cor "surface2" (poucos
        # eventos) até a cor "accent" (muitos eventos), passando por um
        # azul intermediário fixo no meio do caminho (30%).
        colorscale=[[0, COLORS["surface2"]], [0.3, "#2D4A8A"], [1, COLORS["accent"]]],
        showscale=True,  # mostra a barrinha de legenda de cores ao lado
        hovertemplate="Semana %{x} — %{y}: %{z} eventos<extra></extra>",
    ))
    fig_heat.update_layout(**plotly_layout("Mapa de Calor — Semana × Dia", 260))

    # ── monta a página final, juntando título + cartões + gráficos ───────
    return html.Div([
        html.H2("Visão Geral", style={"fontFamily": "'Space Grotesk',sans-serif",
                                       "fontWeight": "700", "fontSize": "22px",
                                       "marginBottom": "20px"}),
        # Linha com os 4 cartões de estatística, lado a lado (flex).
        html.Div([
            stat_card("Total de Eventos", str(total), "no período"),
            stat_card("Média Semanal", str(per_week), "eventos/semana", COLORS["accent2"]),
            stat_card("Dia Mais Cheio", busiest_day.strftime("%d/%m"),
                      f"{day_counts.max()} eventos", COLORS["accent3"]),
            stat_card("Categoria Top", top_cat.split("/")[0], "mais frequente", "#FBBF24"),
        ], style={"display": "flex", "gap": "14px", "marginBottom": "20px", "flexWrap": "wrap"}),
        # Linha com o gráfico de tendência (mais largo, flex 1.6) e o
        # donut de categorias (mais estreito, flex 1) lado a lado.
        html.Div([
            card([dcc.Graph(figure=fig_trend, config={"displayModeBar": False})],
                 {"flex": "1.6"}),
            card([dcc.Graph(figure=fig_donut, config={"displayModeBar": False})],
                 {"flex": "1"}),
        ], style={"display": "flex", "gap": "16px"}),
        # Mapa de calor ocupando a largura inteira, em seu próprio card.
        card([dcc.Graph(figure=fig_heat, config={"displayModeBar": False})]),
    ])


def page_frequency(df):
    if df.empty:
        return html.P("Nenhum evento.", style={"color": COLORS["muted"]})

    # ── gráfico de barras: eventos por mês ────────────────────────────────
    df_m = df.groupby(
        df["start"].dt.to_period("M").apply(lambda r: r.start_time)
    ).size().reset_index()
    df_m.columns = ["mes", "count"]
    fig_month = go.Figure(go.Bar(x=df_m["mes"], y=df_m["count"],
                                  marker_color=COLORS["accent"],
                                  hovertemplate="%{x|%b %Y}: %{y}<extra></extra>"))
    fig_month.update_layout(**plotly_layout("Eventos por Mês", 300))

    # ── gráfico de barras: eventos por dia da semana ──────────────────────
    # Define a ordem correta dos dias (de segunda a domingo, em português).
    dow_order = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    # Mapa para traduzir o nome do dia (que o pandas devolve em inglês)
    # para português.
    dow_map   = {"Monday": "Segunda", "Tuesday": "Terça", "Wednesday": "Quarta",
                 "Thursday": "Quinta", "Friday": "Sexta", "Saturday": "Sábado", "Sunday": "Domingo"}
    # .dt.day_name() devolve o nome do dia em inglês; .map(dow_map) traduz;
    # .value_counts() conta quantos eventos caem em cada dia; .reindex(...)
    # garante que TODOS os 7 dias apareçam no gráfico (mesmo os que tiverem
    # zero eventos), na ordem correta, preenchendo com 0 quando faltar dado.
    dow_counts = df["start"].dt.day_name().map(dow_map).value_counts().reindex(dow_order, fill_value=0)
    fig_dow = go.Figure(go.Bar(
        x=dow_counts.index, y=dow_counts.values,
        # Lista de cores condicional: dias de semana usam a cor "accent",
        # sábado e domingo usam "accent2" — destacando visualmente o
        # final de semana.
        marker_color=[COLORS["accent"] if d not in ("Sábado","Domingo") else COLORS["accent2"]
                      for d in dow_counts.index],
        hovertemplate="%{x}: %{y}<extra></extra>",
    ))
    fig_dow.update_layout(**plotly_layout("Eventos por Dia da Semana", 300))

    # ── gráfico de barras: eventos por hora do dia ────────────────────────
    hour_counts = df["start"].dt.hour.value_counts().sort_index()
    fig_hour = go.Figure(go.Bar(
        x=[f"{h:02d}h" for h in hour_counts.index], y=hour_counts.values,
        marker_color=COLORS["accent3"],
        hovertemplate="%{x}: %{y}<extra></extra>",
    ))
    fig_hour.update_layout(**plotly_layout("Eventos por Hora do Dia", 300))

    # ── gráfico de linha: eventos por número da semana do ano ────────────
    df_w = df.groupby(df["start"].dt.isocalendar().week).size().reset_index()
    df_w.columns = ["semana", "count"]
    fig_week = go.Figure(go.Scatter(
        x=df_w["semana"], y=df_w["count"], mode="lines+markers",
        line=dict(color=COLORS["accent2"], width=2),
        marker=dict(size=5, color=COLORS["accent2"]),
        hovertemplate="Semana %{x}: %{y}<extra></extra>",
    ))
    fig_week.update_layout(**plotly_layout("Eventos por Semana do Ano", 240))

    # ── monta a página, organizando os 4 gráficos em duas linhas ─────────
    return html.Div([
        html.H2("Frequência", style={"fontFamily": "'Space Grotesk',sans-serif",
                                      "fontWeight": "700", "fontSize": "22px",
                                      "marginBottom": "20px"}),
        html.Div([
            card([dcc.Graph(figure=fig_month, config={"displayModeBar": False})], {"flex": "1"}),
            card([dcc.Graph(figure=fig_dow,   config={"displayModeBar": False})], {"flex": "1"}),
        ], style={"display": "flex", "gap": "16px"}),
        html.Div([
            card([dcc.Graph(figure=fig_hour, config={"displayModeBar": False})], {"flex": "1.5"}),
            card([dcc.Graph(figure=fig_week, config={"displayModeBar": False})], {"flex": "1"}),
        ], style={"display": "flex", "gap": "16px"}),
    ])


def page_compare(df):
    if df.empty:
        return html.P("Nenhum evento.", style={"color": COLORS["muted"]})

    # Lista de anos distintos presentes nos dados, em ordem crescente.
    years = sorted(df["start"].dt.year.unique())
    months = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
    # Paleta de cores usada para diferenciar cada ano no gráfico de comparação.
    year_colors = [COLORS["accent"], COLORS["accent2"], COLORS["accent3"], "#FBBF24"]

    # ── gráfico de barras agrupadas: comparação mês a mês entre os últimos anos ─
    fig_year = go.Figure()
    # 'years[-4:]' pega só os 4 anos mais recentes (caso existam mais que isso).
    for i, yr in enumerate(years[-4:]):
        # Para cada ano, conta quantos eventos existem em cada mês (1 a 12).
        # .reindex(range(1,13), fill_value=0) garante que todos os 12 meses
        # apareçam, mesmo que algum mês não tenha nenhum evento.
        mc = df[df["start"].dt.year == yr].groupby(
            df["start"].dt.month).size().reindex(range(1,13), fill_value=0)
        fig_year.add_trace(go.Bar(x=months, y=mc.values, name=str(yr),
                                   # '% 4' garante que, mesmo com mais de 4
                                   # anos (o que não deveria acontecer aqui,
                                   # já que limitamos a 4 acima), o índice de
                                   # cor nunca "estoure" a lista de cores.
                                   marker_color=year_colors[i % 4]))
    # barmode="group" faz as barras de anos diferentes, no mesmo mês,
    # aparecerem uma ao lado da outra (em vez de empilhadas).
    fig_year.update_layout(**plotly_layout("Comparação Anual por Mês", 340), barmode="group")

    # ── gráfico de barras: os 10 dias com mais eventos ────────────────────
    top_days = df.groupby(df["start"].dt.date).size().nlargest(10).reset_index()
    top_days.columns = ["data", "n"]
    top_days["label"] = pd.to_datetime(top_days["data"]).dt.strftime("%d/%m/%Y")
    fig_top = go.Figure(go.Bar(x=top_days["label"], y=top_days["n"],
                                marker_color=COLORS["accent"],
                                hovertemplate="%{x}: %{y}<extra></extra>"))
    fig_top.update_layout(**plotly_layout("Top 10 Dias Mais Ocupados", 300))

    # ── gráfico de barras: as 10 semanas com mais eventos ─────────────────
    df2 = df.copy()
    # Cria uma coluna de texto identificando a semana (ex: "Sem 24/2026").
    df2["wk"] = df2["start"].dt.strftime("Sem %W/%Y")
    top_weeks = df2.groupby("wk").size().nlargest(10).reset_index()
    top_weeks.columns = ["semana", "n"]
    fig_tw = go.Figure(go.Bar(x=top_weeks["semana"], y=top_weeks["n"],
                               marker_color=COLORS["accent2"],
                               hovertemplate="%{x}: %{y}<extra></extra>"))
    fig_tw.update_layout(**plotly_layout("Top 10 Semanas Mais Ocupadas", 300))

    # ── gráfico de linhas: evolução de cada categoria mês a mês ──────────
    df_ct = df.groupby([df["start"].dt.to_period("M").apply(lambda r: r.start_time),
                        "category"]).size().reset_index()
    df_ct.columns = ["mes", "category", "count"]
    fig_cat = go.Figure()
    # Para cada categoria presente nos dados, adiciona uma linha própria no gráfico.
    for cat in df_ct["category"].unique():
        d = df_ct[df_ct["category"] == cat]
        fig_cat.add_trace(go.Scatter(
            x=d["mes"], y=d["count"], name=cat, mode="lines+markers",
            line=dict(color=CAT_COLORS.get(cat, "#6B7280"), width=2),
            marker=dict(size=5),
        ))
    fig_cat.update_layout(**plotly_layout("Evolução de Categorias por Mês", 340))

    return html.Div([
        html.H2("Comparações", style={"fontFamily": "'Space Grotesk',sans-serif",
                                       "fontWeight": "700", "fontSize": "22px",
                                       "marginBottom": "20px"}),
        card([dcc.Graph(figure=fig_year, config={"displayModeBar": False})]),
        card([dcc.Graph(figure=fig_cat,  config={"displayModeBar": False})]),
        html.Div([
            card([dcc.Graph(figure=fig_top, config={"displayModeBar": False})], {"flex": "1"}),
            card([dcc.Graph(figure=fig_tw,  config={"displayModeBar": False})], {"flex": "1"}),
        ], style={"display": "flex", "gap": "16px"}),
    ])


def page_categories(df):
    if df.empty:
        return html.P("Nenhum evento.", style={"color": COLORS["muted"]})

    # Conta quantos eventos existem em cada categoria, já ordenado da maior
    # para a menor quantidade.
    cc = df["category"].value_counts()

    # ── lista-resumo lateral, com uma "barrinha" colorida por categoria ───
    summary = html.Div([
        html.Div([
            # Bolinha colorida indicando a cor da categoria.
            html.Div(style={"width": "12px", "height": "12px", "borderRadius": "50%",
                             "background": CAT_COLORS.get(cat, "#6B7280"), "flexShrink": "0"}),
            html.Div([
                html.P(cat, style={"margin": "0", "fontSize": "13px",
                                    "fontWeight": "500", "color": COLORS["text"]}),
                html.P(f"{cnt} eventos", style={"margin": "0", "fontSize": "12px",
                                                 "color": COLORS["muted"]}),
            ]),
            # Número grande à direita, com a contagem total daquela categoria.
            html.Div(str(cnt), style={"marginLeft": "auto", "fontSize": "20px",
                                       "fontWeight": "700", "color": CAT_COLORS.get(cat,"#6B7280"),
                                       "fontFamily": "'Space Grotesk',sans-serif"}),
        ], style={"display": "flex", "gap": "14px", "alignItems": "center",
                  "padding": "14px", "background": COLORS["surface2"],
                  "borderRadius": "12px", "marginBottom": "8px",
                  # Borda colorida do lado esquerdo, na cor da categoria.
                  "borderLeft": f"4px solid {CAT_COLORS.get(cat,'#6B7280')}"})
        # 'cc.items()' percorre pares (nome_da_categoria, quantidade),
        # criando uma linha de resumo para cada categoria encontrada.
        for cat, cnt in cc.items()
    ])

    # ── gráfico de barras empilhadas: categorias ao longo dos meses ──────
    df_cm = df.groupby([df["start"].dt.to_period("M").apply(lambda r: r.start_time),
                        "category"]).size().reset_index()
    df_cm.columns = ["mes", "category", "count"]
    fig_bar = go.Figure()
    for cat in cc.index:
        d = df_cm[df_cm["category"] == cat]
        fig_bar.add_trace(go.Bar(x=d["mes"], y=d["count"], name=cat,
                                  marker_color=CAT_COLORS.get(cat,"#6B7280")))
    # barmode="stack" empilha as barras de cada categoria, uma sobre a
    # outra, em vez de colocá-las lado a lado.
    fig_bar.update_layout(**plotly_layout("Categorias por Mês", 360), barmode="stack")

    # ── lista de exemplos de eventos, para as 5 categorias mais frequentes ─
    examples = []
    for cat in list(cc.index)[:5]:  # só as 5 categorias com mais eventos
        # Pega até 5 eventos de exemplo daquela categoria.
        sub = df[df["category"] == cat].head(5)
        rows = [html.Tr([
            html.Td(r["start"].strftime("%d/%m/%Y"),
                    style={"color": COLORS["muted"], "fontSize": "12px", "paddingRight": "12px"}),
            html.Td(r["title"], style={"fontSize": "13px"}),
        ]) for _, r in sub.iterrows()]
        examples.append(html.Div([
            html.P(cat, style={"color": CAT_COLORS.get(cat,"#6B7280"), "fontWeight": "600",
                                "fontSize": "13px", "marginBottom": "6px"}),
            html.Table([html.Tbody(rows)]),
        ], style={"marginBottom": "16px"}))

    return html.Div([
        html.H2("Categorias", style={"fontFamily": "'Space Grotesk',sans-serif",
                                      "fontWeight": "700", "fontSize": "22px",
                                      "marginBottom": "20px"}),
        # Lista-resumo (mais estreita) ao lado do gráfico de barras (mais largo).
        html.Div([
            card([summary], {"flex": "0.8"}),
            card([dcc.Graph(figure=fig_bar, config={"displayModeBar": False})], {"flex": "1.4"}),
        ], style={"display": "flex", "gap": "16px"}),
        # Card com os exemplos de eventos, organizados em 2 colunas de texto
        # (estilo "jornal", via CSS columns).
        card([
            html.H3("Exemplos por categoria",
                    style={"fontSize": "15px", "marginBottom": "16px"}),
            html.Div(examples, style={"columns": "2", "columnGap": "32px"}),
        ]),
    ])


def page_list(df):
    if df.empty:
        return html.P("Nenhum evento.", style={"color": COLORS["muted"]})

    # Ordena os eventos do mais recente para o mais antigo, e pega só os
    # 200 primeiros (para não tentar desenhar uma tabela gigante caso haja
    # milhares de eventos, o que tornaria a página lenta).
    df_s = df.sort_values("start", ascending=False).head(200)
    rows = []
    # Percorre cada linha (evento) do DataFrame já limitado a 200 itens.
    # '_' descarta o índice da linha, que não usamos aqui; 'row' é a
    # linha em si (uma Series do pandas, acessível como um dicionário).
    for _, row in df_s.iterrows():
        # Busca a cor correspondente à categoria deste evento (ou cinza
        # padrão "#6B7280" se a categoria não estiver no dicionário).
        cc = CAT_COLORS.get(row.get("category","Outros"), "#6B7280")
        rows.append(html.Tr([
            html.Td(row["start"].strftime("%d/%m/%Y"),
                    style={"padding": "10px 12px", "color": COLORS["muted"],
                           "fontSize": "12px", "whiteSpace": "nowrap"}),
            html.Td(row["start"].strftime("%H:%M"),
                    style={"padding": "10px 4px", "color": COLORS["muted"], "fontSize": "12px"}),
            html.Td(row["title"],
                    style={"padding": "10px 12px", "fontSize": "13px", "color": COLORS["text"]}),
            html.Td(html.Span(row.get("category","—"),
                               # O fundo usa a cor da categoria + "22" no final
                               # (formato hex RGBA: os 2 últimos caracteres
                               # definem a transparência) — cria um "selo"
                               # com fundo suave da cor da categoria, mas
                               # com o texto na cor cheia.
                               style={"background": f"{cc}22", "color": cc,
                                      "borderRadius": "20px", "padding": "3px 10px",
                                      "fontSize": "11px", "fontWeight": "500"}),
                    style={"padding": "10px 12px"}),
        ], style={"borderBottom": f"1px solid {COLORS['border']}"}))

    # Estilo compartilhado por todas as células de cabeçalho da tabela.
    th_style = {"padding": "8px 12px", "color": COLORS["muted"], "fontSize": "11px",
                "textTransform": "uppercase", "letterSpacing": "0.08em",
                "textAlign": "left", "borderBottom": f"2px solid {COLORS['border']}"}

    return html.Div([
        html.H2("Lista de Eventos", style={"fontFamily": "'Space Grotesk',sans-serif",
                                            "fontWeight": "700", "fontSize": "22px",
                                            "marginBottom": "20px"}),
        card([
            # Mostra quantos eventos estão sendo exibidos vs. o total
            # encontrado pelo filtro (ex: "Exibindo 200 de 1155 eventos").
            html.P(f"Exibindo {len(df_s)} de {len(df)} eventos",
                   style={"color": COLORS["muted"], "fontSize": "12px", "marginBottom": "12px"}),
            # 'overflowX: auto' permite rolar a tabela horizontalmente em
            # telas estreitas, sem quebrar o layout da página.
            html.Div([
                html.Table([
                    html.Thead(html.Tr([
                        html.Th("Data",      style=th_style),
                        html.Th("Hora",      style=th_style),
                        html.Th("Evento",    style=th_style),
                        html.Th("Categoria", style=th_style),
                    ])),
                    html.Tbody(rows),
                ], style={"width": "100%", "borderCollapse": "collapse"}),
            ], style={"overflowX": "auto"}),
        ]),
    ])


# ── PONTO DE ENTRADA ───────────────────────────────────────────────────────────
# Este bloco só roda quando o arquivo é executado DIRETAMENTE (ex: "python
# app.py") — se este arquivo fosse importado por outro script, este trecho
# NÃO seria executado automaticamente.
if __name__ == "__main__":
    print("\n🗓️  Google Calendar Dashboard")
    print("=" * 40)
    print("Abrindo em http://localhost:8050\n")
    # Inicia o servidor web do Dash. debug=False desativa o modo de
    # depuração (que mostraria erros detalhados no navegador e recarregaria
    # o app automaticamente a cada alteração de código). port=8050 define
    # em qual "porta" o site vai responder no seu computador.
    app.run(debug=False, port=8050)

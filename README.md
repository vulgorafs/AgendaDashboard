# 🗓️ Google Calendar Dashboard

Dashboard interativo para visualização da sua agenda do Google Calendar.  
Abre no navegador como um site local em **http://localhost:8050**.

---

## Instalação

```bash
# 1. Entre na pasta
cd gcal_dashboard

# 2. Crie um ambiente virtual (opcional, mas recomendado)
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
.venv\Scripts\activate         # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode o dashboard
python app.py
```

Acesse **http://localhost:8050** no navegador.

---

## Como conectar sua agenda do Google

### Opção 1 — Exportar arquivo .ics (recomendado)

1. Acesse [Google Calendar](https://calendar.google.com)
2. Clique na engrenagem → **Configurações**
3. Vá em **Importar e exportar** → **Exportar**
4. Faça o download do arquivo `.ics`
5. No dashboard, clique em **📤 Importar .ics** e selecione o arquivo

### Opção 2 — JSON via Google Takeout

1. Acesse [Google Takeout](https://takeout.google.com)
2. Selecione **Google Agenda** e exporte
3. Renomeie o arquivo para `calendar_export.json` e coloque na pasta do app
4. Clique em **📂 Carregar JSON**

### Opção 3 — Dados de demonstração

Clique em **🎲 Usar Dados Demo** para ver o dashboard com dados sintéticos gerados automaticamente.

---

## Personalizando categorias

Edite o arquivo `categorizer.py` para ajustar as palavras-chave de cada categoria ou criar novas:

```python
DEFAULT_CATEGORIES = {
    "Minha Categoria": [
        "palavra1", "palavra2", "palavra3",
    ],
    # ...
}
```

---

## Funcionalidades

| Tela | O que mostra |
|------|-------------|
| **Visão Geral** | Métricas rápidas, mapa de calor, tendência semanal, donut de categorias |
| **Frequência** | Eventos por mês, dia da semana, hora do dia e semana do ano |
| **Comparações** | Comparação ano a ano, top 10 dias/semanas mais ocupados, evolução por categoria |
| **Categorias** | Contagem por categoria, stacked bar mensal, exemplos de eventos |
| **Lista** | Tabela completa com busca e filtros |

---

## Filtros globais

- **Período**: filtra por data de início e fim
- **Categoria**: seleciona uma ou mais categorias
- **Buscar**: filtra por texto no título do evento

## License

This project is proprietary software. You are welcome to download and use the code strictly for **personal and private purposes**. 

However, commercial use, modification for public distribution, and direct redistribution of the source code are **strictly prohibited**. Any sharing must be done by linking directly to this original repository.

For full legal terms, please refer to the [LICENSE](https://github.com/vulgorafs/AgendaDashboard/blob/main/LICENSE.txt) file.

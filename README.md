# Simulado ENEM — Streamlit App

Aplicativo para praticar questões selecionadas do ENEM em formato de prova online.

## Estrutura

```
enem-streamlit-app/
├── app.py                    # App principal Streamlit
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   ├── selected_questions.md # Lista de questões selecionadas
│   └── questions.json        # Questões + gabaritos (gerado automaticamente)
├── scripts/
│   ├── parse_selection.py    # Parser do arquivo .md
│   └── build_questions_json.py  # Script de extração e geração do JSON
└── src/
    ├── models.py             # Modelos de dados (Pydantic)
    ├── storage.py            # Leitura/escrita do JSON
    ├── pdf_extractors.py     # Extração de texto dos PDFs
    └── grading.py            # Correção automática
```

## Pré-requisitos

- Python 3.10+
- PDFs das provas do ENEM na pasta `../provas_passadas/` (relativa ao projeto)

## Como rodar localmente

```bash
git clone https://github.com/chlima123/enem-streamlit-app.git
cd enem-streamlit-app
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Gerar questions.json a partir dos PDFs
python scripts/build_questions_json.py

# Rodar o app
streamlit run app.py
```

## Como adicionar novas questões

1. Edite `data/selected_questions.md` adicionando entradas no formato:
   ```
   - ano: 2023
     questao: 150
   ```
2. Rode novamente: `python scripts/build_questions_json.py`
3. O `questions.json` será atualizado automaticamente.

## Como preencher questões manualmente

Se um PDF não estiver disponível, edite `data/questions.json` diretamente:
```json
{
  "id": "2019-140",
  "question_text": "Texto da questão...",
  "alternatives": {
    "A": "Alternativa A",
    "B": "Alternativa B",
    "C": "Alternativa C",
    "D": "Alternativa D",
    "E": "Alternativa E"
  },
  "official_answer": "C"
}
```

## Como validar o JSON

```bash
python -c "from src.storage import load_questions; qs = load_questions(); print(f'{len(qs)} questões carregadas OK')"
```

## Organização da pasta de PDFs

```
provas_passadas/
  2024/
    2024_PV_impresso_D1_CD1.pdf   # Prova Dia 1
    2024_PV_impresso_D2_CD7.pdf   # Prova Dia 2
    2024_GB_impresso_D1_CD1.pdf   # Gabarito Dia 1
    2024_GB_impresso_D2_CD7.pdf   # Gabarito Dia 2
  2023/
    ...
```

> **Nota:** Os PDFs não são versionados no repositório por questões de tamanho e direitos autorais. Coloque-os na pasta `provas_passadas/` conforme a estrutura acima.

## Deploy no Streamlit Community Cloud

1. Faça push do projeto para o GitHub:
   ```bash
   git init
   git remote add origin https://github.com/chlima123/enem-streamlit-app.git
   git add .
   git commit -m "Initial commit"
   git push -u origin main
   ```
2. Acesse [share.streamlit.io](https://share.streamlit.io)
3. Clique em **New app**
4. Selecione o repositório `chlima123/enem-streamlit-app`
5. Defina o arquivo principal como `app.py`
6. Clique em **Deploy**

> **Atenção:** Para o deploy funcionar com questões, o `questions.json` precisa estar no repositório (com conteúdo extraído previamente). Os PDFs ficam apenas localmente.

## Avisos

- **ENEM 2019 D2 (questões 91–180):** O PDF da prova do 2º dia de 2019 não está disponível na pasta de dados. As questões 109, 140 e 162 precisam ser preenchidas manualmente no `questions.json`.

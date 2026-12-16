# Reconciliação com o upstream

Base: `devfullcycle/mba-ia-pull-evaluation-prompt` `main` (`a94ce44`). Merge-base com a
entrega: `7b10fd4`. Esta árvore foi aplicada em um único commit sobre o upstream.

## Limiar de aprovação: 0.9 x 0.8

- `7b10fd4:README.md` linha 11: "Atingir pontuação mínima de 0.9 (90%) em todas as
  métricas"; linhas 171-177: cada métrica e a média >= 0.9; linha 180: "TODAS as 5
  métricas devem estar >= 0.9".
- Commit upstream `cf3d38c` ("fix: lower minimum approval score from 0.9 to 0.8"),
  que muda enunciado, `evaluate.py` e o default de `format_score` em `utils.py`.
- `a94ce44:README.md` linha 11: "Atingir pontuação mínima de 0.8 (80%)"; linhas
  192-198: cada métrica e a média >= 0.8; `a94ce44:src/evaluate.py` linha 34:
  `APPROVAL_THRESHOLD = 0.8`.

Finalidade: existe um único limiar, a nota mínima de aprovação aplicada a cada
métrica e à média, tanto no enunciado quanto no avaliador. Não há um segundo valor
com outra finalidade. O 0.9 da entrega era o requisito antigo (`7b10fd4`),
substituído pelo upstream. Decisão: o critério oficial é o do enunciado vigente
(0.8) e `evaluate.py` fica como no upstream (arquivo marcado "não alterar").
O 0.9 permanece como meta interna do dono, relatada à parte, sem substituir o
critério oficial. Critérios internos escritos a partir do 0.9 devem ser lidos como
meta interna; o critério oficial é 0.8.

## Resolução por arquivo

| Arquivo | Origem | Motivo |
| --- | --- | --- |
| `src/evaluate.py` | upstream | Entrega não o alterou; novo avaliador (experimento, feedback das 5 notas, limiar 0.8). |
| `src/metrics.py` | upstream | Entrega não o alterou; lê `response.text` (conteúdo em blocos do Gemini). |
| `src/utils.py` | upstream | Entrega não o alterou; sem modelo default, `format_score` 0.8. |
| `.env.example` | upstream | Entrega não o alterou; modelos e handle do Hub sem valores fixos. |
| `requirements.txt` | upstream | Entrega não o alterou; stack LangChain 1.x / langsmith 0.13 (sem `langchain.hub`). |
| `src/pull_prompts.py` | mista | Docstring e imports do upstream (`langsmith.Client`); lógica da entrega (serialização `dumpd`, falha sem sobrescrever, erro redigido) com `Client().pull_prompt(..., dangerously_pull_public_prompt=True)`. |
| `src/push_prompts.py` | mista | Docstring e imports do upstream; validação e redação de erro da entrega; `hub.push` trocado por `Client().push_prompt(object=, is_public=True, description=, tags=)`. |
| `README.md` | entrega, adaptado | Técnicas, execução e resultados da entrega; limiar, modelos, pull/push e avaliador atualizados ao enunciado vigente. |

Adicionados pela entrega: `prompts/bug_to_user_story_v2.yml`, `tests/test_prompts.py`
(adaptado de `hub` para `Client`), `docs/enunciado-7b10fd4.md` (antes
`docs/README.original.md`), `docs/enunciado-upstream-a94ce44.md` e este arquivo.

## Pendências externas

O dataset de avaliação público no LangSmith, as execuções com modelos
reais, o push público e o handle do Hub dependem de contas e credenciais.
Nada disso foi criado ou executado.

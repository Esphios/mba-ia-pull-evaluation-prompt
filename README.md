# Pull, otimização e avaliação de prompts

Implementação local do desafio de converter relatos de bugs em User Stories com
LangChain e LangSmith. O código de pull/push, o prompt v2 e os testes estão
implementados. A aprovação do desafio permanece **pendente**: não foram executadas
publicação, avaliação com modelos ou iterações no LangSmith nesta entrega local.

O enunciado vigente do desafio é o do upstream (`a94ce44`), preservado em
[docs/enunciado-upstream-a94ce44.md](docs/enunciado-upstream-a94ce44.md); a
versão anterior (`7b10fd4`) está em
[docs/enunciado-7b10fd4.md](docs/enunciado-7b10fd4.md).

**Nota mínima de aprovação.** O enunciado vigente exige **Helpfulness,
Correctness, F1-Score, Clarity e Precision individualmente >= 0.8, além da média
>= 0.8** (e `src/evaluate.py`, arquivo protegido, aplica `APPROVAL_THRESHOLD =
0.8`). O limiar era 0.9 em `7b10fd4` e foi reduzido pelo upstream em `cf3d38c`
("lower minimum approval score from 0.9 to 0.8"). Há um único limiar, com uma só
finalidade (aprovação do avaliador e do enunciado). Esta entrega **não** altera o
avaliador. Como meta interna mais exigente, registramos também se as notas
atingem 0.9; essa meta não substitui o critério oficial. Testes locais não
substituem essas notas nem as evidências públicas. Ver
[docs/reconciliacao-upstream.md](docs/reconciliacao-upstream.md).

## Técnicas Aplicadas (Fase 2)

O [prompt v2](prompts/bug_to_user_story_v2.yml) aplica três técnicas:

| Técnica | Aplicação e justificativa |
| --- | --- |
| Few-shot Learning | Três pares explícitos de entrada/saída: telefone não persistido, anexo vazio com perda de texto e relato insuficiente. Demonstram o formato esperado, critérios observáveis e como pedir esclarecimentos. Os exemplos foram escritos para o prompt; não copiam as referências do dataset de avaliação. |
| Role Prompting | A persona de Product Manager define o objetivo de criar histórias acionáveis e orientadas ao benefício do usuário. Por exemplo, transforma a falha de persistência em preservar dados de contato corretos. |
| Skeleton of Thought | Um esqueleto fixo orienta a resposta: "Como..., eu quero..., para que..." seguido de "Critérios de Aceitação" com Dado/Quando/Então. Isso torna a saída consistente sem pedir exposição de raciocínio interno. |

A mensagem de sistema contém persona, regras, formato e exemplos; a mensagem do
usuário recebe apenas o relato na variável `bug_report`. O prompt trata relatos
vazios, vagos ou contraditórios, múltiplos sintomas e tentativas de alterar as
instruções dentro do relato. Proíbe inventar causas, tecnologias e regras de
negócio. Esse comportamento foi especificado no prompt; sua adesão por um modelo
ainda requer avaliação real.

## Como Executar

Use Python 3.10+ e as versões de [requirements.txt](requirements.txt). A validação
local desta entrega usou Python 3.12.10. Execute a partir da raiz deste projeto:

```bash
python -m venv venv
# Linux/macOS:
source venv/bin/activate
# PowerShell, em vez do comando anterior:
# .\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest tests/test_prompts.py -q
```

Os testes são locais e substituem somente as chamadas ao Hub. Não precisam de
chaves e não invocam modelos. Para executar o fluxo real, copie `.env.example`
para `.env` e preencha `LANGSMITH_API_KEY`, `USERNAME_LANGSMITH_HUB` (handle público do
Hub; ver `.env.example`) e `LANGSMITH_PROJECT`, além da configuração do provedor. Não versione `.env`.

O desafio não fixa modelos: defina `LLM_PROVIDER` (`google` ou `openai`), a chave
do provedor e `LLM_MODEL`/`EVAL_MODEL` com modelos disponíveis na documentação
oficial do provedor escolhido (veja `.env.example`). Escolha modelos que aceitem
`temperature=0`. Disponibilidade, quotas e cobrança devem ser conferidas na conta
do provedor antes da execução. Nenhum provedor foi chamado na validação local.

### 1. Pull do prompt inicial

```bash
python src/pull_prompts.py
```

O script usa `Client().pull_prompt(..., dangerously_pull_public_prompt=True)`
(exigido pelo LangSmith para identificadores `owner/nome`) para obter
`leonanluppi/bug_to_user_story_v1` e salva
`prompts/bug_to_user_story_v1.yml`. O campo `serialized_prompt` usa o manifesto
nativo do LangChain, preservando mensagens, variáveis e metadados, inclusive
quando existem exemplos em mensagens adicionais. O teste reconstrói esse
manifesto e compara sua serialização à origem. O arquivo inicial incluído no
repositório segue disponível; o pull real o substitui pelo manifesto remoto.

### 2. Refinar o prompt

Edite `prompts/bug_to_user_story_v2.yml`. Mantenha `bug_report` como única variável,
`version: v2` e pelo menos duas técnicas distintas em `techniques_applied`,
incluindo `Few-shot Learning`. Rode os testes novamente antes de publicar.

### 3. Push público

```bash
python src/push_prompts.py
```

Este comando publica externamente. O destino é
`{USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2`. O código valida o YAML e reconstrói
um `ChatPromptTemplate` com mensagens de sistema e usuário. Envia descrição,
tags e técnicas; técnicas e versão também ficam nos metadados do template.
Usa `Client().push_prompt(..., is_public=True)`. Se o prompt já existir, confira
a visibilidade no dashboard e torne-o público se necessário; a opção do SDK não
comprova a visibilidade de um prompt existente.
O retorno de sucesso do script confirma a resposta do Hub, sem comprovar a
verificação manual exigida pelo desafio.

Os caminhos dos scripts de pull/push são relativos aos próprios arquivos. O
avaliador original usa caminhos relativos ao diretório atual: execute-o da raiz
do projeto.

### 4. Avaliação e iterações

```bash
python src/evaluate.py
```

O avaliador fornecido (versão do upstream `a94ce44`) cria ou reutiliza o dataset
`{LANGSMITH_PROJECT}-eval` no LangSmith, obtém o prompt v2 do Hub e roda
`client.evaluate` como **experimento**, gravando as cinco notas como feedback por
exemplo e imprimindo o link do experimento. Antes de reutilizar um dataset,
confira seus 15 exemplos e referências contra o JSONL local: o script não
reconcilia automaticamente um dataset remoto existente. Para um link público,
compartilhe o dataset (`Client().share_dataset(...)`, ver enunciado). F1,
Clarity e Precision vêm de LLM-as-Judge; Helpfulness e Correctness são derivadas.
Não alteramos esse cálculo.

O enunciado espera 3–5 iterações reais. Para cada iteração, registre o commit do
prompt, modelos, dataset, cinco notas e problemas observados, refine o YAML e
repita push e avaliação. Só considere aprovado quando cada métrica e a média
atingirem 0.8 (critério oficial; 0.9 é a meta interna registrada à parte). Compartilhe o dashboard, capture as avaliações e confira tracing
de pelo menos três exemplos. A comparação v1/v2 também requer medir a v1; o
script avalia apenas a v2 por padrão.

## Resultados Finais

**Ainda sem resultados de modelos.** Não foram executadas iterações no Hub;
não existem nesta entrega links públicos, screenshots ou notas medidas.

| Métrica | v1 medida | v2 medida | Critério oficial (meta interna 0.9) |
| --- | --- | --- | --- |
| Helpfulness | Pendente | Pendente | >= 0.8 |
| Correctness | Pendente | Pendente | >= 0.8 |
| F1-Score | Pendente | Pendente | >= 0.8 |
| Clarity | Pendente | Pendente | >= 0.8 |
| Precision | Pendente | Pendente | >= 0.8 |
| Média das cinco | Pendente | Pendente | >= 0.8 |

Permanecem pendentes o pull autenticado, push público confirmado, avaliação nos
15 exemplos, 3–5 iterações, comparação medida v1/v2, dashboard público,
screenshots, traces de três exemplos e publicação no fork público do GitHub.
Essas ações dependem das contas, credenciais, execução dos modelos e autorização
para os efeitos externos. A implementação local não declara o desafio aprovado.

## Validação local

Os testes foram escritos antes da implementação (abordagem test-first). A fronteira
de publicação usa `create_autospec` sobre `Client.push_prompt`, de modo que
argumentos incompatíveis com a assinatura do SDK instalado falham no teste.

Comando executado: `python -m pytest tests/test_prompts.py -q`. Os números abaixo
foram obtidos antes da reconciliação com o upstream `a94ce44`, que trocou
`langchain.hub` por `langsmith.Client` (`pull_prompt`/`push_prompt`); os testes
foram adaptados a essa fronteira e a suíte (28 testes) passa localmente.

- RED inicial: 12 falhas das funções incompletas e 16 erros de fixture pela
  ausência do artefato obrigatório v2. Esses erros de fixture não foram usados
  como prova de RED comportamental.
- RED comportamental com o YAML v2 e os scripts originais: **22 falhas e 6 passes**,
  reproduzindo funções que retornavam `None`, sem erro de dependência/importação.
- GREEN após a implementação: **28 passes**, com um aviso de API beta do
  desserializador `load` do LangChain, usado apenas com objetos confiáveis nos testes.

Além dos seis testes obrigatórios, a suíte verifica serialização e reconstrução
reais, preservação de mensagens/Unicode, papéis e variável do template, metadados
e pedido de publicação pública, YAML inválido, erros de escrita e SDK, redação de
erros sem credenciais e códigos de saída. A fronteira de rede é substituída;
nenhum passe afirma sucesso remoto nem qualidade das respostas de modelos.

`src/evaluate.py`, `src/metrics.py`, `src/utils.py`, `.env.example`,
`requirements.txt` e o dataset seguem a versão do upstream `a94ce44`, sem
alteração nossa. O limiar oficial é 0.8 (ver acima).

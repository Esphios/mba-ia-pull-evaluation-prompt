"""
Script para fazer pull de prompts do LangSmith Prompt Hub.

Este script:
1. Conecta ao LangSmith usando credenciais do .env
2. Faz pull do prompt semente do desafio
3. Salva localmente em prompts/bug_to_user_story_v1.yml

DICAS DE IMPLEMENTAÇÃO:

- O pull é feito pelo cliente do LangSmith:

      from langsmith import Client
      client = Client()
      prompt = client.pull_prompt(
          "leonanluppi/bug_to_user_story_v1",
          dangerously_pull_public_prompt=True,
      )

- O parâmetro `dangerously_pull_public_prompt=True` é obrigatório sempre que o
  identificador tem dono explícito ("owner/nome"). O LangSmith bloqueia esse pull
  por padrão porque um prompt do Hub é um objeto LangChain serializado, que pode
  vir de terceiros. Aqui o prompt é o do desafio, então o risco é conhecido.

- O retorno é um ChatPromptTemplate. Para extrair o conteúdo das mensagens,
  use a serialização nativa do LangChain (`prompt.messages`, e o atributo
  `.prompt.template` de cada mensagem).

- Use `save_yaml` de utils.py para gravar o resultado no arquivo .yml.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client
from langchain_core.load import dumpd
from langchain_core.prompts import ChatPromptTemplate
from utils import save_yaml, check_env_vars, print_section_header

load_dotenv()
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "prompts/bug_to_user_story_v1.yml"


def pull_prompts_from_langsmith():
    """Preserve the complete Hub template in a portable native YAML manifest."""
    try:
        # dangerously_pull_public_prompt=True e exigido pelo LangSmith para
        # identificadores "owner/nome"; aqui o prompt e o semente do desafio.
        prompt = Client().pull_prompt(
            "leonanluppi/bug_to_user_story_v1",
            dangerously_pull_public_prompt=True,
        )
        if not isinstance(prompt, ChatPromptTemplate):
            raise ValueError("O Hub deve retornar um ChatPromptTemplate")
        data = {
            "bug_to_user_story_v1": {
                "description": "Prompt inicial obtido de leonanluppi/bug_to_user_story_v1",
                "version": "v1",
                "source": "leonanluppi/bug_to_user_story_v1",
                "serialized_prompt": dumpd(prompt),
            }
        }
        if not save_yaml(data, str(OUTPUT_PATH)):
            return False
        print("Prompt v1 salvo com serialização nativa do LangChain.")
        return True
    except Exception as exc:
        # SDK errors may contain request credentials; print only the error class.
        print(f"Falha ao obter prompt v1 ({type(exc).__name__}).")
        return False


def main():
    """Função principal"""
    print_section_header("PULL DO PROMPT INICIAL")
    if not check_env_vars(["LANGSMITH_API_KEY"]):
        return 1
    return 0 if pull_prompts_from_langsmith() else 1


if __name__ == "__main__":
    sys.exit(main())

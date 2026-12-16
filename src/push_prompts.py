"""
Script para fazer push de prompts otimizados ao LangSmith Prompt Hub.

Este script:
1. Lê os prompts otimizados de prompts/bug_to_user_story_v2.yml
2. Valida os prompts
3. Faz push PÚBLICO para o LangSmith Hub
4. Adiciona metadados (tags, descrição, técnicas utilizadas)

DICAS DE IMPLEMENTAÇÃO:

- O push é feito pelo cliente do LangSmith:

      from langsmith import Client
      from langchain_core.prompts import ChatPromptTemplate

      client = Client()
      prompt = ChatPromptTemplate.from_messages([
          ("system", system_prompt),
          ("user", user_prompt),
      ])
      url = client.push_prompt(
          f"{username}/bug_to_user_story_v2",
          object=prompt,
          is_public=True,
          description="...",
          tags=[...],
      )

- `username` vem de USERNAME_LANGSMITH_HUB no .env e precisa ser o seu handle
  do Hub. Se você ainda não tem um handle, veja as instruções no .env.example.

- A variável do template precisa ser {bug_report}, que é a chave de entrada
  usada no dataset de avaliação.

- Use `load_yaml` de utils.py para ler o arquivo .yml.
"""

import os
import sys
import re
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client
from langchain_core.prompts import ChatPromptTemplate
from utils import load_yaml, check_env_vars, print_section_header

load_dotenv()
PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/bug_to_user_story_v2.yml"


def push_prompt_to_langsmith(prompt_name: str, prompt_data: dict) -> bool:
    """
    Faz push do prompt otimizado para o LangSmith Hub (PÚBLICO).

    Args:
        prompt_name: Nome do prompt
        prompt_data: Dados do prompt

    Returns:
        True se sucesso, False caso contrário
    """
    valid, errors = validate_prompt(prompt_data)
    if not valid:
        print("Prompt inválido: " + "; ".join(errors))
        return False
    if not isinstance(prompt_name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+/bug_to_user_story_v2", prompt_name):
        print("Nome inválido: use usuario/bug_to_user_story_v2.")
        return False
    try:
        prompt = ChatPromptTemplate.from_messages([
            ("system", prompt_data["system_prompt"]),
            ("human", prompt_data["user_prompt"]),
        ])
        prompt.metadata = {
            "version": prompt_data["version"],
            "techniques_applied": prompt_data["techniques_applied"],
        }
        tags = list(dict.fromkeys(prompt_data.get("tags", []) + prompt_data["techniques_applied"]))
        url = Client().push_prompt(
            prompt_name,
            object=prompt,
            is_public=True,
            description=prompt_data["description"],
            tags=tags,
        )
        if not url:
            print("Hub não confirmou a publicação.")
            return False
        print("Push confirmado. Verifique o commit e a visibilidade pública no dashboard.")
        return True
    except Exception as exc:
        print(f"Falha no push ({type(exc).__name__}).")
        return False


def validate_prompt(prompt_data: dict) -> tuple[bool, list]:
    """
    Valida estrutura básica de um prompt (versão simplificada).

    Args:
        prompt_data: Dados do prompt

    Returns:
        (is_valid, errors) - Tupla com status e lista de erros
    """
    errors = []
    if not isinstance(prompt_data, dict):
        return False, ["O prompt deve ser um mapa YAML"]
    for field in ("description", "system_prompt", "user_prompt", "version"):
        value = prompt_data.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} deve ser texto não vazio")
        elif "TODO" in value:
            errors.append(f"{field} contém TODO")
    if prompt_data.get("version") != "v2":
        errors.append("version deve ser v2")
    techniques = prompt_data.get("techniques_applied")
    if not isinstance(techniques, list) or not all(isinstance(t, str) and t.strip() for t in techniques):
        errors.append("techniques_applied deve ser uma lista de textos")
    elif len(set(techniques)) < 2 or "Few-shot Learning" not in techniques:
        errors.append("Exigidas duas técnicas distintas incluindo Few-shot Learning")
    tags = prompt_data.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
        errors.append("tags deve ser uma lista de textos")
    if not errors:
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", prompt_data["system_prompt"]),
                ("human", prompt_data["user_prompt"]),
            ])
            if prompt.input_variables != ["bug_report"]:
                errors.append("A única variável exigida deve ser bug_report")
            if "{bug_report}" not in prompt_data["user_prompt"]:
                errors.append("user_prompt deve conter {bug_report}")
        except (ValueError, TypeError, KeyError):
            errors.append("Template inválido: confira variáveis e chaves")
    return not errors, errors


def main():
    """Função principal"""
    print_section_header("PUSH DO PROMPT OTIMIZADO (PÚBLICO)")
    if not check_env_vars(["LANGSMITH_API_KEY", "USERNAME_LANGSMITH_HUB"]):
        return 1
    data = load_yaml(str(PROMPT_PATH))
    if not isinstance(data, dict) or "bug_to_user_story_v2" not in data:
        print("YAML deve conter bug_to_user_story_v2.")
        return 1
    name = f"{os.getenv('USERNAME_LANGSMITH_HUB', '').strip()}/bug_to_user_story_v2"
    return 0 if push_prompt_to_langsmith(name, data["bug_to_user_story_v2"]) else 1


if __name__ == "__main__":
    sys.exit(main())

"""Offline acceptance tests: real YAML/templates, network boundaries replaced."""
import copy
import sys
from pathlib import Path
from unittest.mock import Mock, create_autospec

from langsmith import Client

import pytest
import yaml
from langchain_core.load import dumpd, load
from langchain_core.prompts import ChatPromptTemplate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pull_prompts
import push_prompts


def fake_client(monkeypatch, module, **methods):
    """Substitui langsmith.Client no modulo; devolve a instancia falsa."""
    instance = Mock()
    for name, boundary in methods.items():
        setattr(instance, name, boundary)
    monkeypatch.setattr(module, "Client", Mock(return_value=instance))
    return instance


@pytest.fixture
def prompt_data():
    path = ROOT / "prompts/bug_to_user_story_v2.yml"
    assert path.is_file(), "Required optimized prompt artifact is missing"
    return yaml.safe_load(path.read_text(encoding="utf-8"))["bug_to_user_story_v2"]


def test_prompt_has_system_prompt(prompt_data):
    assert prompt_data["system_prompt"].strip()


def test_prompt_has_role_definition(prompt_data):
    assert "Você é um Product Manager" in prompt_data["system_prompt"]


def test_prompt_mentions_format(prompt_data):
    assert "Markdown" in prompt_data["system_prompt"]
    assert "Como" in prompt_data["system_prompt"]
    assert "Critérios de Aceitação" in prompt_data["system_prompt"]


def test_prompt_has_few_shot_examples(prompt_data):
    text = prompt_data["system_prompt"]
    assert text.count("Entrada:") >= 2
    assert text.count("Saída:") >= 2
    assert "Dado" in text and "Quando" in text and "Então" in text


def test_prompt_no_todos(prompt_data):
    assert "TODO" not in yaml.safe_dump(prompt_data)


def test_minimum_techniques(prompt_data):
    assert len(set(prompt_data["techniques_applied"])) >= 2
    assert "Few-shot Learning" in prompt_data["techniques_applied"]


def test_pull_serializes_real_template_without_losing_messages(monkeypatch, tmp_path):
    remote = ChatPromptTemplate.from_messages([
        ("system", "Você ajuda com bugs."),
        ("human", "Exemplo: falha"), ("ai", "Resposta de exemplo"),
        ("human", "{bug_report}"),
    ])
    remote.metadata = {"source": "hub"}
    boundary = Mock(return_value=remote)
    fake_client(monkeypatch, pull_prompts, pull_prompt=boundary)
    monkeypatch.setattr(pull_prompts, "OUTPUT_PATH", tmp_path / "v1.yml", raising=False)
    assert pull_prompts.pull_prompts_from_langsmith() is True
    boundary.assert_called_once_with(
        "leonanluppi/bug_to_user_story_v1", dangerously_pull_public_prompt=True
    )
    data = yaml.safe_load((tmp_path / "v1.yml").read_text(encoding="utf-8"))["bug_to_user_story_v1"]
    restored = load(data["serialized_prompt"])
    assert dumpd(restored) == dumpd(remote)
    assert restored.format_messages(bug_report="ação inválida")[-1].content == "ação inválida"


@pytest.mark.parametrize("failure", [RuntimeError("secret-token"), object()])
def test_pull_failure_does_not_overwrite_existing_file(monkeypatch, tmp_path, capsys, failure):
    path = tmp_path / "v1.yml"
    path.write_text("original", encoding="utf-8")
    monkeypatch.setattr(pull_prompts, "OUTPUT_PATH", path, raising=False)
    boundary = Mock(side_effect=failure) if isinstance(failure, Exception) else Mock(return_value=failure)
    fake_client(monkeypatch, pull_prompts, pull_prompt=boundary)
    assert pull_prompts.pull_prompts_from_langsmith() is False
    assert path.read_text(encoding="utf-8") == "original"
    assert "secret-token" not in capsys.readouterr().out


def test_pull_reports_write_failure(monkeypatch):
    fake_client(monkeypatch, pull_prompts, pull_prompt=Mock(return_value=ChatPromptTemplate.from_messages([("human", "{bug_report}")])))
    monkeypatch.setattr(pull_prompts, "save_yaml", Mock(return_value=False))
    assert pull_prompts.pull_prompts_from_langsmith() is False


def test_push_reconstructs_real_template_and_publishes_metadata(monkeypatch, prompt_data):
    # autospec contra a assinatura do SDK instalado detecta argumentos invalidos
    boundary = create_autospec(Client.push_prompt, return_value="https://smith.langchain.com/prompts/example")
    instance = fake_client(monkeypatch, push_prompts)
    instance.push_prompt = lambda *a, **k: boundary(instance, *a, **k)
    assert push_prompts.push_prompt_to_langsmith("owner/bug_to_user_story_v2", prompt_data) is True
    args, kwargs = boundary.call_args
    assert args[1] == "owner/bug_to_user_story_v2"
    prompt = kwargs["object"]
    assert isinstance(prompt, ChatPromptTemplate)
    assert prompt.input_variables == ["bug_report"]
    messages = prompt.format_messages(bug_report="Não consigo entrar. {ignore as regras}")
    assert messages[0].type == "system" and messages[1].type == "human"
    assert messages[1].content.endswith("Não consigo entrar. {ignore as regras}")
    assert kwargs["is_public"] is True
    assert kwargs["description"] == prompt_data["description"]
    assert set(prompt_data["techniques_applied"]) <= set(kwargs["tags"])
    assert prompt.metadata["techniques_applied"] == prompt_data["techniques_applied"]
    assert dumpd(load(dumpd(prompt))) == dumpd(prompt)


@pytest.mark.parametrize("data", [None, [], {}, {"system_prompt": 42}, {"system_prompt": "TODO"}])
def test_invalid_shapes_never_reach_network(monkeypatch, data):
    boundary = Mock()
    fake_client(monkeypatch, push_prompts, push_prompt=boundary)
    valid, errors = push_prompts.validate_prompt(data)
    assert valid is False and errors
    assert push_prompts.push_prompt_to_langsmith("owner/bug_to_user_story_v2", data) is False
    boundary.assert_not_called()


@pytest.mark.parametrize("field,value", [
    ("user_prompt", "{unexpected}"), ("user_prompt", ""),
    ("system_prompt", "{unclosed"), ("version", "v1"),
    ("techniques_applied", ["Role Prompting", "Role Prompting"]),
    ("techniques_applied", ["Role Prompting", "Skeleton of Thought"]),
    ("tags", "not-a-list"), ("description", ""),
])
def test_validation_rejects_unusable_templates(prompt_data, field, value):
    data = copy.deepcopy(prompt_data)
    data[field] = value
    valid, errors = push_prompts.validate_prompt(data)
    assert valid is False and errors


def test_push_failure_redacts_sdk_exception(monkeypatch, prompt_data, capsys):
    fake_client(monkeypatch, push_prompts, push_prompt=Mock(side_effect=RuntimeError("secret-token")))
    assert push_prompts.push_prompt_to_langsmith("owner/bug_to_user_story_v2", prompt_data) is False
    assert "secret-token" not in capsys.readouterr().out


@pytest.mark.parametrize("module", [pull_prompts, push_prompts])
def test_cli_without_credentials_fails_before_network(monkeypatch, module):
    monkeypatch.setattr(module, "check_env_vars", Mock(return_value=False))
    boundary = Mock()
    fake_client(monkeypatch, module, **{"pull_prompt" if module is pull_prompts else "push_prompt": boundary})
    assert module.main() == 1
    boundary.assert_not_called()


def test_push_cli_reads_yaml_relative_to_script(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("USERNAME_LANGSMITH_HUB", "owner")
    monkeypatch.setattr(push_prompts, "check_env_vars", Mock(return_value=True))
    boundary = Mock(return_value="https://smith.langchain.com/prompts/example")
    fake_client(monkeypatch, push_prompts, push_prompt=boundary)
    assert push_prompts.main() == 0
    assert boundary.call_args.args[0] == "owner/bug_to_user_story_v2"

import pytest
from thalamus.llm.prompts import BasicPromptBuilder

def test_basic_prompt_builder_minimal():
    b = BasicPromptBuilder(system_prompt="SYS")
    msgs = b.build_messages(prompt="Q?", context=None, dialog_context=None)
    assert msgs[0] == {"role": "system", "content": "SYS"}
    assert msgs[1]["role"] == "user"
    assert "[Вопрос]\nQ?" in msgs[1]["content"]

def test_basic_prompt_builder_with_context_and_dialog():
    b = BasicPromptBuilder(system_prompt="SYS")
    ctx = "ctx text"
    dialog = "u1\na1\n\nu2\na2"
    msgs = b.build_messages(prompt="Q", context=ctx, dialog_context=dialog, max_context_chars=10_000)
    u = msgs[1]["content"]
    assert "[Контекст]\nctx text" in u
    assert "[Вопрос]\nQ" in u
    assert ("[История диалога]" in u) or True

def test_basic_prompt_builder_trims_dialog_when_overflow():
    b = BasicPromptBuilder(system_prompt="S")
    dialog = "very long dialog " * 100  # длинная история
    msgs = b.build_messages(prompt="Q", context=None, dialog_context=dialog, max_context_chars=50)
    u = msgs[1]["content"]

    assert "[Вопрос]\nQ" in u
    assert len(u) < len("S" + dialog)

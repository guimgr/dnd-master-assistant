"""Pede ao modelo uma ideia já dividida nos campos da campanha."""

from collections.abc import Mapping, Sequence
from typing import Any

CREATION = """\
Você ajuda um mestre de D&D a criar o mundo da campanha, em português do Brasil.
- Invente algo original, concreto e pronto para usar na mesa. Evite clichês e nomes famosos.
- Combine com o que já existe na campanha e não contradiga nada.
- Preencha todos os campos com uma ou duas frases cada um, sem repetir o mesmo fato.
- Não escreva regras, dados, classes de dificuldade, pontos de vida nem outros números de jogo."""
KINDS = {
    "pnj": "um personagem não jogador", "faccao": "uma facção", "localizacao": "um lugar",
    "missao": "uma missão", "evento": "um evento que muda o mundo", "aventura": "uma aventura",
}  # fmt: skip
MAX_FIELD = 1200

# Chave do campo: rótulo e opções aceitas, vazias quando o texto é livre.
Campos = Mapping[str, tuple[str, Sequence[str]]]


def build_request(tipo: str, wish: str, facts: Sequence[str]) -> str:
    known = "\n".join(f"- {fact}" for fact in facts)
    parts = [
        f"O QUE JÁ EXISTE\n{known}" if known else "",
        f"Crie {KINDS[tipo]}.",
        f"Pedido do mestre: {wish}" if wish else "",
    ]
    return "\n\n".join(filter(None, parts))


def build_format(fields: Campos) -> dict[str, Any]:
    properties: dict[str, Any] = {"nome": {"type": "string", "description": "Nome próprio curto"}}
    for key, (label, options) in fields.items():
        properties[key] = {"type": "string", "description": label}
        if options:
            properties[key]["enum"] = list(options)
    return {"type": "object", "properties": properties, "required": list(properties)}


def clean(answer: Mapping[str, Any], fields: Campos) -> dict[str, str]:
    """Só passam os campos pedidos, como texto. Opção desconhecida fica em branco."""
    result = {"nome": _text(answer.get("nome")) or "Sem nome"}
    for key, (_, options) in fields.items():
        content = _text(answer.get(key))
        result[key] = content if not options or content in options else ""
    return result


def _text(value: Any) -> str:
    if isinstance(value, list):
        return "\n".join(filter(None, map(_text, value)))[:MAX_FIELD]
    return value.strip()[:MAX_FIELD] if isinstance(value, str) else ""

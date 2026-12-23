"""Pede ao modelo uma ideia já dividida nos campos da campanha."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

CREATION = """\
Você ajuda um mestre de D&D a criar o mundo da campanha, em português do Brasil.
- Invente algo original, concreto e pronto para usar na mesa. Evite clichês e nomes famosos.
- O pedido do mestre manda. Cada palavra dele aparece no resultado, com o sentido comum.
- Combine com o que já existe na campanha e não contradiga nada.
- Preencha todos os campos com uma ou duas frases curtas, sem repetir o mesmo fato.
- Não use aspas nem asteriscos.
- Não escreva regras, dados, classes de dificuldade, pontos de vida nem outros números de jogo."""
KINDS = {
    "pnj": "um personagem não jogador", "faccao": "uma facção", "localizacao": "um lugar",
    "missao": "uma missão", "evento": "um evento que muda o mundo", "aventura": "uma aventura",
}  # fmt: skip
MAX_FIELD = 1200

SHORT_FIELD = 60
# Segura o tempo de quem não tem placa de vídeo; a frase cortada sai em `_whole_sentences`.
LONG_FIELD = 300
# Escrever primeiro como o pedido entra na ideia mantém os modelos pequenos no assunto.
ANCHOR = "ideia"


@dataclass(frozen=True)
class Campo:
    rotulo: str
    # Vazias quando o texto é livre.
    opcoes: Sequence[str] = ()
    curto: bool = False


Campos = Mapping[str, Campo]


def build_request(tipo: str, wish: str, facts: Sequence[str]) -> str:
    known = "\n".join(f"- {fact}" for fact in facts)
    parts = [
        f"O QUE JÁ EXISTE\n{known}" if known else "",
        f"Crie {KINDS[tipo]}.",
        f"PEDIDO DO MESTRE, para seguir à risca: {wish}" if wish else "",
    ]
    return "\n\n".join(filter(None, parts))


def build_format(fields: Campos) -> dict[str, Any]:
    properties: dict[str, Any] = {
        ANCHOR: {"type": "string", "description": "O pedido do mestre, em uma frase completa"},
        "nome": {"type": "string", "description": "Nome próprio curto", "maxLength": SHORT_FIELD},
    }
    for key, field in fields.items():
        properties[key] = {"type": "string", "description": field.rotulo}
        if field.opcoes:
            properties[key]["enum"] = list(field.opcoes)
        elif field.curto:
            properties[key]["description"] += ", em até quatro palavras"
            properties[key]["maxLength"] = SHORT_FIELD
        else:
            properties[key]["maxLength"] = LONG_FIELD
    return {"type": "object", "properties": properties, "required": list(properties)}


def clean(answer: Mapping[str, Any], fields: Campos) -> dict[str, str]:
    """Só passam os campos pedidos, como texto. Opção desconhecida fica em branco."""
    result = {"nome": _text(answer.get("nome")) or "Sem nome"}
    for key, field in fields.items():
        content = _text(answer.get(key))
        if not field.opcoes and not field.curto:
            content = _whole_sentences(content)
        result[key] = content if not field.opcoes or content in field.opcoes else ""
    return result


def _whole_sentences(text: str) -> str:
    """O modelo às vezes fecha o campo no meio de uma frase. Fica até a última completa."""
    if text.endswith((".", "!", "?", "…")):
        return text
    end = max(text.rfind(mark) for mark in (". ", "! ", "? ", ".\n"))
    return text[: end + 1] if end > 0 else text


def _text(value: Any) -> str:
    if isinstance(value, list):
        return "\n".join(filter(None, map(_text, value)))[:MAX_FIELD]
    return value.replace("*", "").strip()[:MAX_FIELD] if isinstance(value, str) else ""

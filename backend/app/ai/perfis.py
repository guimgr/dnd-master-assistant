"""Do computador mais simples ao mais forte: qual modelo usar e quanto texto mandar para ele."""

from dataclasses import dataclass
from typing import Literal

from app.ai.computador import Computador

PerfilId = Literal["livros", "leve", "medio", "alto"]


@dataclass(frozen=True)
class Perfil:
    id: PerfilId
    nome: str
    descricao: str
    modelo: str | None
    download_gb: float
    trechos: int
    contexto: int
    maximo: int


PERFIS: tuple[Perfil, ...] = (
    Perfil(
        "livros", "Só os livros",
        "Mostra os trechos que respondem, sem modelo de IA. Funciona em qualquer computador.",
        None, 0, 6, 0, 0,
    ),
    Perfil(
        "leve", "Leve",
        "Para computadores com 8 GB de memória ou sem placa de vídeo.",
        "qwen3.5:2b-q4_K_M", 1.9, 5, 4096, 400,
    ),
    Perfil(
        "medio", "Médio",
        "Para placas de vídeo de 6 a 8 GB.",
        "qwen3.5:4b-q4_K_M", 3.3, 6, 8192, 600,
    ),
    Perfil(
        "alto", "Alto",
        "Para placas de vídeo de 10 GB ou mais.",
        "qwen3.5:9b-q4_K_M", 6.6, 8, 8192, 800,
    ),
)  # fmt: skip
POR_ID = {perfil.id: perfil for perfil in PERFIS}


def recommend(computador: Computador) -> PerfilId:
    """O Windows mostra um pouco menos que o anunciado: 8 GB aparecem como 7,8."""
    if computador.video_gb >= 9.5:
        return "alto"
    if computador.video_gb >= 5.5:
        return "medio"
    if computador.memoria_gb >= 7:
        return "leve"
    return "livros"

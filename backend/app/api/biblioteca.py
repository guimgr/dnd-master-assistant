from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.dependencies import BibliotecaDep, CatalogoDep
from app.schemas.biblioteca import (
    Biblioteca,
    CorrecaoGravar,
    ItemSumario,
    PaginaBusca,
    PaginaRegistros,
    RegistroDetalhe,
    RevisaoGravar,
    SecaoDetalhe,
)
from app.schemas.personagem import EquipamentoLista, LojaLista, MagiaLista
from app.services.catalogo import list_equipment, list_shop, list_spells

router = APIRouter(prefix="/biblioteca", tags=["biblioteca"])

Limite = Annotated[int, Query(ge=1, le=100)]
Inicio = Annotated[int, Query(ge=0)]


@router.get("", response_model=Biblioteca)
def get_biblioteca(biblioteca: BibliotecaDep):
    return biblioteca.overview()


@router.get("/magias", response_model=list[MagiaLista])
def list_magias(catalogo: CatalogoDep):
    return list_spells(catalogo)


@router.get("/equipamentos", response_model=list[EquipamentoLista])
def list_equipamentos(catalogo: CatalogoDep):
    return list_equipment(catalogo)


@router.get("/loja", response_model=LojaLista)
def list_loja(catalogo: CatalogoDep):
    return list_shop(catalogo)


@router.get("/busca", response_model=PaginaBusca)
def search(
    biblioteca: BibliotecaDep,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    livro: str | None = None,
    categoria: str | None = None,
    limite: Limite = 20,
    inicio: Inicio = 0,
):
    return biblioteca.search(q, livro, categoria, limite, inicio)


@router.get("/registros", response_model=PaginaRegistros)
def list_registros(
    biblioteca: BibliotecaDep,
    livro: str | None = None,
    categoria: str | None = None,
    apenas_divergentes: bool = False,
    limite: Limite = 50,
    inicio: Inicio = 0,
):
    return biblioteca.records(livro, categoria, apenas_divergentes, limite, inicio)


@router.get("/registros/{chave}", response_model=RegistroDetalhe)
def get_registro(chave: str, biblioteca: BibliotecaDep):
    return biblioteca.record(chave)


@router.put("/registros/{chave}/revisao", response_model=RegistroDetalhe)
def save_revisao(chave: str, data: RevisaoGravar, biblioteca: BibliotecaDep):
    return biblioteca.save_review(chave, data)


@router.delete("/registros/{chave}/revisao", response_model=RegistroDetalhe)
def delete_revisao(chave: str, biblioteca: BibliotecaDep):
    return biblioteca.remove_review(chave)


@router.put("/registros/{chave}/correcoes", response_model=RegistroDetalhe)
def save_correcao(chave: str, data: CorrecaoGravar, biblioteca: BibliotecaDep):
    return biblioteca.save_correction(chave, data)


@router.delete("/registros/{chave}/correcoes", response_model=RegistroDetalhe)
def delete_correcao(chave: str, campo: str, biblioteca: BibliotecaDep):
    return biblioteca.remove_correction(chave, campo)


@router.get("/secoes/{secao_id}", response_model=SecaoDetalhe)
def get_secao(secao_id: int, biblioteca: BibliotecaDep):
    return biblioteca.section(secao_id)


@router.get("/livros/{livro}/sumario", response_model=list[ItemSumario])
def get_sumario(livro: str, biblioteca: BibliotecaDep):
    return biblioteca.contents(livro)


@router.get("/livros/{livro}/paginas/{pagina}", response_class=FileResponse)
def get_pagina(livro: str, pagina: int, biblioteca: BibliotecaDep):
    """Imagem da página impressa, para conferir com o livro."""
    return FileResponse(biblioteca.page_image(livro, pagina), media_type="image/jpeg")

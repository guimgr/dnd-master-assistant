import pytest
from sqlalchemy import select

from app.models import Historico
from app.services.busca import match_expression, stem
from ingestion.gravacao import save
from tests.livro_ficticio import CONDITION, SPELL, build_book

URL = "/api/biblioteca"
RECORD = f"{URL}/registros/{SPELL}"


@pytest.fixture
def library(client, settings):
    save(build_book(), "abc", settings.knowledge_path)
    return client


def search(client, q, **filters):
    return client.get(f"{URL}/busca", params={"q": q, **filters}).json()


def titles(client, q, **filters):
    return [item["titulo"] for item in search(client, q, **filters)["resultados"]]


# Sem livros


def test_without_books_explains_where_to_put_them(client, settings):
    data = client.get(URL).json()
    assert data["livros"] == []
    assert data["pasta_livros"] == str(settings.books_dir)
    assert client.get(f"{URL}/busca", params={"q": "pão"}).status_code == 409


# Busca


def test_every_result_has_book_and_printed_page(library):
    result = search(library, "queijo")["resultados"][0]
    assert result["titulo"] == "Chuva de Queijo"
    assert result["referencia"] == {
        "livro": "phb",
        "livro_titulo": "Livro Fictício",
        "pagina": 5,
    }
    assert result["caminho"] == ["Magias"]


@pytest.mark.parametrize("q", ["PAES", "pão", "pães", "Assar", "como assar pão?"])
def test_search_ignores_accents_plural_and_question_words(library, q):
    assert titles(library, q)[0] == "Cozinha"


def test_search_finds_text_inside_tables(library):
    assert titles(library, "broa") == ["Cozinha"]


def test_record_is_not_repeated_as_section(library):
    assert titles(library, "sonolento") == ["Sonolento"]


def test_exact_title_comes_first(library):
    assert titles(library, "magias")[0] == "Magias"


def test_partial_match_is_flagged(library):
    assert search(library, "queijo")["aproximada"] is False
    data = search(library, "queijo dragão")
    assert data["aproximada"] is True and data["total"] == 2


def test_missing_subject_returns_nothing(library):
    assert search(library, "astronave") == {"total": 0, "aproximada": False, "resultados": []}


@pytest.mark.parametrize(
    "q", ['"', "queijo AND", "NEAR(", "titulo:x", "*", "'; DROP TABLE busca", "()"]
)
def test_search_operators_are_plain_text(library, q):
    assert library.get(f"{URL}/busca", params={"q": q}).status_code == 200


def test_filter_and_paging(library):
    assert titles(library, "queijo", categoria="regra") == ["Magias"]
    assert titles(library, "queijo", livro="mm") == []
    assert len(titles(library, "queijo", limite=1)) == 1
    assert titles(library, "queijo", limite=1, inicio=1) == titles(library, "queijo")[1:]


def test_translation_synonyms():
    assert match_expression("agarrar") == '("agarr"* OR "imobiliz"*)'
    assert stem("condicoes") == stem("condicao")


# Leitura


def test_section_tree_and_text(library):
    contents = library.get(f"{URL}/livros/phb/sumario").json()
    assert [item["titulo"] for item in contents if item["secao_mae_id"] is None] == [
        "Magias",
        "Condições",
        "Cozinha",
    ]
    section = library.get(f"{URL}/secoes/{contents[0]['id']}").json()
    assert [child["titulo"] for child in section["filhas"]] == ["Chuva de Queijo"]
    assert section["referencia"]["pagina"] == 4


def test_unknown_items_return_404(library):
    for path in ("registros/phb:magia:nada", "secoes/1", "livros/x/sumario", "livros/x/paginas/1"):
        assert library.get(f"{URL}/{path}").status_code == 404, path


def test_page_image_uses_printed_number(library, settings):
    folder = settings.pages_dir / "phb"
    folder.mkdir(parents=True)
    (folder / "011.jpg").write_bytes(b"imagem")
    assert library.get(f"{URL}/livros/phb/paginas/5").content == b"imagem"
    assert library.get(f"{URL}/livros/phb/paginas/6").status_code == 404


# Revisão e correção


def test_automatic_status_needs_cross_check(library):
    assert library.get(RECORD).json()["situacao"] == "extraido"
    assert library.get(f"{URL}/registros/{CONDITION}").json()["situacao"] == "extraido"


def test_record_without_problems_in_checked_category_is_consistent(client, settings):
    book = build_book()
    book.records[0].problems = []
    save(book, "abc", settings.knowledge_path)
    assert client.get(RECORD).json()["situacao"] == "consistente"


def test_review_clears_the_pending_list_and_can_be_undone(library):
    assert library.get(URL).json()["divergencias"] == 1
    reviewed = library.put(f"{RECORD}/revisao", json={"decisao": "validado", "observacao": "ok"})
    assert reviewed.json()["situacao"] == "validado"
    assert library.get(URL).json()["divergencias"] == 0
    assert library.delete(f"{RECORD}/revisao").json()["situacao"] == "extraido"
    assert library.get(URL).json()["divergencias"] == 1


def test_only_human_decisions_are_accepted(library):
    for decision in ("consistente", "extraido", ""):
        response = library.put(f"{RECORD}/revisao", json={"decisao": decision})
        assert response.status_code == 422


def test_correction_keeps_the_original(library):
    body = {"campo": "escola", "valor": "Evocação", "motivo": "A lista diz outra coisa."}
    data = library.put(f"{RECORD}/correcoes", json=body).json()
    assert data["conteudo"]["escola"] == "Evocação"
    assert data["correcoes"][0]["valor_original"] == "Ilusão"
    restored = library.delete(f"{RECORD}/correcoes", params={"campo": "escola"}).json()
    assert restored["conteudo"]["escola"] == "Ilusão" and restored["correcoes"] == []


@pytest.mark.parametrize(
    ("campo", "valor"),
    [("escola", "Culinária"), ("circulo", 12), ("circulo", "2"), ("escola", None), ("nada", 1)],
)
def test_invalid_correction_is_refused(library, campo, valor):
    response = library.put(f"{RECORD}/correcoes", json={"campo": campo, "valor": valor})
    assert response.status_code == 400
    assert library.get(RECORD).json()["correcoes"] == []


def test_new_correction_discards_an_older_review(library):
    library.put(f"{RECORD}/revisao", json={"decisao": "validado"})
    data = library.put(f"{RECORD}/correcoes", json={"campo": "circulo", "valor": 3}).json()
    assert data["situacao"] == "extraido"


def test_reviews_and_corrections_go_to_history(library):
    library.put(f"{RECORD}/revisao", json={"decisao": "rejeitado"})
    library.put(f"{RECORD}/correcoes", json={"campo": "circulo", "valor": 3})
    session = next(library.app.state.database.session())
    actions = [item.acao for item in session.scalars(select(Historico))]
    assert actions == ["revisar", "corrigir", "remover"]


# Nova importação


def test_importing_again_keeps_decisions_when_nothing_changed(library, settings):
    library.put(f"{RECORD}/correcoes", json={"campo": "circulo", "valor": 3})
    library.put(f"{RECORD}/revisao", json={"decisao": "validado"})
    save(build_book(), "abc", settings.knowledge_path)
    data = library.get(RECORD).json()
    assert data["situacao"] == "validado" and data["conteudo"]["circulo"] == 3
    assert search(library, "queijo")["total"] == 2


def test_changed_content_needs_a_new_review(library, settings):
    library.put(f"{RECORD}/correcoes", json={"campo": "alcance", "valor": "12 metros"})
    library.put(f"{RECORD}/revisao", json={"decisao": "validado"})
    save(build_book(spell_range="20 metros"), "def", settings.knowledge_path)
    data = library.get(RECORD).json()
    assert data["situacao"] == "extraido" and data["revisao_desatualizada"] is True
    assert data["conteudo"]["alcance"] == "20 metros"
    assert data["correcoes"][0]["atual"] is False


def test_importing_one_book_does_not_touch_another(library, settings):
    save(build_book("dmg"), "xyz", settings.knowledge_path)
    save(build_book(), "abc", settings.knowledge_path)
    assert len(library.get(URL).json()["livros"]) == 2
    assert library.get(f"{URL}/registros/dmg:magia:chuva-de-queijo").status_code == 200

from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import SENHA, cadastrar


def nomes(resposta):
    return [p["nome"] for p in resposta.json()["itens"]]


def variacao(produto, i=0):
    return produto["variacoes"][i]["id"]


def adicionar(c, variacao_id, quantidade=1):
    return c.post(
        "/api/carrinho/itens", json={"variacao_id": variacao_id, "quantidade": quantidade}
    )


def test_preco_com_e_sem_promocao(visitante, criar_produto):
    criar_produto("Sem Promo")
    criar_produto("Com Promo", preco_promocional="30.00")
    itens = {p["nome"]: p for p in visitante.get("/api/produtos").json()["itens"]}
    # O site antigo mostrava R$ 0,00 quando não havia promoção.
    assert (itens["Sem Promo"]["preco"], itens["Sem Promo"]["preco_original"]) == ("40.00", None)
    assert (itens["Com Promo"]["preco"], itens["Com Promo"]["preco_original"]) == ("30.00", "40.00")


def test_custo_nunca_e_publico(visitante, criar_produto):
    produto = criar_produto()
    lista = visitante.get("/api/produtos").text
    detalhe = visitante.get(f"/api/produtos/{produto['slug']}").text
    assert "Batom" in lista and "Batom" in detalhe
    for corpo in (lista, detalhe):
        assert "17.31" not in corpo and "preco_compra" not in corpo


def test_busca_sem_acento_e_por_categoria(visitante, criar_produto):
    criar_produto("Máscara de Cílios")
    criar_produto("Shampoo", categoria="Cabelos")
    assert nomes(visitante.get("/api/produtos?busca=mascara CILIOS")) == ["Máscara de Cílios"]
    assert nomes(visitante.get("/api/produtos?busca=cabelos")) == ["Shampoo"]
    assert nomes(visitante.get("/api/produtos", params={"busca": "%"})) == []


def test_filtros_ordenacao_e_paginacao(visitante, criar_produto):
    criar_produto("Aa", preco="10.00", marca="X")
    criar_produto("Bb", preco="90.00", preco_promocional="20.00", marca="Y")
    criar_produto(
        "Cc", preco="25.00", marca="Z", variacoes=[{"nome": "G", "preco_adicional": "10.00"}]
    )

    def buscar(**p):
        return nomes(visitante.get("/api/produtos", params=p))

    assert buscar(ordenacao="menor_preco") == ["Aa", "Bb", "Cc"]
    assert buscar(ordenacao="maior_preco") == ["Cc", "Bb", "Aa"]
    assert buscar(preco_min=15, preco_max=30) == ["Bb"]
    assert buscar(marca=["X", "Z"], ordenacao="nome") == ["Aa", "Cc"]
    assert buscar(ofertas=True) == ["Bb"]
    pagina = visitante.get("/api/produtos?por_pagina=2&pagina=9&ordenacao=nome").json()
    assert (pagina["pagina"], pagina["paginas"], pagina["total"]) == (2, 2, 3)


def test_produto_inativo_ou_arquivado_some(visitante, admin, criar_produto):
    inativo = criar_produto("Inativo", ativo=False)
    arquivado = criar_produto("Arquivado")
    admin.delete(f"/api/admin/produtos/{arquivado['id']}")
    assert nomes(visitante.get("/api/produtos")) == []
    for p in (inativo, arquivado):
        assert visitante.get(f"/api/produtos/{p['slug']}").status_code == 404
        assert adicionar(visitante, variacao(p)).status_code == 404


def test_carrinho_de_visitante(visitante, criar_produto):
    p = criar_produto(variacoes=[{"nome": "G", "preco_adicional": "5.50", "estoque_inicial": 5}])
    carrinho = adicionar(visitante, variacao(p), 2).json()
    assert (carrinho["quantidade"], carrinho["subtotal"]) == (2, "91.00")
    carrinho = adicionar(visitante, variacao(p)).json()
    item = carrinho["itens"][0]
    assert item["quantidade"] == 3
    r = visitante.patch(f"/api/carrinho/itens/{item['id']}", json={"quantidade": 1})
    assert r.json()["subtotal"] == "45.50"
    assert visitante.delete(f"/api/carrinho/itens/{item['id']}").json()["itens"] == []


def test_carrinho_respeita_estoque(visitante, criar_produto):
    p = criar_produto()
    assert adicionar(visitante, variacao(p), 4).status_code == 201
    r = adicionar(visitante, variacao(p), 2)
    assert r.status_code == 409 and "5" in r.json()["detail"]
    for quantidade in (0, -1):
        assert adicionar(visitante, variacao(p), quantidade).status_code == 422


def test_carrinho_avisa_quando_estoque_cai(visitante, admin, criar_produto):
    p = criar_produto()
    adicionar(visitante, variacao(p), 4)

    def ajustar(saldo):
        admin.post(
            "/api/admin/estoque/movimentacoes",
            json={"variacao_id": variacao(p), "tipo": "ajuste", "quantidade": saldo},
        )
        return visitante.get("/api/carrinho").json()

    assert ajustar(2)["itens"][0]["problema"] == "estoque_insuficiente"
    zerado = ajustar(0)
    assert zerado["itens"][0]["problema"] == "indisponivel"
    assert (zerado["quantidade"], float(zerado["subtotal"])) == (0, 0)


def test_carrinhos_isolados(novo_cliente, criar_produto):
    p = criar_produto()
    a, b = novo_cliente(), novo_cliente()
    item = adicionar(a, variacao(p)).json()["itens"][0]["id"]
    adicionar(b, variacao(p))
    assert b.patch(f"/api/carrinho/itens/{item}", json={"quantidade": 3}).status_code == 404
    assert b.delete(f"/api/carrinho/itens/{item}").status_code == 404
    assert novo_cliente().delete(f"/api/carrinho/itens/{item}").status_code == 404


def test_uniao_de_carrinhos_no_login(novo_cliente, criar_produto):
    p = criar_produto(
        variacoes=[{"nome": "P", "estoque_inicial": 5}, {"nome": "G", "estoque_inicial": 5}]
    )
    conta = novo_cliente()
    adicionar(conta, variacao(p, 0), 2)
    cadastrar(conta, "ana@teste.com")
    assert conta.get("/api/carrinho").json()["quantidade"] == 2

    outro = novo_cliente()
    adicionar(outro, variacao(p, 0), 4)
    adicionar(outro, variacao(p, 1), 1)
    outro.post("/api/auth/login", json={"email": "ana@teste.com", "senha": SENHA})
    # 2 + 4 passa do estoque de 5: fica limitado.
    assert [i["quantidade"] for i in outro.get("/api/carrinho").json()["itens"]] == [5, 1]
    assert "janine_carrinho" not in outro.cookies
    outro.post("/api/auth/logout")
    assert outro.get("/api/carrinho").json()["itens"] == []


def test_uniao_de_carrinhos_preserva_quantidade_quando_estoque_zera(
    admin, novo_cliente, criar_produto
):
    p = criar_produto(variacoes=[{"nome": "P", "estoque_inicial": 5}])
    conta = novo_cliente()
    adicionar(conta, variacao(p), 3)
    cadastrar(conta, "ana@teste.com")

    visitante = novo_cliente()
    adicionar(visitante, variacao(p), 2)
    admin.post(
        "/api/admin/estoque/movimentacoes",
        json={"variacao_id": variacao(p), "tipo": "ajuste", "quantidade": 0},
    )

    visitante.post("/api/auth/login", json={"email": "ana@teste.com", "senha": SENHA})
    carrinho = visitante.get("/api/carrinho").json()
    assert carrinho["itens"][0]["quantidade"] == 3
    assert carrinho["itens"][0]["problema"] == "indisponivel"


def test_cliques_simultaneos_no_carrinho(cliente, novo_cliente, criar_produto):
    p = criar_produto()
    cookie = cliente.cookies["janine_sessao"]

    def clicar(_):
        c = novo_cliente()
        c.cookies.set("janine_sessao", cookie)
        return adicionar(c, variacao(p)).status_code

    with ThreadPoolExecutor(8) as grupo:
        codigos = list(grupo.map(clicar, range(8)))
    assert sorted(codigos) == [201] * 5 + [409] * 3
    assert cliente.get("/api/carrinho").json()["quantidade"] == 5


@pytest.mark.parametrize(("cpf", "codigo"), [("529.982.247-25", 200), ("111.111.111-11", 422)])
def test_perfil(cliente, cpf, codigo):
    r = cliente.put(
        "/api/conta/perfil", json={"nome": "Ana", "cpf": cpf, "telefone": "(21) 99999-0000"}
    )
    assert r.status_code == codigo
    if codigo == 200:
        assert (r.json()["cpf"], r.json()["telefone"]) == ("52998224725", "21999990000")


def test_endereco_de_outra_pessoa(cliente, novo_cliente):
    corpo = {
        "cep": "20000-000",
        "uf": "rj",
        "cidade": "Rio",
        "bairro": "C",
        "rua": "A",
        "numero": "1",
    }
    endereco = cliente.post("/api/conta/enderecos", json=corpo).json()
    assert (endereco["cep"], endereco["uf"]) == ("20000000", "RJ")
    outra = novo_cliente()
    cadastrar(outra, "outra@teste.com")
    caminho = f"/api/conta/enderecos/{endereco['id']}"
    assert outra.put(caminho, json=corpo).status_code == 404
    assert outra.delete(caminho).status_code == 404
    assert novo_cliente().get("/api/conta/enderecos").status_code == 401

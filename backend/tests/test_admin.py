import io
from concurrent.futures import ThreadPoolExecutor

import pytest
from PIL import Image

from app.main import app

ROTAS_ADMIN = [
    (metodo.upper(), caminho)
    for caminho, operacoes in app.openapi()["paths"].items()
    if caminho.startswith("/api/admin")
    for metodo in operacoes
]


def foto(formato="JPEG", tamanho=(2000, 1000)):
    buffer = io.BytesIO()
    Image.new("RGB", tamanho, "#E98576").save(buffer, formato)
    return buffer.getvalue()


def enviar(admin, produto, conteudo, nome="foto.jpg"):
    return admin.post(
        f"/api/admin/produtos/{produto['id']}/imagens", files={"arquivo": (nome, conteudo)}
    )


def test_ha_rotas_admin_para_conferir():
    assert len(ROTAS_ADMIN) >= 15


@pytest.mark.parametrize(("metodo", "caminho"), ROTAS_ADMIN)
def test_admin_fechado(visitante, cliente, metodo, caminho):
    for nome in ("produto_id", "categoria_id", "imagem_id"):
        caminho = caminho.replace(f"{{{nome}}}", "1")
    assert visitante.request(metodo, caminho).status_code == 401
    assert cliente.request(metodo, caminho).status_code == 403


def test_editar_produto(admin, visitante, criar_produto):
    p = criar_produto()
    corpo = {
        **{k: p[k] for k in ("marca", "categoria_id")},
        "nome": "Batom Novo",
        "preco": "50.00",
        "variacoes": [
            {"id": p["variacoes"][0]["id"], "nome": "Nude", "estoque_inicial": 999},
            {"nome": "Rosa", "cor_hex": "#FFAABB", "estoque_inicial": 3},
        ],
    }
    r = admin.put(f"/api/admin/produtos/{p['id']}", json=corpo)
    assert r.status_code == 200, r.text
    # Editar não altera o saldo de variação existente; o endereço do produto continua igual.
    assert [(v["nome"], v["estoque"]) for v in r.json()["variacoes"]] == [("Nude", 5), ("Rosa", 3)]
    assert r.json()["slug"] == p["slug"]
    assert visitante.get("/api/produtos?busca=novo").json()["total"] == 1


def test_trocar_nomes_e_skus_de_variacoes_no_mesmo_salvamento(admin, criar_produto):
    p = criar_produto(
        variacoes=[
            {"nome": "P", "sku": "SKU-P", "estoque_inicial": 2},
            {"nome": "M", "sku": "SKU-M", "estoque_inicial": 4},
        ]
    )
    v_p, v_m = p["variacoes"]
    corpo = {
        **{k: p[k] for k in ("nome", "marca", "categoria_id", "preco")},
        "variacoes": [
            {"id": v_p["id"], "nome": "M", "sku": "SKU-M"},
            {"id": v_m["id"], "nome": "P", "sku": "SKU-P"},
        ],
    }
    r = admin.put(f"/api/admin/produtos/{p['id']}", json=corpo)
    assert r.status_code == 200, r.text
    assert [(v["id"], v["nome"], v["sku"]) for v in r.json()["variacoes"]] == [
        (v_p["id"], "M", "SKU-M"),
        (v_m["id"], "P", "SKU-P"),
    ]


def test_editar_categoria_devolve_total_de_produtos(admin, criar_produto):
    p = criar_produto()
    r = admin.put(
        f"/api/admin/categorias/{p['categoria_id']}",
        json={"nome": "Maquiagem", "descricao": "Nova", "ordem": 1, "ativa": True},
    )
    assert r.status_code == 200, r.text
    assert r.json()["total_produtos"] == 1


def test_dashboard_considera_apenas_produtos_visiveis_na_loja(admin, criar_produto):
    p_ativo = criar_produto("Visível", variacoes=[{"nome": "Único", "estoque_inicial": 2}])
    criar_produto("Inativo", ativo=False, variacoes=[{"nome": "Único", "estoque_inicial": 0}])
    p_sem_var = criar_produto(
        "Sem Variação Ativa", variacoes=[{"nome": "Único", "estoque_inicial": 0, "ativa": False}]
    )
    cat_inativa = admin.post(
        "/api/admin/categorias", json={"nome": "Oculta", "ativa": False}
    ).json()
    admin.post(
        "/api/admin/produtos",
        json={
            "nome": "Categoria Oculta",
            "marca": "M",
            "categoria_id": cat_inativa["id"],
            "preco": "10.00",
            "variacoes": [{"nome": "Único", "estoque_inicial": 0}],
        },
    )
    assert p_ativo["id"] != p_sem_var["id"]
    painel = admin.get("/api/admin/dashboard").json()
    assert (
        painel["produtos_ativos"],
        painel["unidades"],
        painel["estoque_baixo"],
        painel["esgotados"],
    ) == (1, 2, 1, 0)
    assert [a["produto"] for a in painel["alertas"]] == ["Visível"]


@pytest.mark.parametrize(
    "mudanca",
    [
        {"preco": "0"},
        {"preco": "-5"},
        {"preco_promocional": "40.00"},
        {"variacoes": []},
        {"variacoes": [{"nome": "A"}, {"nome": "a"}]},
        {"categoria_id": 999},
        {"nome": " "},
    ],
)
def test_produto_invalido(admin, criar_produto, mudanca):
    p = criar_produto()
    corpo = {
        "nome": "X1",
        "marca": "M",
        "categoria_id": p["categoria_id"],
        "preco": "40.00",
        "variacoes": [{"nome": "Único"}],
        **mudanca,
    }
    assert admin.post("/api/admin/produtos", json=corpo).status_code == 422
    assert admin.get("/api/admin/produtos").json()["total"] == 1


def test_sku_repetido(admin, criar_produto):
    p = criar_produto(variacoes=[{"nome": "A", "sku": "S1"}])
    corpo = {
        "nome": "Outro",
        "marca": "M",
        "categoria_id": p["categoria_id"],
        "preco": "1.00",
        "variacoes": [{"nome": "A", "sku": "S1"}],
    }
    assert admin.post("/api/admin/produtos", json=corpo).status_code == 409


def test_variacao_de_outro_produto(admin, criar_produto):
    a, b = criar_produto("A1"), criar_produto("B1")
    corpo = {
        "nome": "A1",
        "marca": "M",
        "categoria_id": a["categoria_id"],
        "preco": "1.00",
        "variacoes": [{"id": b["variacoes"][0]["id"], "nome": "Roubada"}],
    }
    assert admin.put(f"/api/admin/produtos/{a['id']}", json=corpo).status_code == 422


def test_nomes_iguais_geram_enderecos_diferentes(criar_produto):
    assert [criar_produto()["slug"] for _ in range(3)] == [
        "batom-liquido",
        "batom-liquido-2",
        "batom-liquido-3",
    ]


def test_categoria_com_produtos_nao_e_excluida(admin, criar_produto):
    p = criar_produto()
    caminho = f"/api/admin/categorias/{p['categoria_id']}"
    assert admin.delete(caminho).status_code == 409
    assert admin.get(f"/api/admin/produtos/{p['id']}").status_code == 200
    assert admin.post("/api/admin/categorias", json={"nome": "Maquiagem"}).status_code == 409


def test_movimentacoes(admin, criar_produto):
    p = criar_produto()

    def mover(tipo, quantidade):
        return admin.post(
            "/api/admin/estoque/movimentacoes",
            json={"variacao_id": p["variacoes"][0]["id"], "tipo": tipo, "quantidade": quantidade},
        )

    assert mover("entrada", 10).json()["saldo"] == 15
    assert mover("saida", 4).json()["quantidade"] == -4
    assert mover("ajuste", 2).json()["quantidade"] == -9
    assert mover("saida", 3).status_code == 409
    assert mover("entrada", 0).status_code == 422
    historico = admin.get("/api/admin/estoque/movimentacoes").json()["itens"]
    assert [m["saldo"] for m in historico] == [2, 11, 15, 5]
    assert historico[0]["responsavel"] == "Janine"
    painel = admin.get("/api/admin/dashboard").json()
    assert (painel["unidades"], painel["estoque_baixo"], painel["esgotados"]) == (2, 1, 0)


def test_saidas_simultaneas_nao_furam_o_saldo(admin, novo_cliente, criar_produto):
    p = criar_produto()
    cookie = admin.cookies["janine_sessao"]

    def retirar(_):
        c = novo_cliente()
        c.cookies.set("janine_sessao", cookie)
        return c.post(
            "/api/admin/estoque/movimentacoes",
            json={"variacao_id": p["variacoes"][0]["id"], "tipo": "saida", "quantidade": 1},
        ).status_code

    with ThreadPoolExecutor(8) as grupo:
        codigos = list(grupo.map(retirar, range(8)))
    assert sorted(codigos) == [201] * 5 + [409] * 3
    assert admin.get("/api/admin/estoque").json()[0]["estoque"] == 0


def test_enviar_ordenar_e_excluir_fotos(admin, visitante, criar_produto):
    p = criar_produto()
    a = enviar(admin, p, foto()).json()
    b = enviar(admin, p, foto("PNG")).json()
    r = visitante.get(a["url"])
    assert r.headers["content-type"] == "image/webp"
    with Image.open(io.BytesIO(r.content)) as imagem:
        assert imagem.size == (1600, 800)

    caminho = f"/api/admin/produtos/{p['id']}/imagens"
    assert admin.put(f"{caminho}/ordem", json={"ids": [b["id"], a["id"]]}).status_code == 204
    assert visitante.get("/api/produtos").json()["itens"][0]["imagem"] == b["url"]
    assert admin.put(f"{caminho}/ordem", json={"ids": [b["id"]]}).status_code == 422
    assert admin.delete(f"{caminho}/{b['id']}").status_code == 204
    assert visitante.get(b["url"]).status_code == 404


@pytest.mark.parametrize(
    "conteudo", [b"", b"<?php system($_GET[0]);", b"<svg onload=alert(1)>", foto()[:200]]
)
def test_arquivo_que_nao_e_foto(admin, criar_produto, conteudo):
    assert enviar(admin, criar_produto(), conteudo).status_code == 415


def test_foto_grande_demais(admin, criar_produto):
    assert enviar(admin, criar_produto(), b"0" * (8 * 1024 * 1024 + 1)).status_code == 413
    assert enviar(admin, criar_produto(), b"0" * (11 * 1024 * 1024)).status_code == 413


def test_gerar_produtos_exemplo(admin, visitante):
    # Reaproveita categoria já existente em vez de falhar com nome repetido.
    admin.post("/api/admin/categorias", json={"nome": "Maquiagem"})
    r = admin.post("/api/admin/produtos/exemplos")
    assert r.status_code == 201, r.text
    assert admin.get("/api/admin/produtos").json()["total"] == 12
    assert len(admin.get("/api/admin/categorias").json()) == 5
    assert visitante.get("/api/produtos").json()["total"] == 12
    # Não duplica quando já há produtos cadastrados.
    assert admin.post("/api/admin/produtos/exemplos").status_code == 409

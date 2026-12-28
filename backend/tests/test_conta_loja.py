import asyncio

import pytest
from conftest import SENHA, cadastrar
from sqlalchemy import func, select

from app import main
from app.models import Carrinho, Endereco, Sessao, Usuario
from app.services.texto import cnpj_valido

ENDERECO = {
    "cep": "20000-000",
    "uf": "rj",
    "cidade": "Rio",
    "bairro": "Centro",
    "rua": "A",
    "numero": "1",
}
NOVA = "outra-senha-456"


def entrar(c, senha, email="cliente@teste.com"):
    return c.post("/api/auth/login", json={"email": email, "senha": senha}).status_code


def test_trocar_senha_desconecta_outros_aparelhos(cliente, novo_cliente):
    outro = novo_cliente()
    assert entrar(outro, SENHA) == 200
    r = cliente.post("/api/conta/senha", json={"senha_atual": SENHA, "senha_nova": NOVA})
    assert r.status_code == 200
    assert cliente.get("/api/auth/eu").json()["email"] == "cliente@teste.com"
    assert outro.get("/api/auth/eu").json() is None
    assert entrar(outro, SENHA) == 401
    assert entrar(outro, NOVA) == 200


def test_trocar_senha_invalida_link_de_recuperacao(cliente, visitante, emails):
    visitante.post("/api/auth/esqueci-senha", json={"email": "cliente@teste.com"})
    token = emails[-1][2]
    cliente.post("/api/conta/senha", json={"senha_atual": SENHA, "senha_nova": NOVA})
    r = visitante.post("/api/auth/redefinir-senha", json={"token": token, "senha": SENHA})
    assert r.status_code == 400


def test_senha_atual_errada_e_limitada(cliente):
    corpo = {"senha_atual": "errada-errada", "senha_nova": NOVA}
    codigos = [cliente.post("/api/conta/senha", json=corpo).status_code for _ in range(9)]
    assert codigos == [400] * 8 + [429]
    assert cliente.post("/api/conta/excluir", json={"confirmacao": SENHA}).status_code == 429


def test_conta_exige_login(visitante):
    assert visitante.get("/api/conta/dados").status_code == 401
    assert visitante.post("/api/conta/excluir", json={"confirmacao": "x"}).status_code == 401
    r = visitante.post("/api/conta/senha", json={"senha_atual": "x", "senha_nova": NOVA})
    assert r.status_code == 401


def test_excluir_conta_apaga_so_os_dados_dela(cliente, novo_cliente, criar_produto, db):
    outra = novo_cliente()
    cadastrar(outra, "outra@teste.com")
    variacao = criar_produto()["variacoes"][0]["id"]
    for c in (cliente, outra):
        c.post("/api/conta/enderecos", json=ENDERECO)
        c.post("/api/carrinho/itens", json={"variacao_id": variacao, "quantidade": 1})

    r = cliente.post("/api/conta/excluir", json={"confirmacao": "errada-errada"})
    assert r.status_code == 400
    assert cliente.post("/api/conta/excluir", json={"confirmacao": SENHA}).status_code == 204

    assert cliente.get("/api/auth/eu").json() is None
    assert entrar(novo_cliente(), SENHA) == 401
    assert outra.get("/api/carrinho").json()["quantidade"] == 1
    contar = lambda modelo: db.scalar(select(func.count()).select_from(modelo))  # noqa: E731
    assert (contar(Endereco), contar(Carrinho)) == (1, 1)
    # Restam a outra cliente e a administradora.
    assert (contar(Usuario), contar(Sessao)) == (2, 2)


def test_conta_google_confirma_com_email(cliente, db):
    usuario = db.scalar(select(Usuario))
    usuario.senha_hash, usuario.google_sub = None, "google-1"
    db.commit()
    r = cliente.post("/api/conta/senha", json={"senha_atual": "x", "senha_nova": NOVA})
    assert r.status_code == 409
    assert (
        cliente.post("/api/conta/excluir", json={"confirmacao": "outro@x.com"}).status_code == 400
    )
    r = cliente.post("/api/conta/excluir", json={"confirmacao": " Cliente@teste.com "})
    assert r.status_code == 204


def test_admin_nao_se_exclui(admin):
    assert admin.post("/api/conta/excluir", json={"confirmacao": SENHA}).status_code == 403


def test_baixar_dados(cliente, criar_produto):
    variacao = criar_produto()["variacoes"][0]["id"]
    cliente.post("/api/conta/enderecos", json=ENDERECO)
    cliente.post("/api/carrinho/itens", json={"variacao_id": variacao, "quantidade": 2})
    r = cliente.get("/api/conta/dados")
    assert "attachment" in r.headers["content-disposition"]
    dados = r.json()
    assert dados["email"] == "cliente@teste.com"
    assert dados["enderecos"][0]["cidade"] == "Rio"
    assert dados["carrinho"] == [{"produto": "Batom Líquido", "variacao": "Único", "quantidade": 2}]
    assert "senha" not in r.text
    assert "google_sub" not in r.text


def test_loja_vazia_e_preenchida(admin, visitante):
    vazia = visitante.get("/api/loja").json()
    assert vazia["paginas"] == [] and vazia["whatsapp"] == ""
    assert visitante.get("/api/paginas/privacidade").status_code == 404

    corpo = {
        "whatsapp": "(21) 99999-8888",
        "instagram": "https://www.instagram.com/janine.cosmeticos/?hl=pt",
        "facebook": "@janine",
        "cnpj": "11.222.333/0001-81",
        "email": "Contato@Teste.com",
        "privacidade": "  Texto da política.  ",
    }
    # Duas vezes: a primeira cria a linha, a segunda atualiza.
    for _ in range(2):
        assert admin.put("/api/admin/loja", json=corpo).status_code == 200
    loja = visitante.get("/api/loja").json()
    assert loja["whatsapp"] == "21999998888"
    assert (loja["instagram"], loja["facebook"]) == ("janine.cosmeticos", "janine")
    assert (loja["cnpj"], loja["email"]) == ("11222333000181", "contato@teste.com")
    assert loja["paginas"] == [{"slug": "privacidade", "titulo": "Política de privacidade"}]
    assert "privacidade" not in loja
    assert visitante.get("/api/paginas/privacidade").json()["texto"] == "Texto da política."
    assert visitante.get("/api/paginas/trocas").status_code == 404

    assert admin.put("/api/admin/loja", json={}).status_code == 200
    assert visitante.get("/api/loja").json() == vazia


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("cnpj", "11.222.333/0001-82"),
        ("whatsapp", "9999"),
        ("email", "sem-arroba"),
        ("instagram", "https://outro.com/janine"),
        ("instagram", "a" * 31),
        ("facebook", "javascript:alert(1)"),
    ],
)
def test_loja_recusa_contato_invalido(admin, campo, valor):
    r = admin.put("/api/admin/loja", json={campo: valor})
    assert r.status_code == 422
    assert list(r.json()["campos"]) == [campo]


def test_configuracao_so_para_admin(visitante, cliente):
    for c, codigo in ((visitante, 401), (cliente, 403)):
        assert c.get("/api/admin/loja").status_code == codigo
        assert c.put("/api/admin/loja", json={}).status_code == codigo


def test_cnpj_com_letras():
    # Exemplo publicado pela Receita Federal.
    assert cnpj_valido("12ABC34501DE35")
    assert not cnpj_valido("12ABC34501DE36")


def test_limpeza_continua_depois_de_uma_falha(monkeypatch):
    chamadas = []

    def limpar():
        chamadas.append(1)
        if len(chamadas) == 1:
            raise RuntimeError("banco fora do ar")

    async def rodar():
        tarefa = asyncio.create_task(main.limpar_periodicamente())
        for _ in range(200):
            await asyncio.sleep(0.01)
            if len(chamadas) >= 2:
                break
        tarefa.cancel()

    monkeypatch.setattr(main, "limpar_expirados", limpar)
    monkeypatch.setattr(main, "INTERVALO_LIMPEZA", 0)
    asyncio.run(rodar())
    assert len(chamadas) >= 2


def test_categoria_acompanha_item_sem_foto(admin, visitante, criar_produto):
    variacao = criar_produto()["variacoes"][0]["id"]
    r = visitante.post("/api/carrinho/itens", json={"variacao_id": variacao, "quantidade": 1})
    assert r.json()["itens"][0]["categoria"] == "Maquiagem"
    assert admin.get("/api/admin/estoque").json()[0]["categoria"] == "Maquiagem"

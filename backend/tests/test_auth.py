from datetime import timedelta

import pytest
from conftest import SENHA, cadastrar
from sqlalchemy import select, update

from app.models import Carrinho, Endereco, Sessao, TokenEmail, Usuario
from app.security import agora
from app.services import google


def test_cadastro_login_e_logout(visitante, emails):
    usuario = cadastrar(visitante, "Ana@Teste.com")
    assert usuario["email"] == "ana@teste.com"
    assert usuario["papel"] == "cliente"
    assert "senha" not in str({k: v for k, v in usuario.items() if k != "tem_senha"})
    assert emails[0][0] == "verificar"

    token = visitante.cookies["janine_sessao"]
    assert visitante.get("/api/auth/eu").json()["id"] == usuario["id"]
    visitante.post("/api/auth/logout")
    assert visitante.get("/api/auth/eu").json() is None
    # O cookie antigo também deixa de valer no servidor.
    visitante.cookies.set("janine_sessao", token)
    assert visitante.get("/api/auth/eu").json() is None


def test_cookie_de_sessao_protegido(visitante):
    r = visitante.post(
        "/api/auth/cadastro", json={"nome": "Ana", "email": "a@teste.com", "senha": SENHA}
    )
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_nao_aceita_papel_no_cadastro(visitante):
    r = visitante.post(
        "/api/auth/cadastro",
        json={"nome": "Ana", "email": "a@teste.com", "senha": SENHA, "papel": "admin"},
    )
    assert r.json()["papel"] == "cliente"


def test_email_repetido(cliente, novo_cliente):
    r = novo_cliente().post(
        "/api/auth/cadastro", json={"nome": "Ana", "email": "CLIENTE@teste.com", "senha": SENHA}
    )
    assert r.status_code == 409


@pytest.mark.parametrize("email", ["cliente@teste.com", "ninguem@teste.com", "' OR 1=1 --@x.com"])
def test_login_errado(cliente, novo_cliente, email):
    r = novo_cliente().post("/api/auth/login", json={"email": email, "senha": "errada-123"})
    assert r.status_code in (401, 422)


def test_validacao_nao_devolve_a_senha(visitante):
    r = visitante.post(
        "/api/auth/cadastro", json={"nome": "Ana", "email": "a@teste.com", "senha": "curta1"}
    )
    assert r.status_code == 422
    assert "curta1" not in r.text
    assert r.json()["campos"] == {"senha": "Use ao menos 8 caracteres"}


def test_limite_de_tentativas(cliente, novo_cliente):
    c = novo_cliente()
    corpo = {"email": "cliente@teste.com", "senha": "errada-123"}
    codigos = [c.post("/api/auth/login", json=corpo).status_code for _ in range(9)]
    assert codigos == [401] * 8 + [429]


def test_sessao_expirada(cliente, db):
    db.execute(update(Sessao).values(expira_em=agora() - timedelta(seconds=1)))
    db.commit()
    assert cliente.get("/api/auth/eu").json() is None


def test_origem_de_outro_site_bloqueada(cliente):
    r = cliente.post("/api/auth/logout", headers={"Origin": "https://malicioso.com"})
    assert r.status_code == 403
    assert cliente.get("/api/auth/eu").json() is not None
    r = cliente.post("/api/auth/logout", headers={"Origin": "http://testserver"})
    assert r.status_code == 204


def test_redefinir_senha(cliente, novo_cliente, emails):
    outro = novo_cliente()
    outro.post("/api/auth/esqueci-senha", json={"email": "cliente@teste.com"})
    _, destino, token = emails[-1]
    assert destino == "cliente@teste.com"

    corpo = {"token": token, "senha": "senha-nova-456"}
    assert outro.post("/api/auth/redefinir-senha", json=corpo).status_code == 200
    # Sessões abertas caem e o link não funciona de novo.
    assert cliente.get("/api/auth/eu").json() is None
    assert outro.post("/api/auth/redefinir-senha", json=corpo).status_code == 400

    def login(senha):
        r = outro.post("/api/auth/login", json={"email": "cliente@teste.com", "senha": senha})
        return r.status_code

    assert login(SENHA) == 401
    assert login("senha-nova-456") == 200


def test_esqueci_senha_nao_revela_contas(cliente, novo_cliente, emails):
    c = novo_cliente()
    a = c.post("/api/auth/esqueci-senha", json={"email": "cliente@teste.com"})
    b = c.post("/api/auth/esqueci-senha", json={"email": "ninguem@teste.com"})
    assert (a.status_code, a.json()) == (b.status_code, b.json())


def test_token_expirado_ou_de_outro_tipo(visitante, emails, db):
    cadastrar(visitante, "ana@teste.com")
    token = emails[0][2]
    r = visitante.post("/api/auth/redefinir-senha", json={"token": token, "senha": SENHA})
    assert r.status_code == 400
    db.execute(update(TokenEmail).values(expira_em=agora() - timedelta(seconds=1)))
    db.commit()
    assert visitante.post("/api/auth/verificar-email", json={"token": token}).status_code == 400


def test_verificar_email(visitante, emails):
    cadastrar(visitante, "ana@teste.com")
    r = visitante.post("/api/auth/verificar-email", json={"token": emails[0][2]})
    assert r.status_code == 200
    assert visitante.get("/api/auth/eu").json()["email_verificado"] is True


# Google


def entrar_com_google(c, monkeypatch, email="ana@gmail.com", sub="g-1", proximo="/", state=None):
    monkeypatch.setattr(google, "trocar_codigo", lambda codigo, verificador: "id-token")
    monkeypatch.setattr(
        google, "validar_id_token", lambda t, nonce: google.PerfilGoogle(sub, email, "Ana Google")
    )
    r = c.get("/api/auth/google/inicio", params={"proximo": proximo}, follow_redirects=False)
    assert r.status_code == 303
    enviado = r.next_request.url.params
    assert enviado["code_challenge_method"] == "S256"
    return c.get(
        "/api/auth/google/callback",
        params={"code": "abc", "state": state or enviado["state"]},
        follow_redirects=False,
    )


def test_google_cria_conta_e_reconhece_depois(novo_cliente, monkeypatch):
    c = novo_cliente()
    r = entrar_com_google(c, monkeypatch, proximo="/carrinho")
    assert r.headers["location"] == "http://testserver/carrinho"
    eu = c.get("/api/auth/eu").json()
    assert eu["email_verificado"] and not eu["tem_senha"]
    outro = novo_cliente()
    entrar_com_google(outro, monkeypatch, email="mudou@gmail.com")
    assert outro.get("/api/auth/eu").json()["id"] == eu["id"]


def test_google_state_invalido(visitante, monkeypatch):
    r = entrar_com_google(visitante, monkeypatch, state="forjado")
    assert r.headers["location"].endswith("/entrar?erro=google")
    assert visitante.get("/api/auth/eu").json() is None


def test_google_callback_sem_inicio(visitante):
    r = visitante.get("/api/auth/google/callback?code=a&state=b", follow_redirects=False)
    assert r.headers["location"].endswith("/entrar?erro=google")


@pytest.mark.parametrize("destino", ["https://mal.com", "//mal.com", "/\\mal.com", "/a\r\nX: y"])
def test_google_sem_redirecionamento_aberto(visitante, monkeypatch, destino):
    r = entrar_com_google(visitante, monkeypatch, proximo=destino)
    assert r.headers["location"] == "http://testserver/"


def test_google_descarta_conta_criada_por_terceiro(
    novo_cliente, monkeypatch, db, criar_produto
):
    invasor = novo_cliente()
    cadastrar(invasor, "ana@gmail.com")
    produto = criar_produto()
    assert (
        invasor.post(
            "/api/carrinho/itens",
            json={"variacao_id": produto["variacoes"][0]["id"], "quantidade": 1},
        ).status_code
        == 201
    )
    endereco = {
        "cep": "20000-000",
        "uf": "rj",
        "cidade": "Rio",
        "bairro": "Centro",
        "rua": "A",
        "numero": "1",
    }
    assert invasor.post("/api/conta/enderecos", json=endereco).status_code == 201

    dona = novo_cliente()
    entrar_com_google(dona, monkeypatch)
    assert dona.get("/api/auth/eu").json()["tem_senha"] is False
    assert invasor.get("/api/auth/eu").json() is None
    r = invasor.post("/api/auth/login", json={"email": "ana@gmail.com", "senha": SENHA})
    assert r.status_code == 401
    assert db.scalars(select(Endereco)).all() == []
    assert db.scalars(select(Carrinho)).all() == []


def test_google_vincula_conta_verificada_sem_perder_senha(novo_cliente, monkeypatch, emails, db):
    c = novo_cliente()
    cadastrar(c, "ana@gmail.com")
    c.post("/api/auth/verificar-email", json={"token": emails[0][2]})
    entrar_com_google(novo_cliente(), monkeypatch)
    usuario = db.scalars(select(Usuario)).one()
    assert usuario.senha_hash and usuario.google_sub == "g-1"


def test_admin_nao_entra_pelo_google(admin, novo_cliente, monkeypatch):
    c = novo_cliente()
    r = entrar_com_google(c, monkeypatch, email="admin@teste.com")
    assert r.headers["location"].endswith("/entrar?erro=google")
    assert c.get("/api/auth/eu").json() is None

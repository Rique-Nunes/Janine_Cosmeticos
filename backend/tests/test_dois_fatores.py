import base64
import time

import pytest
from conftest import SENHA
from sqlalchemy import select

from app.cli import desativar_2fa
from app.models import CodigoRecuperacao, Usuario
from app.services import doisfatores

RAIZ = "/api/admin/dois-fatores"


class Relogio:
    def __init__(self):
        self.agora = 1_800_000_000

    def time(self):
        return self.agora


@pytest.fixture
def relogio(monkeypatch):
    falso = Relogio()
    monkeypatch.setattr(doisfatores, "time", falso)
    return falso


def codigo(chave, relogio, passos=0):
    return doisfatores.codigo_do_passo(chave, relogio.agora // 30 + passos)


@pytest.fixture
def ativado(admin, relogio):
    chave = admin.post(f"{RAIZ}/iniciar", json={"senha": SENHA}).json()["chave"]
    r = admin.post(f"{RAIZ}/ativar", json={"codigo": codigo(chave, relogio)})
    assert r.status_code == 200
    relogio.agora += 60
    return chave, r.json()["codigos"]


def entrar(c, **extra):
    corpo = {"email": "admin@teste.com", "senha": SENHA, **extra}
    return c.post("/api/auth/login", json=corpo)


def test_codigos_seguem_a_rfc_6238():
    segredo = base64.b32encode(b"12345678901234567890").decode()
    casos = {59: "287082", 1111111109: "081804", 1234567890: "005924", 20000000000: "353130"}
    for segundos, esperado in casos.items():
        assert doisfatores.codigo_do_passo(segredo, segundos // 30) == esperado


def test_sem_ativar_o_login_nao_muda(admin, novo_cliente):
    assert admin.post(f"{RAIZ}/iniciar", json={"senha": "errada"}).status_code == 400
    r = admin.post(f"{RAIZ}/iniciar", json={"senha": SENHA})
    assert r.json()["qr"].startswith("data:image/svg+xml")
    assert admin.post(f"{RAIZ}/ativar", json={"codigo": "000000"}).status_code == 400
    assert admin.get(RAIZ).json() == {"ativo": False, "codigos_restantes": 0}
    assert entrar(novo_cliente()).status_code == 200


def test_login_exige_codigo_de_uso_unico(ativado, novo_cliente, relogio):
    chave, _ = ativado
    c = novo_cliente()
    r = entrar(c)
    assert r.status_code == 401 and "codigo" in r.json()["campos"]
    assert "janine_sessao" not in c.cookies
    assert entrar(c, codigo="000000").status_code == 401
    # Senha errada nem chega ao código: a resposta não diz que ele existe.
    assert "campos" not in entrar(c, senha="errada", codigo=codigo(chave, relogio)).json()

    atual = codigo(chave, relogio)
    assert entrar(c, codigo=f"{atual[:3]} {atual[3:]}").status_code == 200
    assert entrar(novo_cliente(), codigo=atual).status_code == 401
    assert entrar(novo_cliente(), codigo=codigo(chave, relogio, -1)).status_code == 401
    relogio.agora += 30
    assert entrar(novo_cliente(), codigo=codigo(chave, relogio)).status_code == 200
    relogio.agora += 300
    assert entrar(novo_cliente(), codigo=codigo(chave, relogio, -3)).status_code == 401


def test_codigo_de_recuperacao_vale_uma_vez(ativado, admin, novo_cliente, db):
    _, codigos = ativado
    assert len(set(codigos)) == 10
    salvos = db.scalars(select(CodigoRecuperacao.codigo_hash)).all()
    assert not set(salvos) & set(codigos)
    assert entrar(novo_cliente(), codigo=codigos[0].lower()).status_code == 200
    assert entrar(novo_cliente(), codigo=codigos[0]).status_code == 401
    assert admin.get(RAIZ).json() == {"ativo": True, "codigos_restantes": 9}


def test_tentativas_de_codigo_limitadas(ativado, novo_cliente, relogio):
    chave, _ = ativado
    respostas = []
    for i in range(12):
        # Um IP por tentativa: o limite é da conta.
        c = novo_cliente()
        c.headers["X-Forwarded-For"] = f"8.8.8.{i}"
        c._transport.client = (f"8.8.8.{i}", 1)
        respostas.append(entrar(c, codigo="000000").status_code)
    assert respostas == [401] * 10 + [429] * 2
    assert entrar(novo_cliente(), codigo=codigo(chave, relogio)).status_code == 429


def test_ativar_derruba_sessoes_so_com_senha(admin, novo_cliente, relogio):
    outra = novo_cliente()
    entrar(outra)
    chave = admin.post(f"{RAIZ}/iniciar", json={"senha": SENHA}).json()["chave"]
    admin.post(f"{RAIZ}/ativar", json={"codigo": codigo(chave, relogio)})
    assert outra.get("/api/auth/eu").json() is None
    assert admin.get("/api/auth/eu").json()["papel"] == "admin"
    assert admin.post(f"{RAIZ}/iniciar", json={"senha": SENHA}).status_code == 409


def test_desativar_pede_senha_e_codigo(ativado, admin, novo_cliente, relogio, db):
    chave, _ = ativado
    corpo = {"senha": "errada", "codigo": codigo(chave, relogio)}
    assert admin.post(f"{RAIZ}/desativar", json=corpo).status_code == 400
    corpo = {"senha": SENHA, "codigo": "000000"}
    assert admin.post(f"{RAIZ}/desativar", json=corpo).status_code == 400
    corpo["codigo"] = codigo(chave, relogio)
    assert admin.post(f"{RAIZ}/desativar", json=corpo).status_code == 200
    assert entrar(novo_cliente()).status_code == 200
    assert db.scalars(select(CodigoRecuperacao)).all() == []
    assert db.scalars(select(Usuario.totp_segredo)).one() is None


def test_comando_para_quem_perdeu_o_celular(ativado, novo_cliente):
    assert not desativar_2fa("ninguem@teste.com")
    assert desativar_2fa("ADMIN@teste.com")
    assert entrar(novo_cliente()).status_code == 200


def test_recuperar_senha_nao_tira_a_segunda_etapa(ativado, novo_cliente, emails):
    c = novo_cliente()
    c.post("/api/auth/esqueci-senha", json={"email": "admin@teste.com"})
    nova = "cafe-com-bolo-de-fuba"
    corpo = {"token": emails[-1][2], "senha": nova}
    assert c.post("/api/auth/redefinir-senha", json=corpo).status_code == 200
    r = entrar(c, senha=nova)
    assert r.status_code == 401 and "codigo" in r.json()["campos"]


def test_relogio_real_e_usado():
    assert doisfatores.time is time

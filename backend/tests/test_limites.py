from types import SimpleNamespace

import pytest
from conftest import SENHA, cadastrar
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import limites
from app.main import app
from app.models import Aparelho, Carrinho, Usuario


def de(ip):
    """Cliente cuja conexão chega com este IP, como depois do Traefik."""
    return TestClient(app, client=(ip, 50000), headers={"X-Forwarded-For": ip})


def codigos(c, vezes, metodo="GET", caminho="/api/categorias", **extra):
    return [c.request(metodo, caminho, **extra).status_code for _ in range(vezes)]


@pytest.fixture
def poucos(monkeypatch):
    monkeypatch.setattr(limites, "POR_MINUTO", {"leitura": 5, "busca": 3, "escrita": 4, "foto": 6})


def test_excesso_recebe_429_e_outro_ip_segue(poucos):
    a, b = de("8.8.8.8"), de("9.9.9.9")
    assert codigos(a, 6) == [200] * 5 + [429]
    r = a.get("/api/categorias")
    assert int(r.headers["retry-after"]) >= 1
    assert "Tente de novo" in r.json()["detail"]
    assert codigos(b, 1) == [200]


def test_busca_e_escrita_tem_limite_proprio(poucos):
    c = de("8.8.8.8")
    assert codigos(c, 4, caminho="/api/produtos?busca=batom") == [200] * 3 + [429]
    assert codigos(c, 5, "POST", "/api/auth/logout") == [204] * 4 + [429]
    assert codigos(c, 1) == [200]


def test_ipv6_da_mesma_conexao_conta_junto(poucos):
    respostas = [de(f"2001:db8:1:1::{i}").get("/api/categorias").status_code for i in range(1, 7)]
    assert respostas == [200] * 5 + [429]


def test_paginas_montadas_pelo_site_nao_sao_limitadas(poucos):
    site = TestClient(app, client=("172.18.0.7", 50000))
    assert set(codigos(site, 20)) == {200}
    # Com X-Forwarded-For é visita comum, mesmo que o endereço pareça interno.
    assert 429 in codigos(de("172.18.0.7"), 6)


def test_saude_nunca_e_limitada(poucos):
    assert set(codigos(de("8.8.8.8"), 10, caminho="/api/saude")) == {200}


def test_fichas_voltam_com_o_tempo_e_memoria_tem_teto(monkeypatch):
    hora = SimpleNamespace(agora=0.0)
    limitador = limites.Limitador(lambda: hora.agora)
    gastos = [limitador.espera("escrita", "ip") for _ in range(61)]
    assert gastos == [0] * 60 + [1]
    hora.agora = 1.0
    assert limitador.espera("escrita", "ip") == 0
    monkeypatch.setattr(limites, "MAXIMO_DE_CHAVES", 10)
    for i in range(50):
        limitador.espera("leitura", str(i))
    assert len(limitador._baldes) <= 11


def test_um_aviso_por_minuto_no_log():
    hora = SimpleNamespace(agora=0.0)
    limitador = limites.Limitador(lambda: hora.agora)
    assert [limitador.avisar("escrita", "ip") for _ in range(3)] == [True, False, False]
    hora.agora = 61.0
    assert limitador.avisar("escrita", "ip")


def test_carrinhos_de_visitante_por_ip(novo_cliente, criar_produto, db):
    variacao = criar_produto()["variacoes"][0]["id"]
    corpo = {"variacao_id": variacao, "quantidade": 1}
    # Carrinhos novos, um por visitante sem cookie.
    limites.limitador.limpar()
    respostas = []
    for i in range(62):
        if i == 40:
            limites.limitador.limpar()
        respostas.append(novo_cliente().post("/api/carrinho/itens", json=corpo).status_code)
    assert respostas == [201] * 60 + [429] * 2
    assert db.scalar(select(func.count()).select_from(Carrinho)) == 60


def test_cadastro_de_robo(visitante, db):
    corpo = {"nome": "Bot", "email": "bot@teste.com", "senha": SENHA, "recado": "compre já"}
    assert visitante.post("/api/auth/cadastro", json=corpo).status_code == 400
    assert db.scalar(select(func.count()).select_from(Usuario)) == 0


def test_cadastros_por_ip(novo_cliente):
    for i in range(10):
        cadastrar(novo_cliente(), f"p{i}@teste.com")
    corpo = {"nome": "Ana", "email": "p11@teste.com", "senha": SENHA}
    assert novo_cliente().post("/api/auth/cadastro", json=corpo).status_code == 429


def test_dona_entra_mesmo_com_a_conta_sob_ataque(cliente):
    cliente.post("/api/auth/logout")
    errado = {"email": "cliente@teste.com", "senha": "errada-xyz"}
    for i in range(1, 7):
        codigos(de(f"8.8.8.{i}"), 8, "POST", "/api/auth/login", json=errado)
    certo = {"email": "cliente@teste.com", "senha": SENHA}
    # Aparelho desconhecido: a conta está travada, mesmo com a senha certa.
    assert de("7.7.7.7").post("/api/auth/login", json=certo).status_code == 429
    # Aparelho que já entrou nela: passa, mas também tem limite.
    assert cliente.post("/api/auth/login", json=certo).status_code == 200
    # O acesso da dona não destrava a conta para quem ataca.
    assert de("7.7.7.8").post("/api/auth/login", json=errado).status_code == 429
    assert codigos(cliente, 9, "POST", "/api/auth/login", json=errado) == [401] * 8 + [429]


def test_aparelho_vale_so_para_a_propria_conta(cliente, novo_cliente, db):
    cadastrar(novo_cliente(), "outra@teste.com")
    errado = {"email": "outra@teste.com", "senha": "errada-xyz"}
    for i in range(1, 6):
        codigos(de(f"8.8.8.{i}"), 8, "POST", "/api/auth/login", json=errado)
    assert cliente.post("/api/auth/login", json=errado).status_code == 429
    # Trocar a senha esquece os outros aparelhos.
    corpo = {"senha_atual": SENHA, "senha_nova": "cafe-com-bolo"}
    assert cliente.post("/api/conta/senha", json=corpo).status_code == 200
    assert db.scalar(select(func.count()).select_from(Aparelho)) == 2


def test_retorno_do_google_limitado(visitante, monkeypatch):
    c = visitante
    for _ in range(31):
        r = c.get("/api/auth/google/callback?code=a&state=b", follow_redirects=False)
        assert r.headers["location"].endswith("/entrar?erro=google")

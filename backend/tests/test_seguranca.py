import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from conftest import SENHA, cadastrar
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app import security
from app.cli import criar_admin
from app.main import _sem_query, app
from app.services import email
from app.services.senhas import senha_comum


def test_poucos_calculos_de_senha_ao_mesmo_tempo(monkeypatch):
    ativos, pico, trava = 0, 0, threading.Lock()

    def lento(_):
        nonlocal ativos, pico
        with trava:
            ativos += 1
            pico = max(pico, ativos)
        threading.Event().wait(0.02)
        with trava:
            ativos -= 1
        return "hash"

    monkeypatch.setattr(security, "_hasher", SimpleNamespace(hash=lento))
    with ThreadPoolExecutor(12) as executor:
        list(executor.map(security.gerar_hash_senha, ["x"] * 12))
    assert pico == 2


@pytest.mark.parametrize(
    ("ip", "esperado"),
    [
        ("8.8.8.8", "8.8.8.8"),
        ("::ffff:8.8.8.8", "8.8.8.8"),
        ("2001:db8:1:1::a", "2001:db8:1:1::/64"),
        ("2001:db8:1:1:ffff::b", "2001:db8:1:1::/64"),
        ("testclient", "testclient"),
    ],
)
def test_ip_dos_limites(ip, esperado):
    assert security.ip_do_cliente(SimpleNamespace(client=SimpleNamespace(host=ip))) == esperado


def test_ip_inventado_nao_escapa_do_limite():
    """Mesma configuração do Dockerfile."""
    redes = "127.0.0.1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,fc00::/7"
    confiaveis = ProxyHeadersMiddleware(app, trusted_hosts=redes).trusted_hosts
    assert "172.18.0.5" in confiaveis and "8.8.8.8" not in confiaveis
    assert confiaveis.get_trusted_client_address("1.2.3.4, 7.7.7.7")[0] == "7.7.7.7"
    assert confiaveis.get_trusted_client_address("7.7.7.7, 172.18.0.5")[0] == "7.7.7.7"


def test_cookie_preso_ao_dominio_em_https():
    assert security.nome_cookie("janine_sessao", True) == "__Host-janine_sessao"
    assert security.nome_cookie("janine_sessao", False) == "janine_sessao"


@pytest.mark.parametrize(
    "senha",
    ["12345678", "Senha123", "senha@123", "P4ssw0rd1", "aaaaaaaa", "19081990", "janine2026"],
)
def test_senhas_faceis(visitante, senha):
    r = visitante.post(
        "/api/auth/cadastro", json={"nome": "Ana", "email": "a@teste.com", "senha": senha}
    )
    assert r.status_code == 422
    assert "senha" in r.json()["campos"]
    # Contas antigas com senha fraca continuam entrando: o login não aplica a regra.
    r = visitante.post("/api/auth/login", json={"email": "a@teste.com", "senha": senha})
    assert r.status_code == 401


@pytest.mark.parametrize("senha", ["cafe-com-bolo", "Girassol!88x", SENHA, "ventania 1987"])
def test_senhas_boas(senha):
    assert not senha_comum(senha)


def test_senha_igual_ao_email(visitante):
    r = visitante.post(
        "/api/auth/cadastro",
        json={"nome": "Ana", "email": "mariana.lopes@teste.com", "senha": "Mariana.Lopes"},
    )
    assert r.status_code == 422


def test_admin_usa_senha_maior(admin):
    with pytest.raises(ValueError, match="12 caracteres"):
        criar_admin("Outra", "outra@teste.com", "Lua-cheia9")
    r = admin.post("/api/conta/senha", json={"senha_atual": SENHA, "senha_nova": "Lua-cheia9"})
    assert r.status_code == 422


def test_link_continua_valendo_se_a_senha_for_recusada(cliente, visitante, emails):
    visitante.post("/api/auth/esqueci-senha", json={"email": "cliente@teste.com"})
    corpo = {"token": emails[-1][2], "senha": "cliente@teste.com"}
    assert visitante.post("/api/auth/redefinir-senha", json=corpo).status_code == 422
    corpo["senha"] = "cafe-com-bolo"
    assert visitante.post("/api/auth/redefinir-senha", json=corpo).status_code == 200


def test_aviso_quando_a_senha_muda(cliente, monkeypatch):
    avisos = []
    monkeypatch.setattr(email, "enviar_aviso_senha", avisos.append)
    r = cliente.post("/api/conta/senha", json={"senha_atual": SENHA, "senha_nova": "cafe-com-bolo"})
    assert r.status_code == 200
    assert avisos == ["cliente@teste.com"]


def test_valores_que_o_banco_recusa(visitante, admin):
    enorme = 99999999999999
    r = visitante.post("/api/carrinho/itens", json={"variacao_id": enorme})
    assert r.status_code == 422
    assert visitante.get("/api/produtos", params={"categoria": "a\x00b"}).status_code == 422
    assert admin.get(f"/api/admin/produtos/{enorme}").status_code == 422


def test_corpo_grande_so_em_fotos(visitante):
    grande = {"email": "a@teste.com", "x": "a" * (1024 * 1024)}
    assert visitante.post("/api/auth/esqueci-senha", json=grande).status_code == 413


def test_escrita_vinda_de_outro_site(cliente):
    r = cliente.post("/api/auth/logout", headers={"Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403
    r = cliente.post("/api/auth/logout", headers={"Sec-Fetch-Site": "same-origin"})
    assert r.status_code == 204


def test_cabecalhos(visitante):
    r = visitante.get("/api/categorias")
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert r.headers["cross-origin-resource-policy"] == "same-origin"
    assert r.headers["cache-control"] == "no-store"


def test_preco_enviado_pelo_cliente_e_ignorado(visitante, criar_produto):
    variacao = criar_produto()["variacoes"][0]["id"]
    corpo = {"variacao_id": variacao, "quantidade": 2, "preco": "0.01", "subtotal": "0.02"}
    carrinho = visitante.post("/api/carrinho/itens", json=corpo).json()
    assert carrinho["itens"][0]["preco"] == "40.00"
    assert carrinho["subtotal"] == "80.00"
    for quantidade in (-1, 0, 100):
        corpo["quantidade"] = quantidade
        assert visitante.post("/api/carrinho/itens", json=corpo).status_code == 422


def test_registro_sem_dados_pessoais(visitante, caplog):
    cadastrar(visitante, "ana@teste.com")
    with caplog.at_level(logging.INFO, "janine.seguranca"):
        visitante.post("/api/auth/login", json={"email": "ana@teste.com", "senha": "errada-xyz"})
    texto = "\n".join(r.getMessage() for r in caplog.records if r.name == "janine.seguranca")
    assert "login_recusado" in texto
    assert "ana@teste.com" not in texto and "errada-xyz" not in texto


def test_log_de_acesso_sem_query():
    registro = logging.LogRecord(
        "uvicorn.access", 20, "", 0, "%s %s %s %s %s", ("ip", "GET", "/a?code=1", "1.1", 200), None
    )
    assert _sem_query(registro)
    assert "code" not in registro.getMessage()

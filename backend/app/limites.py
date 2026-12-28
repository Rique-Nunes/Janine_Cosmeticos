"""Limite geral de requisições por IP, contra robôs e excesso de acessos.

Fica na memória porque a API roda em um só processo. Login, cadastro e e-mails têm
limites próprios e mais apertados, guardados no banco (ver `limitar` em security.py).
"""

import ipaddress
import logging
from collections import OrderedDict
from math import ceil
from time import monotonic

from fastapi import Request

from app.security import ip_do_cliente

log = logging.getLogger("janine.seguranca")

# Por minuto. Há folga porque operadoras de celular dividem um IP entre muita gente.
POR_MINUTO = {"leitura": 300, "busca": 60, "escrita": 60, "foto": 1200}
MAXIMO_DE_CHAVES = 20_000


class Limitador:
    """Balde de fichas: aceita rajadas até o limite e repõe aos poucos."""

    def __init__(self, relogio=monotonic) -> None:
        self._relogio = relogio
        self._baldes: OrderedDict[tuple[str, str], tuple[float, float]] = OrderedDict()
        self._avisos: dict[tuple[str, str], float] = {}

    def espera(self, grupo: str, ip: str) -> int:
        """Gasta uma ficha. Devolve 0 ou quantos segundos faltam para a próxima."""
        limite, agora, chave = POR_MINUTO[grupo], self._relogio(), (grupo, ip)
        fichas, antes = self._baldes.pop(chave, (float(limite), agora))
        fichas = min(limite, fichas + (agora - antes) * limite / 60)
        permitido = fichas >= 1
        self._baldes[chave] = (fichas - 1 if permitido else fichas, agora)
        # Muitos IPs diferentes não podem ocupar a memória toda: sai o mais antigo.
        if len(self._baldes) > MAXIMO_DE_CHAVES:
            self._baldes.popitem(last=False)
        return 0 if permitido else max(1, ceil((1 - fichas) * 60 / limite))

    def avisar(self, grupo: str, ip: str) -> bool:
        """Um aviso por minuto e por IP: o log também não pode ser enchido por um robô."""
        agora, chave = self._relogio(), (grupo, ip)
        if agora - self._avisos.get(chave, -60) < 60:
            return False
        if len(self._avisos) >= 1000:
            self._avisos.clear()
        self._avisos[chave] = agora
        return True

    def limpar(self) -> None:
        self._baldes.clear()
        self._avisos.clear()


limitador = Limitador()


def _interna(request: Request) -> bool:
    """Chamada feita pelo próprio site ao montar as páginas.

    Todas saem do mesmo IP: limitá-las bloquearia todos os visitantes juntos. O Traefik
    sempre acrescenta X-Forwarded-For, então um visitante não consegue se passar por elas.
    """
    if "x-forwarded-for" in request.headers or request.client is None:
        return False
    try:
        ip = ipaddress.ip_address(request.client.host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback


def _grupo(request: Request) -> str | None:
    caminho = request.url.path
    if caminho.startswith("/media/"):
        return "foto"
    if not caminho.startswith("/api/") or caminho == "/api/saude":
        return None
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        return "escrita"
    return "busca" if request.query_params.get("busca") else "leitura"


def segundos_de_espera(request: Request) -> int:
    grupo = _grupo(request)
    if grupo is None or _interna(request):
        return 0
    ip = ip_do_cliente(request)
    espera = limitador.espera(grupo, ip)
    if espera and limitador.avisar(grupo, ip):
        log.warning("excesso_de_acessos grupo=%s ip=%s", grupo, ip)
    return espera

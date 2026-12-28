"""Regras para senhas novas. As já cadastradas continuam valendo."""

import re

from app.models import Papel
from app.services.texto import normalizar

MINIMO_ADMIN = 12

# Raízes que aparecem no topo das listas de senhas vazadas, sozinhas ou com números.
_RAIZES = set(
    "senha password passw passwd admin administrador qwerty qwertyuiop asdfgh asdfghjkl zxcvbn "
    "zxcvbnm abc abcd abcde abcdef abcdefgh iloveyou teamo euteamo welcome letmein monkey dragon "
    "sunshine princess princesa football futebol baseball master shadow superman batman brasil "
    "flamengo corinthians palmeiras vasco santos gremio cruzeiro saopaulo jesus jesuscristo "
    "deusefiel familia felicidade estrela mudar trocar teste usuario cliente login loja janine "
    "janinecosmeticos cosmeticos qwe qaz qazwsx".split()
)


def senha_comum(senha: str) -> bool:
    limpa = re.sub(r"[^a-z0-9]", "", normalizar(senha))
    if len(set(senha.lower())) <= 3:
        return True
    if len(senha) >= 14:
        return False
    # Só números: datas, telefones e sequências.
    if senha.isdigit():
        return True
    trocas = str.maketrans("013457", "oieast")
    raizes = {re.sub(r"[0-9]", "", limpa), re.sub(r"[0-9]", "", limpa.rstrip("0123456789"))}
    raizes.add(limpa.rstrip("0123456789").translate(trocas))
    return bool(raizes & _RAIZES)


def problema_na_senha(senha: str, email: str, papel: Papel) -> str | None:
    """Regras que dependem de quem é a dona da conta."""
    if senha.lower() in {email, email.split("@")[0]}:
        return "A senha não pode ser igual ao seu e-mail."
    if papel is Papel.ADMIN and len(senha) < MINIMO_ADMIN:
        return f"Contas da administração usam senhas de ao menos {MINIMO_ADMIN} caracteres."
    return None

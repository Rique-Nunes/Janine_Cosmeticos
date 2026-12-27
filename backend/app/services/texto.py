import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def gerar_slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-") or "item"


def slug_unico(db: Session, modelo, texto: str) -> str:
    base = gerar_slug(texto)
    usados = set(db.scalars(select(modelo.slug).where(modelo.slug.startswith(base))))
    slug, n = base, 2
    while slug in usados:
        slug, n = f"{base}-{n}", n + 1
    return slug


def so_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto)


def cnpj_valido(cnpj: str) -> bool:
    """Aceita também o CNPJ com letras: cada caractere vale o código ASCII menos 48."""
    if not re.fullmatch(r"[A-Z0-9]{12}[0-9]{2}", cnpj) or len(set(cnpj)) == 1:
        return False
    valores = [ord(c) - 48 for c in cnpj]
    for tamanho in (12, 13):
        pesos = [(tamanho - 1 - i) % 8 + 2 for i in range(tamanho)]
        resto = sum(v * p for v, p in zip(valores[:tamanho], pesos, strict=True)) % 11
        if valores[tamanho] != (0 if resto < 2 else 11 - resto):
            return False
    return True


def cpf_valido(cpf: str) -> bool:
    if len(cpf) != 11 or len(set(cpf)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(int(cpf[i]) * (tamanho + 1 - i) for i in range(tamanho))
        if int(cpf[tamanho]) != soma * 10 % 11 % 10:
            return False
    return True

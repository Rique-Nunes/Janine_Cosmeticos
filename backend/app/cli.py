"""Comandos de administração.

python -m app.cli criar-admin --nome "Janine" --email janine@exemplo.com
python -m app.cli desativar-2fa --email janine@exemplo.com
"""

import argparse
import getpass
import sys

from pydantic import ValidationError
from sqlalchemy import select

from app.db import SessaoLocal
from app.models import Papel, Usuario
from app.schemas import CadastroIn
from app.security import agora, encerrar_sessoes, gerar_hash_senha
from app.services import doisfatores
from app.services.senhas import MINIMO_ADMIN, problema_na_senha


def criar_admin(nome: str, email: str, senha: str) -> str:
    dados = CadastroIn(nome=nome, email=email, senha=senha)
    if problema := problema_na_senha(dados.senha, dados.email, Papel.ADMIN):
        raise ValueError(problema)
    with SessaoLocal() as db:
        usuario = db.scalar(select(Usuario).where(Usuario.email == dados.email))
        acao = "atualizado" if usuario else "criado"
        if usuario is None:
            usuario = Usuario(email=dados.email)
            db.add(usuario)
        else:
            encerrar_sessoes(db, usuario.id)
        usuario.nome = dados.nome
        usuario.senha_hash = gerar_hash_senha(dados.senha)
        usuario.papel = Papel.ADMIN
        usuario.google_sub = None
        usuario.ativo = True
        usuario.email_verificado_em = agora()
        db.commit()
    return acao


def desativar_2fa(email: str) -> bool:
    """Para quem perdeu o celular e os códigos de recuperação."""
    with SessaoLocal() as db:
        usuario = db.scalar(select(Usuario).where(Usuario.email == email.lower()))
        if usuario is None:
            return False
        doisfatores.desativar(db, usuario)
        encerrar_sessoes(db, usuario.id)
        db.commit()
    return True


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    comandos = parser.add_subparsers(dest="comando", required=True)
    novo = comandos.add_parser("criar-admin", help="cria um admin ou troca a senha de um existente")
    novo.add_argument("--nome", required=True)
    novo.add_argument("--email", required=True)
    novo.add_argument("--senha-stdin", action="store_true", help="lê a senha da entrada padrão")
    perdeu = comandos.add_parser("desativar-2fa", help="tira a verificação em duas etapas")
    perdeu.add_argument("--email", required=True)
    args = parser.parse_args()

    if args.comando == "desativar-2fa":
        if not desativar_2fa(args.email):
            sys.exit("Conta não encontrada.")
        print("Verificação em duas etapas desativada.")
        return

    if args.senha_stdin:
        senha = sys.stdin.readline().rstrip("\r\n")
    else:
        senha = getpass.getpass(f"Senha (mínimo {MINIMO_ADMIN} caracteres): ")
        if senha != getpass.getpass("Repita a senha: "):
            sys.exit("As senhas não conferem.")
    try:
        print(f"Admin {criar_admin(args.nome, args.email, senha)}.")
    except ValidationError as erro:
        # Sem o valor recebido: ele pode ser a senha.
        sys.exit("\n".join(f"{e['loc'][0]}: {e['msg']}" for e in erro.errors()))
    except ValueError as erro:
        sys.exit(str(erro))


if __name__ == "__main__":
    main()

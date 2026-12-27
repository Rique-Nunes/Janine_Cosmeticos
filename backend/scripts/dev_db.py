"""PostgreSQL local para desenvolvimento, sem instalar nada no sistema.

Uso: python scripts/dev_db.py [start|stop|status]

Os binários vêm do pacote pixeltable-pgserver. Eles são copiados para a pasta do
usuário porque o initdb falha quando o caminho tem acentos no Windows.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

PORTA = 55432
RAIZ = Path(os.environ.get("JANINE_DEV_DIR", Path.home() / ".janine-dev"))
BIN = RAIZ / "pginstall" / "bin"
DADOS = RAIZ / "dados"
BANCOS = ("janine", "janine_teste")


def _rodar(programa: str, *args: str, checar: bool = True) -> int:
    log = RAIZ / f"{programa}.log"
    # Saída em arquivo: um pipe ficaria preso ao postgres que continua rodando.
    with log.open("wb") as saida:
        codigo = subprocess.run(
            [str(BIN / programa), *args],
            stdout=saida,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
        ).returncode
    if checar and codigo:
        sys.exit(f"{programa} falhou:\n{log.read_text(errors='replace')}")
    return codigo


def _instalar() -> None:
    if BIN.exists():
        return
    import pixeltable_pgserver

    origem = Path(pixeltable_pgserver.__file__).parent / "pginstall"
    RAIZ.mkdir(parents=True, exist_ok=True)
    shutil.copytree(origem, RAIZ / "pginstall")


def start() -> None:
    _instalar()
    if not (DADOS / "PG_VERSION").exists():
        _rodar(
            "initdb",
            "--auth=trust",
            "--encoding=UTF8",
            "--locale=C",
            "-U",
            "postgres",
            "-D",
            str(DADOS),
        )
    if _rodar("pg_ctl", "-D", str(DADOS), "status", checar=False) != 0:
        _rodar(
            "pg_ctl",
            "-D",
            str(DADOS),
            "-o",
            f"-p {PORTA} -h 127.0.0.1",
            "-l",
            str(RAIZ / "postgres.log"),
            "-w",
            "start",
        )
    import psycopg

    with psycopg.connect(
        f"postgresql://postgres@127.0.0.1:{PORTA}/postgres", autocommit=True
    ) as con:
        for banco in BANCOS:
            if not con.execute("select 1 from pg_database where datname = %s", (banco,)).fetchone():
                con.execute(f'create database "{banco}"')
    print(f"PostgreSQL em 127.0.0.1:{PORTA}, bancos: {', '.join(BANCOS)}")


def stop() -> None:
    _rodar("pg_ctl", "-D", str(DADOS), "-m", "fast", "-w", "stop")
    print("PostgreSQL parado")


def status() -> None:
    ativo = BIN.exists() and _rodar("pg_ctl", "-D", str(DADOS), "status", checar=False) == 0
    print("rodando" if ativo else "parado")


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else "start"
    {"start": start, "stop": stop, "status": status}[acao]()

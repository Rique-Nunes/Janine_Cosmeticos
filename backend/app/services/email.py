import logging
from html import escape

import httpx

from app.config import obter_config

log = logging.getLogger("janine.email")


IGNORAR = "Se você não pediu isso, pode ignorar esta mensagem."


def _enviar(
    destino: str,
    assunto: str,
    titulo: str,
    texto: str,
    botao: str,
    link: str,
    rodape: str = IGNORAR,
) -> None:
    config = obter_config()
    if not config.resend_api_key:
        if config.ambiente == "desenvolvimento":
            log.warning("E-mail para %s (%s): %s", destino, assunto, link)
        else:
            log.error("RESEND_API_KEY ausente: e-mail '%s' não foi enviado", assunto)
        return

    html = f"""
<div style="background:#FDFBF9;padding:32px 16px;font-family:Arial,sans-serif;color:#382820">
  <div style="max-width:480px;margin:auto;background:#fff;border-radius:16px;padding:32px">
    <p style="margin:0 0 24px;font-size:20px;font-weight:bold">Janine Cosméticos</p>
    <h1 style="font-size:22px;margin:0 0 12px">{escape(titulo)}</h1>
    <p style="line-height:1.6;margin:0 0 24px">{escape(texto)}</p>
    <a href="{escape(link)}" style="display:inline-block;background:#382820;color:#fff;
       padding:14px 24px;border-radius:999px;text-decoration:none">{escape(botao)}</a>
    <p style="font-size:13px;color:#6F5B51;margin:24px 0 0">
      {escape(rodape)}</p>
  </div>
</div>"""
    try:
        httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {config.resend_api_key}"},
            json={
                "from": config.email_remetente,
                "to": [destino],
                "subject": assunto,
                "html": html,
                "text": f"{titulo}\n\n{texto}\n\n{link}",
            },
            timeout=15,
        ).raise_for_status()
    except httpx.HTTPError as erro:
        # Sem o destinatário nem o link: o log não deve conter dados pessoais ou tokens.
        log.error("Falha ao enviar '%s' pelo Resend: %s", assunto, type(erro).__name__)


# O token vai no fragmento (#): não chega a servidores, logs de acesso nem ao Referer.
def enviar_redefinicao(destino: str, token: str) -> None:
    _enviar(
        destino,
        "Redefina sua senha",
        "Vamos criar uma senha nova?",
        "Use o botão abaixo para escolher uma nova senha. O link vale por 1 hora.",
        "Criar nova senha",
        f"{obter_config().url_publica}/redefinir-senha#token={token}",
    )


def enviar_verificacao(destino: str, token: str) -> None:
    _enviar(
        destino,
        "Confirme seu e-mail",
        "Que bom ter você aqui!",
        "Confirme seu e-mail para proteger sua conta. O link vale por 3 dias.",
        "Confirmar e-mail",
        f"{obter_config().url_publica}/verificar-email#token={token}",
    )


def enviar_aviso_senha(destino: str) -> None:
    _enviar(
        destino,
        "Sua senha foi alterada",
        "Sua senha foi alterada",
        "A senha da sua conta acabou de mudar. Se foi você, não precisa fazer nada.",
        "Não fui eu",
        f"{obter_config().url_publica}/esqueci-senha",
        "Se não foi você, crie uma senha nova pelo botão acima.",
    )

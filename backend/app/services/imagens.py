import io
import uuid

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import obter_config

TAMANHO_MAXIMO = 8 * 1024 * 1024
PIXELS_MAXIMOS = 40_000_000
LADO_MAXIMO = 1600


def salvar(conteudo: bytes) -> str:
    """Valida a imagem e grava uma cópia nova em WebP, sem metadados do original."""
    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(413, "A imagem deve ter no máximo 8 MB.")
    try:
        with Image.open(io.BytesIO(conteudo), formats=["JPEG", "PNG", "WEBP"]) as original:
            if original.width * original.height > PIXELS_MAXIMOS:
                raise HTTPException(413, "A imagem tem resolução grande demais.")
            imagem = ImageOps.exif_transpose(original)
            transparente = "A" in imagem.getbands() or "transparency" in imagem.info
            imagem = imagem.convert("RGBA" if transparente else "RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as erro:
        raise HTTPException(415, "Envie uma imagem JPG, PNG ou WebP válida.") from erro
    except Image.DecompressionBombError as erro:
        raise HTTPException(413, "A imagem tem resolução grande demais.") from erro

    imagem.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    pasta = obter_config().media_dir
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"{uuid.uuid4().hex}.webp"
    imagem.save(pasta / nome, "WEBP", quality=85)
    return nome


def apagar(nome: str) -> None:
    (obter_config().media_dir / nome).unlink(missing_ok=True)

/** Chamadas à API a partir do navegador. */

export class ErroApi extends Error {
  constructor(
    readonly status: number,
    mensagem: string,
    readonly campos: Record<string, string> = {},
  ) {
    super(mensagem);
  }
}

type Opcoes = { metodo?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; corpo?: unknown };

export async function api<T>(caminho: string, { metodo = "GET", corpo }: Opcoes = {}): Promise<T> {
  const arquivo = corpo instanceof FormData;
  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      body: corpo === undefined ? undefined : arquivo ? corpo : JSON.stringify(corpo),
      headers: corpo === undefined || arquivo ? undefined : { "Content-Type": "application/json" },
    });
  } catch {
    throw new ErroApi(0, "Sem conexão. Confira sua internet e tente de novo.");
  }
  if (resposta.status === 204) return undefined as T;
  const dados = await resposta.json().catch(() => null);
  if (!resposta.ok) {
    const mensagem =
      typeof dados?.detail === "string" ? dados.detail : "Algo deu errado. Tente de novo em instantes.";
    throw new ErroApi(resposta.status, mensagem, dados?.campos);
  }
  return dados as T;
}

export const mensagemDe = (erro: unknown) =>
  erro instanceof ErroApi ? erro.message : "Algo deu errado. Tente de novo em instantes.";

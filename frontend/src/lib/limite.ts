/**
 * Limite de acessos por IP às páginas, contra robôs. Fica na memória porque o site roda em
 * um só processo; se um dia houver mais de um, cada um conta em separado.
 */

// Por minuto. O Next.js pré-carrega os links visíveis, então uma visita gera vários acessos.
const POR_MINUTO = { pagina: 600, imagem: 900 };
const MAXIMO_DE_CHAVES = 20_000;

const baldes = new Map<string, { fichas: number; em: number }>();

/** IPv6 é agrupado por /64, a faixa que uma só conexão recebe. */
export function agruparIp(ip: string): string {
  if (!ip.includes(":") || ip.includes(".")) return ip.replace(/^::ffff:/i, "");
  const [inicio, fim = ""] = ip.toLowerCase().split("::");
  const a = inicio ? inicio.split(":") : [];
  const b = fim ? fim.split(":") : [];
  const zeros = ip.includes("::") ? Array(Math.max(0, 8 - a.length - b.length)).fill("0") : [];
  return [...a, ...zeros, ...b].slice(0, 4).join(":");
}

/** O último endereço é o que o Traefik acrescentou; os anteriores podem ser inventados. */
export const ipDoVisitante = (encaminhado: string | null) =>
  agruparIp(encaminhado?.split(",").at(-1)?.trim() || "desconhecido");

/** Gasta uma ficha. Devolve 0 ou quantos segundos faltam para a próxima. */
export function espera(grupo: keyof typeof POR_MINUTO, ip: string, agora = Date.now()): number {
  const limite = POR_MINUTO[grupo];
  const chave = `${grupo}:${ip}`;
  const atual = baldes.get(chave);
  const fichas = atual ? Math.min(limite, atual.fichas + ((agora - atual.em) * limite) / 60_000) : limite;
  baldes.delete(chave);
  baldes.set(chave, { fichas: fichas >= 1 ? fichas - 1 : fichas, em: agora });
  if (baldes.size > MAXIMO_DE_CHAVES) baldes.delete(baldes.keys().next().value!);
  return fichas >= 1 ? 0 : Math.max(1, Math.ceil(((1 - fichas) * 60) / limite));
}

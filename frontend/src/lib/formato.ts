const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const data = new Intl.DateTimeFormat("pt-BR", {
  day: "2-digit",
  month: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "America/Sao_Paulo",
});

/** A API envia dinheiro como texto, para não perder centavos. */
export const reais = (valor: string | number) => moeda.format(Number(valor));
export const dataHora = (iso: string) => data.format(new Date(iso));
export const plural = (n: number, um: string, varios: string) => `${n} ${n === 1 ? um : varios}`;

export const digitos = (texto: string) => texto.replace(/\D/g, "");

export function mascaraCep(texto: string) {
  return digitos(texto).slice(0, 8).replace(/^(\d{5})(\d)/, "$1-$2");
}

export function mascaraCpf(texto: string) {
  return digitos(texto)
    .slice(0, 11)
    .replace(/^(\d{3})(\d)/, "$1.$2")
    .replace(/^(\d{3}\.\d{3})(\d)/, "$1.$2")
    .replace(/^(\d{3}\.\d{3}\.\d{3})(\d)/, "$1-$2");
}

export function mascaraTelefone(texto: string) {
  const n = digitos(texto).slice(0, 11);
  if (n.length < 3) return n;
  const corte = n.length > 10 ? 7 : 6;
  return `(${n.slice(0, 2)}) ${n.slice(2, corte)}${n.length > corte ? `-${n.slice(corte)}` : ""}`;
}

/** Aceita também o CNPJ com letras. */
export function mascaraCnpj(texto: string) {
  return texto
    .toUpperCase()
    .replace(/[^A-Z0-9]/g, "")
    .slice(0, 14)
    .replace(/^(.{2})(.)/, "$1.$2")
    .replace(/^(.{6})(.)/, "$1.$2")
    .replace(/^(.{10})(.)/, "$1/$2")
    .replace(/^(.{15})(.)/, "$1-$2");
}

/** Aceita "39,90" e "1.299,90"; devolve no formato da API. */
export function lerPreco(texto: string) {
  const limpo = texto.trim();
  return limpo.includes(",") ? limpo.replaceAll(".", "").replace(",", ".") : limpo;
}

export const escreverPreco = (valor: string | null | undefined) => (valor ?? "").replace(".", ",");

/** Só caminhos internos, para o retorno do login não levar a outro site. */
export function caminhoInterno(valor: string | null | undefined, padrao = "/") {
  if (!valor || !/^\/(?![/\\])[^\\]*$/.test(valor)) return padrao;
  return [...valor].every((c) => {
    const codigo = c.charCodeAt(0);
    return codigo >= 0x20 && codigo !== 0x7f;
  })
    ? valor
    : padrao;
}

/** Troca de página com carga completa. Usado ao entrar e sair do painel, para
 *  descartar os dados da sessão anterior que ainda estejam em memória. */
export function irComCargaCompleta(caminho: string) {
  window.location.assign(caminho);
}

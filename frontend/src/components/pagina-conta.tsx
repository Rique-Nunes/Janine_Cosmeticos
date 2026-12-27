"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { MapPin, Pencil, Plus, Trash2 } from "lucide-react";
import { api, mensagemDe } from "@/lib/api";
import { digitos, mascaraCep, mascaraCpf, mascaraTelefone } from "@/lib/formato";
import type { Endereco, Usuario } from "@/lib/tipos";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, Erro } from "./campo";
import { useLoja } from "./loja";

export function PaginaConta() {
  const { usuario, recarregar } = useLoja();
  const router = useRouter();

  const entrou = useRef(false);

  useEffect(() => {
    if (usuario) entrou.current = true;
    // Quem acabou de sair ou excluir a conta vai para o início, não para o login.
    if (usuario === null) router.replace(entrou.current ? "/" : "/entrar?proximo=/conta");
  }, [usuario, router]);

  if (!usuario) {
    return (
      <p role="status" className="largura pt-14 text-suave">
        Carregando sua conta…
      </p>
    );
  }

  async function sair() {
    await api("/auth/logout", { metodo: "POST" }).catch(() => undefined);
    await recarregar();
  }

  return (
    <div className="largura pt-10 md:pt-14">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-4xl md:text-5xl">Oi, {usuario.nome.split(" ")[0]}</h1>
          <p className="mt-2 text-suave">{usuario.email}</p>
        </div>
        <button type="button" onClick={sair} className="botao botao-claro">
          Sair
        </button>
      </div>
      {!usuario.email_verificado && <AvisoVerificacao />}
      <div className="mt-9 grid items-start gap-8 lg:grid-cols-2">
        <Perfil key={usuario.id} usuario={usuario} />
        <Enderecos />
        <Senha usuario={usuario} />
        <SeusDados usuario={usuario} />
      </div>
    </div>
  );
}

function AvisoVerificacao() {
  const { avisar } = useLoja();
  const [enviado, setEnviado] = useState(false);
  async function reenviar() {
    try {
      avisar((await api<{ mensagem: string }>("/auth/reenviar-verificacao", { metodo: "POST" })).mensagem);
      setEnviado(true);
    } catch (e) {
      avisar(mensagemDe(e));
    }
  }
  return (
    <div className="mt-7 flex flex-wrap items-center justify-between gap-3 rounded-cartao bg-areia px-5 py-4">
      <p>Confirme seu e-mail pelo link que enviamos para proteger sua conta.</p>
      <button type="button" onClick={reenviar} disabled={enviado} className="link py-1 disabled:opacity-60">
        {enviado ? "Link enviado" : "Enviar de novo"}
      </button>
    </div>
  );
}

function Perfil({ usuario }: { usuario: Usuario }) {
  const { definirUsuario, avisar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();
  const [telefone, setTelefone] = useState(mascaraTelefone(usuario.telefone ?? ""));
  const [cpf, setCpf] = useState(mascaraCpf(usuario.cpf ?? ""));

  function salvar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const nome = new FormData(e.currentTarget).get("nome");
    void enviar(async () => {
      definirUsuario(
        await api<Usuario>("/conta/perfil", { metodo: "PUT", corpo: { nome, telefone, cpf } }),
      );
      avisar("Dados salvos");
    });
  }

  return (
    <section className="cartao p-6 md:p-8">
      <h2 className="text-2xl">Seus dados</h2>
      <form method="post" onSubmit={salvar} className="mt-5 space-y-4">
        <Erro>{erro}</Erro>
        <Campo
          rotulo="Nome"
          name="nome"
          defaultValue={usuario.nome}
          required
          minLength={2}
          maxLength={120}
          autoComplete="name"
          erro={campos.nome}
        />
        <Campo
          rotulo="Telefone"
          value={telefone}
          onChange={(e) => setTelefone(mascaraTelefone(e.target.value))}
          type="tel"
          autoComplete="tel-national"
          erro={campos.telefone}
        />
        <Campo
          rotulo="CPF"
          value={cpf}
          onChange={(e) => setCpf(mascaraCpf(e.target.value))}
          inputMode="numeric"
          autoComplete="off"
          ajuda="Será pedido só na hora de finalizar uma compra."
          erro={campos.cpf}
        />
        <button disabled={enviando} className="botao botao-escuro">
          {enviando ? "Salvando…" : "Salvar dados"}
        </button>
      </form>
    </section>
  );
}

function Senha({ usuario }: { usuario: Usuario }) {
  const { avisar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();

  function salvar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formulario = e.currentTarget;
    const corpo = Object.fromEntries(new FormData(formulario));
    void enviar(async () => {
      const r = await api<{ mensagem: string }>("/conta/senha", { metodo: "POST", corpo });
      formulario.reset();
      avisar(r.mensagem);
    });
  }

  return (
    <section className="cartao p-6 md:p-8">
      <h2 className="text-2xl">Senha</h2>
      {usuario.tem_senha ? (
        <form method="post" onSubmit={salvar} className="mt-5 space-y-4">
          <Erro>{erro}</Erro>
          {/* Ajuda o gerenciador de senhas a saber de qual conta é a senha. */}
          <input type="email" name="usuario" autoComplete="username" defaultValue={usuario.email} readOnly hidden />
          <Campo
            rotulo="Senha atual"
            name="senha_atual"
            type="password"
            autoComplete="current-password"
            required
            maxLength={128}
            erro={campos.senha_atual}
          />
          <Campo
            rotulo="Senha nova"
            name="senha_nova"
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            maxLength={128}
            ajuda="Use ao menos 8 caracteres."
            erro={campos.senha_nova}
          />
          <button disabled={enviando} className="botao botao-escuro">
            {enviando ? "Salvando…" : "Trocar senha"}
          </button>
        </form>
      ) : (
        <p className="mt-4 text-suave">
          Você entra com o Google. Para usar também uma senha,{" "}
          <Link href="/esqueci-senha" className="link text-cacau">
            peça um link por e-mail
          </Link>
          .
        </p>
      )}
    </section>
  );
}

function SeusDados({ usuario }: { usuario: Usuario }) {
  const { avisar, recarregar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();
  const [confirmando, setConfirmando] = useState(false);

  function excluir(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const corpo = Object.fromEntries(new FormData(e.currentTarget));
    void enviar(async () => {
      await api("/conta/excluir", { metodo: "POST", corpo });
      await recarregar();
      avisar("Sua conta foi excluída");
    });
  }

  return (
    <section className="cartao p-6 md:p-8">
      <h2 className="text-2xl">Privacidade</h2>
      <p className="mt-4 text-suave">Baixe uma cópia de tudo o que guardamos sobre você.</p>
      <a href="/api/conta/dados" download className="botao botao-claro mt-4">
        Baixar meus dados
      </a>
      {usuario.papel === "cliente" && (
        <div className="mt-7 border-t border-linha pt-6">
          {confirmando ? (
            <form method="post" onSubmit={excluir} className="space-y-4">
              <p>
                Seus dados, endereços e carrinho serão apagados. <strong>Não dá para desfazer.</strong>
              </p>
              <Erro>{erro}</Erro>
              <Campo
                rotulo={usuario.tem_senha ? "Digite sua senha para confirmar" : `Digite ${usuario.email} para confirmar`}
                name="confirmacao"
                type={usuario.tem_senha ? "password" : "email"}
                autoComplete={usuario.tem_senha ? "current-password" : "off"}
                required
                autoFocus
                erro={campos.confirmacao}
              />
              <div className="flex flex-wrap gap-3">
                <button disabled={enviando} className="botao botao-escuro">
                  {enviando ? "Excluindo…" : "Excluir minha conta"}
                </button>
                <button type="button" onClick={() => setConfirmando(false)} className="botao botao-claro">
                  Cancelar
                </button>
              </div>
            </form>
          ) : (
            <button type="button" onClick={() => setConfirmando(true)} className="min-h-11 font-medium text-brasa hover:underline">
              Excluir minha conta
            </button>
          )}
        </div>
      )}
    </section>
  );
}

function Enderecos() {
  const { avisar } = useLoja();
  const [lista, setLista] = useState<Endereco[]>();
  const [erro, setErro] = useState("");
  const [editando, setEditando] = useState<Endereco | "novo" | null>(null);

  useEffect(() => {
    api<Endereco[]>("/conta/enderecos")
      .then(setLista)
      .catch((e) => setErro(mensagemDe(e)));
  }, []);

  function aoSalvar(salvo: Endereco) {
    setLista((atual = []) =>
      atual.some((e) => e.id === salvo.id) ? atual.map((e) => (e.id === salvo.id ? salvo : e)) : [...atual, salvo],
    );
    setEditando(null);
    avisar("Endereço salvo");
  }

  async function excluir(endereco: Endereco) {
    if (!window.confirm(`Excluir o endereço “${endereco.apelido}”?`)) return;
    try {
      await api(`/conta/enderecos/${endereco.id}`, { metodo: "DELETE" });
      setLista((atual) => atual?.filter((e) => e.id !== endereco.id));
      setErro("");
    } catch (e) {
      setErro(mensagemDe(e));
    }
  }

  return (
    <section className="cartao p-6 md:p-8">
      <h2 className="text-2xl">Endereços</h2>
      <div className="mt-4">
        <Erro>{erro}</Erro>
      </div>
      {editando ? (
        <FormularioEndereco
          key={editando === "novo" ? "novo" : editando.id}
          inicial={editando === "novo" ? undefined : editando}
          aoSalvar={aoSalvar}
          aoCancelar={() => setEditando(null)}
        />
      ) : (
        <>
          {lista?.length === 0 && <p className="text-suave">Nenhum endereço ainda.</p>}
          <ul className="divide-y divide-linha">
            {lista?.map((e) => (
              <li key={e.id} className="flex gap-3 py-4">
                <MapPin aria-hidden className="mt-0.5 size-5 shrink-0 text-brasa" />
                <div className="flex-1">
                  <p className="font-semibold">{e.apelido}</p>
                  <p className="text-[0.9375rem] text-suave">
                    {e.rua}, {e.numero}
                    {e.complemento && `, ${e.complemento}`}
                    <br />
                    {e.bairro}, {e.cidade}/{e.uf}, {mascaraCep(e.cep)}
                  </p>
                </div>
                <BotaoIcone rotulo={`Editar ${e.apelido}`} aoClicar={() => setEditando(e)}>
                  <Pencil aria-hidden className="size-4" />
                </BotaoIcone>
                <BotaoIcone rotulo={`Excluir ${e.apelido}`} aoClicar={() => excluir(e)}>
                  <Trash2 aria-hidden className="size-4" />
                </BotaoIcone>
              </li>
            ))}
          </ul>
          <button type="button" onClick={() => setEditando("novo")} className="botao botao-claro mt-4">
            <Plus aria-hidden className="size-4" /> Adicionar endereço
          </button>
        </>
      )}
    </section>
  );
}

function BotaoIcone(p: { rotulo: string; aoClicar: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      aria-label={p.rotulo}
      onClick={p.aoClicar}
      className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-areia"
    >
      {p.children}
    </button>
  );
}

const VAZIO = {
  apelido: "Casa",
  cep: "",
  rua: "",
  numero: "",
  complemento: "",
  bairro: "",
  cidade: "",
  uf: "",
};

function FormularioEndereco({
  inicial,
  aoSalvar,
  aoCancelar,
}: {
  inicial?: Endereco;
  aoSalvar: (e: Endereco) => void;
  aoCancelar: () => void;
}) {
  const { enviando, erro, campos, enviar } = useEnvio();
  const [avisoCep, setAvisoCep] = useState("");
  const [valores, setValores] = useState(() =>
    inicial
      ? { ...inicial, cep: mascaraCep(inicial.cep), complemento: inicial.complemento ?? "" }
      : VAZIO,
  );
  const ultimoCep = useRef(digitos(valores.cep));

  const campo = (nome: keyof typeof VAZIO) => ({
    name: nome,
    value: valores[nome],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) =>
      setValores((v) => ({ ...v, [nome]: e.target.value })),
    erro: campos[nome],
  });

  async function mudarCep(texto: string) {
    const cep = digitos(texto).slice(0, 8);
    setValores((v) => ({ ...v, cep: mascaraCep(texto) }));
    if (cep.length !== 8 || cep === ultimoCep.current) return;
    ultimoCep.current = cep;
    setAvisoCep("Buscando endereço…");
    try {
      const r = await fetch(`https://viacep.com.br/ws/${cep}/json/`, { signal: AbortSignal.timeout(8000) });
      const d = await r.json();
      // Ignora a resposta se a pessoa já digitou outro CEP.
      if (ultimoCep.current !== cep) return;
      if (d.erro) return setAvisoCep("CEP não encontrado. Preencha o endereço abaixo.");
      setValores((v) => ({
        ...v,
        rua: d.logradouro || v.rua,
        bairro: d.bairro || v.bairro,
        cidade: d.localidade || v.cidade,
        uf: d.uf || v.uf,
      }));
      setAvisoCep("");
    } catch {
      if (ultimoCep.current !== cep) return;
      ultimoCep.current = "";
      setAvisoCep("Não foi possível buscar o CEP. Preencha o endereço abaixo.");
    }
  }

  function salvar(e: React.FormEvent) {
    e.preventDefault();
    void enviar(async () => {
      aoSalvar(
        await api<Endereco>(`/conta/enderecos${inicial ? `/${inicial.id}` : ""}`, {
          metodo: inicial ? "PUT" : "POST",
          corpo: valores,
        }),
      );
    });
  }

  return (
    <form method="post" onSubmit={salvar} className="grid gap-4 sm:grid-cols-6">
      <div className="sm:col-span-6 empty:hidden">{erro && <Erro>{erro}</Erro>}</div>
      <Campo rotulo="Nome do endereço" className="sm:col-span-3" required maxLength={40} {...campo("apelido")} />
      <Campo
        rotulo="CEP"
        className="sm:col-span-3"
        required
        inputMode="numeric"
        autoComplete="postal-code"
        {...campo("cep")}
        onChange={(e) => void mudarCep(e.target.value)}
        ajuda={avisoCep}
      />
      <Campo rotulo="Rua" className="sm:col-span-4" required maxLength={150} {...campo("rua")} />
      <Campo rotulo="Número" className="sm:col-span-2" required maxLength={20} {...campo("numero")} />
      <Campo rotulo="Complemento" className="sm:col-span-3" maxLength={100} {...campo("complemento")} />
      <Campo rotulo="Bairro" className="sm:col-span-3" required maxLength={100} {...campo("bairro")} />
      <Campo rotulo="Cidade" className="sm:col-span-4" required maxLength={100} {...campo("cidade")} />
      <Campo rotulo="UF" className="sm:col-span-2" required maxLength={2} pattern="[A-Za-z]{2}" {...campo("uf")} />
      <div className="flex flex-wrap gap-3 sm:col-span-6">
        <button disabled={enviando} className="botao botao-escuro">
          {enviando ? "Salvando…" : "Salvar endereço"}
        </button>
        <button type="button" onClick={aoCancelar} className="botao botao-claro">
          Cancelar
        </button>
      </div>
    </form>
  );
}

"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, mensagemDe } from "@/lib/api";
import { useEntrada } from "@/lib/usar-entrada";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, CampoCodigo, Erro } from "./campo";
import { useLoja } from "./loja";

function BotaoGoogle({ proximo }: { proximo: string }) {
  return (
    <>
      {/* Navegação completa: a API redireciona para o Google. */}
      <a
        href={`/api/auth/google/inicio?proximo=${encodeURIComponent(proximo)}`}
        className="botao botao-claro w-full"
      >
        <svg aria-hidden viewBox="0 0 24 24" className="size-5">
          <path fill="#4285F4" d="M23.500 12.270c0-.79-.07-1.540-.2-2.270H12v4.510h6.470a5.530 5.530 0 0 1-2.400 3.580v3h3.860c2.260-2.090 3.570-5.170 3.570-8.820Z" />
          <path fill="#34A853" d="M12 24c3.240 0 5.950-1.080 7.930-2.910l-3.860-3c-1.080.72-2.450 1.160-4.070 1.160-3.130 0-5.780-2.110-6.730-4.960H1.290v3.090A12 12 0 0 0 12 24Z" />
          <path fill="#FBBC05" d="M5.270 14.290a7.200 7.200 0 0 1 0-4.580V6.620H1.290a12 12 0 0 0 0 10.760l3.980-3.090Z" />
          <path fill="#EA4335" d="M12 4.750c1.770 0 3.350.61 4.600 1.800l3.420-3.420A11.970 11.970 0 0 0 1.290 6.620l3.980 3.090C6.220 6.860 8.870 4.750 12 4.750Z" />
        </svg>
        Continuar com Google
      </a>
      <p className="my-5 flex items-center gap-3 text-sm text-suave before:h-px before:flex-1 before:bg-linha after:h-px after:flex-1 after:bg-linha">
        ou com e-mail
      </p>
    </>
  );
}

type Acesso = { google: boolean; proximo: string };

export function FormularioEntrar({ google, proximo, erroInicial }: Acesso & { erroInicial?: string }) {
  const router = useRouter();
  const { recarregar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();
  const { pedeCodigo, entrar } = useEntrada();

  function aoEnviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formulario = e.currentTarget;
    void enviar(async () => {
      const usuario = await entrar(formulario);
      await recarregar();
      router.push(usuario.papel === "admin" && proximo === "/" ? "/admin" : proximo);
      router.refresh();
    });
  }

  return (
    <>
      {google && <BotaoGoogle proximo={proximo} />}
      <form method="post" onSubmit={aoEnviar} className="space-y-4">
        <Erro>{campos.codigo ? "" : erro || (enviando ? "" : erroInicial)}</Erro>
        <Campo rotulo="E-mail" name="email" type="email" autoComplete="email" required erro={campos.email} />
        <Campo rotulo="Senha" name="senha" type="password" autoComplete="current-password" required erro={campos.senha} />
        {pedeCodigo && (
          <CampoCodigo focar ajuda="Do aplicativo no celular ou um código de recuperação." erro={campos.codigo} />
        )}
        <Link href="/esqueci-senha" className="link inline-block py-1 text-[0.9375rem]">
          Esqueci minha senha
        </Link>
        <button disabled={enviando} className="botao botao-coral w-full">
          {enviando ? "Entrando…" : "Entrar"}
        </button>
      </form>
      <p className="mt-6">
        Ainda não tem conta?{" "}
        <Link href={`/cadastro?proximo=${encodeURIComponent(proximo)}`} className="link">
          Criar conta
        </Link>
      </p>
    </>
  );
}

export function FormularioCadastro({ google, proximo, temPrivacidade }: Acesso & { temPrivacidade: boolean }) {
  const router = useRouter();
  const { recarregar, avisar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();

  function aoEnviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const corpo = Object.fromEntries(new FormData(e.currentTarget));
    void enviar(async () => {
      await api("/auth/cadastro", { metodo: "POST", corpo });
      await recarregar();
      avisar("Conta criada. Enviamos um e-mail para você confirmar.");
      router.push(proximo);
    });
  }

  return (
    <>
      {google && <BotaoGoogle proximo={proximo} />}
      <form method="post" onSubmit={aoEnviar} className="space-y-4">
        <Erro>{erro}</Erro>
        <Campo rotulo="Nome" name="nome" autoComplete="name" required minLength={2} maxLength={120} erro={campos.nome} />
        <Campo rotulo="E-mail" name="email" type="email" autoComplete="email" required erro={campos.email} />
        <Campo
          rotulo="Senha"
          name="senha"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          maxLength={128}
          ajuda="Use ao menos 8 caracteres."
          erro={campos.senha}
        />
        {/* Campo isca: só robôs preenchem. */}
        <div aria-hidden className="absolute -left-[9999px]">
          <label>
            Não preencha
            <input name="recado" tabIndex={-1} autoComplete="off" />
          </label>
        </div>
        <button disabled={enviando} className="botao botao-coral w-full">
          {enviando ? "Criando conta…" : "Criar conta"}
        </button>
        {temPrivacidade && (
          <p className="text-[0.9375rem] text-suave">
            Saiba como usamos seus dados na{" "}
            <Link href="/politicas/privacidade" className="link text-cacau">
              política de privacidade
            </Link>
            .
          </p>
        )}
      </form>
      <p className="mt-6">
        Já tem conta?{" "}
        <Link href={`/entrar?proximo=${encodeURIComponent(proximo)}`} className="link">
          Entrar
        </Link>
      </p>
    </>
  );
}

export function FormularioEsqueci() {
  const { enviando, erro, campos, enviar } = useEnvio();
  const [enviado, setEnviado] = useState("");

  function aoEnviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const corpo = Object.fromEntries(new FormData(e.currentTarget));
    void enviar(async () => {
      const r = await api<{ mensagem: string }>("/auth/esqueci-senha", { metodo: "POST", corpo });
      setEnviado(r.mensagem);
    });
  }

  if (enviado) {
    return (
      <div role="status">
        <p className="text-lg">{enviado}</p>
        <p className="mt-2 text-suave">Confira também a caixa de spam. O link vale por 1 hora.</p>
      </div>
    );
  }
  return (
    <form method="post" onSubmit={aoEnviar} className="space-y-4">
      <Erro>{erro}</Erro>
      <Campo rotulo="E-mail" name="email" type="email" autoComplete="email" required erro={campos.email} />
      <button disabled={enviando} className="botao botao-coral w-full">
        {enviando ? "Enviando…" : "Enviar link"}
      </button>
    </form>
  );
}

/** Lê o token do fragmento da URL e o apaga do endereço e do histórico. */
function useTokenDoLink() {
  const [token, setToken] = useState<string | null>();
  const lido = useRef(false);
  useEffect(() => {
    if (lido.current) return;
    lido.current = true;
    const valor = new URLSearchParams(window.location.hash.slice(1)).get("token");
    if (valor) window.history.replaceState(null, "", window.location.pathname);
    setToken(valor);
  }, []);
  return token;
}

export function FormularioRedefinir() {
  const token = useTokenDoLink();
  const router = useRouter();
  const { avisar, recarregar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();

  function aoEnviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const senha = new FormData(e.currentTarget).get("senha");
    void enviar(async () => {
      const r = await api<{ mensagem: string }>("/auth/redefinir-senha", {
        metodo: "POST",
        corpo: { token, senha },
      });
      await recarregar();
      avisar(r.mensagem);
      router.push("/entrar");
    });
  }

  if (token === null) return <LinkInvalido />;
  return (
    <form method="post" onSubmit={aoEnviar} className="space-y-4">
      <Erro>{erro}</Erro>
      <Campo
        rotulo="Senha nova"
        name="senha"
        type="password"
        autoComplete="new-password"
        required
        minLength={8}
        maxLength={128}
        ajuda="Use ao menos 8 caracteres."
        erro={campos.senha}
      />
      <button disabled={enviando || !token} className="botao botao-coral w-full">
        {enviando ? "Salvando…" : "Salvar senha"}
      </button>
    </form>
  );
}

function LinkInvalido() {
  return (
    <>
      <p>Este link está incompleto. Peça um novo para continuar.</p>
      <Link href="/esqueci-senha" className="botao botao-escuro mt-5">
        Pedir novo link
      </Link>
    </>
  );
}

export function ConfirmarEmail() {
  const token = useTokenDoLink();
  const { recarregar } = useLoja();
  const [resultado, setResultado] = useState<{ ok: boolean; texto: string }>();
  const enviado = useRef<string | null>(null);

  useEffect(() => {
    if (!token || enviado.current === token) return;
    enviado.current = token;
    api<{ mensagem: string }>("/auth/verificar-email", { metodo: "POST", corpo: { token } })
      .then((r) => {
        setResultado({ ok: true, texto: r.mensagem });
        void recarregar();
      })
      .catch((e) => setResultado({ ok: false, texto: mensagemDe(e) }));
  }, [token, recarregar]);

  const final = token === null ? { ok: false, texto: "Este link está incompleto." } : resultado;
  if (!final) return <p role="status">Confirmando seu e-mail…</p>;
  return (
    <div role="status">
      <p className="text-lg">{final.texto}</p>
      {!final.ok && <p className="mt-2 text-suave">Você pode pedir um novo link em Minha conta.</p>}
      <Link href={final.ok ? "/produtos" : "/conta"} className="botao botao-escuro mt-6">
        {final.ok ? "Ver produtos" : "Ir para minha conta"}
      </Link>
    </div>
  );
}

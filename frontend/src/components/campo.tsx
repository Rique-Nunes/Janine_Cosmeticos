import { useId, useState } from "react";
import { Eye, EyeOff } from "lucide-react";

type Extra = { rotulo: string; erro?: string; ajuda?: string; className?: string };

function Moldura({
  id,
  rotulo,
  erro,
  ajuda,
  opcional,
  className = "",
  children,
}: Extra & { id: string; opcional: boolean; children: React.ReactNode }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block font-medium">
        {rotulo}
        {opcional && <span className="font-normal text-suave"> (opcional)</span>}
      </label>
      {children}
      {(erro || ajuda) && (
        <p id={`${id}-nota`} className={`mt-1.5 text-sm ${erro ? "font-medium text-brasa" : "text-suave"}`}>
          {erro || ajuda}
        </p>
      )}
    </div>
  );
}

const ligacoes = (id: string, { erro, ajuda }: Extra) => ({
  id,
  "aria-invalid": erro ? true : undefined,
  "aria-describedby": erro || ajuda ? `${id}-nota` : undefined,
});

export function Campo({ rotulo, erro, ajuda, className, ...resto }: Extra & React.ComponentProps<"input">) {
  const id = useId();
  const extra = { rotulo, erro, ajuda, className };
  return (
    <Moldura id={id} {...extra} opcional={!resto.required}>
      {resto.type === "password" ? (
        <EntradaSenha {...resto} {...ligacoes(id, extra)} />
      ) : (
        <input {...resto} {...ligacoes(id, extra)} className="entrada" />
      )}
    </Moldura>
  );
}

function EntradaSenha(props: React.ComponentProps<"input">) {
  const [visivel, setVisivel] = useState(false);
  const Icone = visivel ? EyeOff : Eye;
  return (
    <div className="relative">
      <input {...props} type={visivel ? "text" : "password"} autoCapitalize="none" spellCheck={false} className="entrada pr-12" />
      <button
        type="button"
        onClick={() => setVisivel((v) => !v)}
        aria-label={visivel ? "Ocultar senha" : "Mostrar senha"}
        aria-controls={props.id}
        className="absolute inset-y-0 right-0.5 grid w-11 place-items-center rounded-xl text-suave hover:text-cacau"
      >
        <Icone aria-hidden className="size-5" />
      </button>
    </div>
  );
}

/** Código da verificação em duas etapas. Aceita letras: pode ser um código de recuperação. */
export function CampoCodigo({ erro, ajuda, focar }: Pick<Extra, "erro" | "ajuda"> & { focar?: boolean }) {
  return (
    <Campo
      rotulo="Código"
      name="codigo"
      autoComplete="one-time-code"
      autoCapitalize="characters"
      spellCheck={false}
      minLength={6}
      maxLength={30}
      required
      autoFocus={focar}
      ajuda={ajuda}
      erro={erro}
    />
  );
}

export function CampoTexto({ rotulo, erro, ajuda, className, ...resto }: Extra & React.ComponentProps<"textarea">) {
  const id = useId();
  const extra = { rotulo, erro, ajuda, className };
  return (
    <Moldura id={id} {...extra} opcional={!resto.required}>
      <textarea {...resto} {...ligacoes(id, extra)} className="entrada" />
    </Moldura>
  );
}

export function Selecao({ rotulo, erro, ajuda, className, ...resto }: Extra & React.ComponentProps<"select">) {
  const id = useId();
  const extra = { rotulo, erro, ajuda, className };
  return (
    <Moldura id={id} {...extra} opcional={!resto.required}>
      <select {...resto} {...ligacoes(id, extra)} className="entrada" />
    </Moldura>
  );
}

export function Erro({ children }: { children?: React.ReactNode }) {
  return (
    <p role="alert" className="rounded-xl bg-[#f8e3dd] px-4 py-3 font-medium text-[#7d2e1f] empty:hidden">
      {children}
    </p>
  );
}

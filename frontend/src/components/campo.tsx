import { useId } from "react";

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
      <input {...resto} {...ligacoes(id, extra)} className="entrada" />
    </Moldura>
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

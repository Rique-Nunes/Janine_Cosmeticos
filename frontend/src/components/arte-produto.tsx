/** Ilustração usada quando o produto ou a categoria ainda não tem foto. */

type Desenho = { fundo: string; forma: React.ReactNode; sombra: number };

const Batom = (
  <>
    <path d="M84 92V58c0-10 22-24 32-24v58Z" fill="#C96659" />
    <rect x="80" y="90" width="40" height="26" rx="3" fill="#E8C9A8" />
    <rect x="72" y="114" width="56" height="54" rx="6" fill="#382820" />
  </>
);
const Pote = (
  <>
    <rect x="50" y="82" width="100" height="82" rx="14" fill="#E98576" />
    <rect x="44" y="58" width="112" height="30" rx="8" fill="#593D32" />
    <rect x="66" y="108" width="68" height="32" rx="4" fill="#FDFBF9" />
    <path d="M76 120h48M76 129h28" stroke="#593D32" strokeWidth="3" strokeLinecap="round" />
  </>
);
const Perfume = (
  <>
    <rect x="86" y="34" width="28" height="22" rx="4" fill="#382820" />
    <rect x="92" y="54" width="16" height="14" fill="#C9A27A" />
    <rect x="54" y="66" width="92" height="102" rx="18" fill="#F6D9D2" />
    <path d="M54 112c24-14 60 12 92-4v42a18 18 0 0 1-18 18H72a18 18 0 0 1-18-18Z" fill="#E98576" />
  </>
);
const Serum = (
  <>
    <path d="M90 28h20v26H90z" fill="#593D32" />
    <rect x="82" y="50" width="36" height="24" rx="4" fill="#382820" />
    <path d="M78 74h44c10 6 14 14 14 24v58a12 12 0 0 1-12 12H76a12 12 0 0 1-12-12V98c0-10 4-18 14-24Z" fill="#C97B5A" />
    <rect x="76" y="108" width="48" height="36" rx="3" fill="#FDFBF9" />
  </>
);
const Secador = (
  <>
    <path d="m96 106 34-4-10 60a10 10 0 0 1-12 8l-12-2a8 8 0 0 1-6-10Z" fill="#593D32" />
    <path d="M44 62 30 56v52l14-6Z" fill="#382820" />
    <path d="M42 60h78a28 28 0 0 1 0 56H78c-14 0-24-6-36-14Z" fill="#E98576" />
    <circle cx="122" cy="88" r="14" fill="#382820" />
    <path d="M114 82h16M114 88h16M114 94h16" stroke="#E98576" strokeWidth="2.500" strokeLinecap="round" />
  </>
);

const DESENHOS: [RegExp, Desenho][] = [
  [/maqui|batom|olho|labio|boca/, { fundo: "#F3DCD4", forma: Batom, sombra: 38 }],
  [/cabel|shampoo|capilar/, { fundo: "#EADBCB", forma: Pote, sombra: 50 }],
  [/perfum|fragr|splash|colonia/, { fundo: "#EFE3D3", forma: Perfume, sombra: 44 }],
  [/skin|pele|facial|corpo/, { fundo: "#E7E2D5", forma: Serum, sombra: 37 }],
  [/aparelh|secador|prancha|eletr/, { fundo: "#E9DAD3", forma: Secador, sombra: 46 }],
];
const PADRAO: Desenho = { fundo: "#F0E8E0", forma: Pote, sombra: 50 };

const normalizar = (t: string) =>
  t
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase();

export function ArteProduto({
  categoria,
  className = "",
  inteira = false,
}: {
  categoria: string;
  className?: string;
  /** Mostra o desenho todo, sem cortar, quando a moldura é mais larga que alta. */
  inteira?: boolean;
}) {
  const nome = normalizar(categoria);
  const { fundo, forma, sombra } = DESENHOS.find(([padrao]) => padrao.test(nome))?.[1] ?? PADRAO;
  return (
    <svg
      viewBox="0 0 200 200"
      preserveAspectRatio={inteira ? "xMidYMid meet" : "xMidYMid slice"}
      aria-hidden
      className={className}
      style={{ background: fundo }}
    >
      <ellipse cx="100" cy="171" rx={sombra} ry="6" fill="#382820" opacity="0.120" />
      {forma}
    </svg>
  );
}

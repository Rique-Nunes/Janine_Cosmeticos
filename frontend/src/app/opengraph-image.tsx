import { ImageResponse } from "next/og";

export const alt = "Janine Cosméticos: beleza para todas as suas versões";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/** Imagem mostrada ao compartilhar o site em redes sociais e no WhatsApp. */
export default function Imagem() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 90px",
          background: "#e98576",
          color: "#382820",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", width: 640 }}>
          <div style={{ fontSize: 120, letterSpacing: -5, lineHeight: 1 }}>Janine</div>
          <div style={{ fontSize: 44, marginTop: 8 }}>cosméticos</div>
          <div style={{ fontSize: 40, marginTop: 56, lineHeight: 1.3 }}>Beleza para todas as suas versões</div>
        </div>
        <div style={{ display: "flex", width: 300, height: 450, borderRadius: "150px 150px 40px 40px", background: "#f3dcd4" }}>
          <svg width="300" height="450" viewBox="50 10 100 180">
            <path d="M84 92V58c0-10 22-24 32-24v58Z" fill="#C96659" />
            <rect x="80" y="90" width="40" height="26" rx="3" fill="#E8C9A8" />
            <rect x="72" y="114" width="56" height="54" rx="6" fill="#382820" />
          </svg>
        </div>
      </div>
    ),
    size,
  );
}

export function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex flex-col leading-none ${className}`}>
      <span className="font-titulo text-[1.750rem] font-bold tracking-[-0.045em]">Janine</span>
      <span className="mt-0.5 text-[0.8125rem] opacity-80">cosméticos</span>
    </span>
  );
}

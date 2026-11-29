/** Header band for public inner pages: light, quiet, with a faint measurement grid. */
export default function PageHeader({ eyebrow, title, subtitle, children }) {
  return (
    <section className="relative overflow-hidden border-b border-line bg-surface">
      <div className="bg-grid pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_75%)]" aria-hidden="true" />
      <div className="container-app relative py-14 text-center sm:py-16">
        {eyebrow && <p className="eyebrow justify-center animate-fade-up">{eyebrow}</p>}
        <h1 className="mx-auto mt-3 max-w-3xl font-display text-3xl font-bold tracking-tight text-ink sm:text-4xl animate-fade-up [animation-delay:60ms]">
          {title}
        </h1>
        {subtitle && (
          <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-muted animate-fade-up [animation-delay:120ms]">
            {subtitle}
          </p>
        )}
        {children}
      </div>
    </section>
  );
}

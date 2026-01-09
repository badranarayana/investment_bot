import { ReactNode } from "react";

type PanelProps = {
  title: string;
  subtitle?: string;
  children: ReactNode;
  className?: string;
};

export function Panel({ title, subtitle, children, className }: PanelProps) {
  const classes = ["panel"];
  if (className) {
    classes.push(className);
  }
  return (
    <section className={classes.join(" ")}>
      <header className="panel__header">
        <div>
          <h2>{title}</h2>
          {subtitle ? <p>{subtitle}</p> : null}
        </div>
      </header>
      <div className="panel__body">{children}</div>
    </section>
  );
}

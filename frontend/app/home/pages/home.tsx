import {
  ArrowDown,
  ArrowRight,
  Building2,
  DoorOpen,
  History,
  LayoutDashboard,
  LogIn,
  Mail,
  ShieldCheck,
  UserCheck,
  UserPlus,
} from "lucide-react";
import { getSession } from "~/sessions.server";
import type { Route } from "./+types/home";
import { Button } from "~/shared/components/button";
import { buildClassName } from "~/shared/utils/build-class-name";
import { Link } from "react-router";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Inicio | Ediflow" },
    {
      name: "description",
      content:
        "Ediflow reúne en un solo lugar la administración del edificio, los residentes y la portería: invitaciones, roles y permisos, zonas, edificios y unidades, registro de visitas e historial de accesos.",
    },
  ];
}

export async function loader({ request }: Route.LoaderArgs) {
  const session = await getSession(request.headers.get("Cookie"));
  return { isAuthenticated: session.has("refreshToken") };
}

const NAV_LINKS = [
  { href: "#propuesta", label: "Propuesta" },
  { href: "#funcionalidades", label: "Funcionalidades" },
  { href: "#como-funciona", label: "Cómo funciona" },
] as const;

const CAPABILITIES = [
  "Invitaciones",
  "Roles y permisos",
  "Zona → Edificio → Unidad",
  "Entradas y salidas",
  "Historial con filtros",
] as const;

const AUDIENCES = [
  {
    title: "Administración",
    description:
      "Invita a cada persona con su rol y organiza zonas, edificios y unidades sin depender de planillas sueltas.",
  },
  {
    title: "Residentes",
    description:
      "Activan su cuenta desde una invitación y entran a un dashboard con la información que les corresponde.",
  },
  {
    title: "Portería y seguridad",
    description:
      "Registran entradas y salidas de visitas y consultan el historial cuando lo necesitan.",
  },
] as const;

const FEATURES = [
  {
    icon: UserPlus,
    title: "Invitaciones, activación e inicio de sesión",
    description:
      "Cada persona recibe una invitación, activa su cuenta desde un enlace seguro y entra con su email y contraseña.",
  },
  {
    icon: ShieldCheck,
    title: "Perfiles, roles y permisos",
    description:
      "Cada usuario tiene un rol definido y accede solo a la información y las acciones que le corresponden.",
  },
  {
    icon: Building2,
    title: "Zona → Edificio → Unidad",
    description:
      "La estructura de la comunidad ordenada por niveles, para asociar personas y registros al lugar correcto.",
  },
  {
    icon: DoorOpen,
    title: "Entradas y salidas de visitas",
    description:
      "Portería registra el ingreso y la salida de cada visita, vinculados al edificio y a la unidad.",
  },
  {
    icon: History,
    title: "Historial de accesos con filtros",
    description:
      "Consulta los movimientos por fecha, edificio, unidad o responsable, según tus permisos.",
  },
] as const;

const STEPS = [
  {
    icon: Mail,
    title: "Invitación",
    description:
      "Una persona autorizada envía una invitación con un enlace seguro.",
  },
  {
    icon: UserCheck,
    title: "Activación",
    description: "El destinatario completa su registro y activa su cuenta.",
  },
  {
    icon: LogIn,
    title: "Inicio de sesión",
    description: "Ingresa con su email y contraseña.",
  },
  {
    icon: LayoutDashboard,
    title: "Dashboard según permisos",
    description: "Accede al panel que corresponde a su rol y autorizaciones.",
  },
] as const;

const focusRing =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background";

export default function Home({ loaderData }: Route.ComponentProps) {
  const { isAuthenticated } = loaderData;

  return (
    <div className="relative isolate min-h-screen overflow-x-clip bg-background text-foreground">
      <a
        href="#contenido"
        className={buildClassName(
          "sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[60] focus:rounded-full focus:bg-primary focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-primary-foreground",
          focusRing,
        )}
      >
        Saltar al contenido
      </a>
      <PageGrid />
      <SiteHeader isAuthenticated={isAuthenticated} />
      <main id="contenido">
        <Hero isAuthenticated={isAuthenticated} />
        <ProposalSection />
        <FeaturesSection />
        <HowItWorksSection />
        <ClosingCta isAuthenticated={isAuthenticated} />
      </main>
      <SiteFooter />
    </div>
  );
}

function PageGrid() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 -z-10 mx-auto grid h-full w-full max-w-[1400px] grid-cols-4 px-5 sm:px-8 lg:grid-cols-12 lg:px-12"
    >
      {Array.from({ length: 12 }, (_, index) => (
        <span
          key={index}
          className={buildClassName(
            "border-l border-border/30",
            index >= 4 && "hidden lg:block",
          )}
        />
      ))}
    </div>
  );
}

function BrandMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 28 28"
      aria-hidden="true"
      className={buildClassName("size-7 shrink-0", className)}
    >
      <rect
        x="1.5"
        y="4"
        width="20"
        height="5.5"
        rx="1.5"
        fill="currentColor"
      />
      <rect
        x="5.5"
        y="11.25"
        width="21"
        height="5.5"
        rx="1.5"
        fill="currentColor"
      />
      <rect
        x="1.5"
        y="18.5"
        width="12"
        height="5.5"
        rx="1.5"
        fill="currentColor"
      />
      <rect
        x="16.5"
        y="18.5"
        width="10"
        height="5.5"
        rx="1.5"
        className="text-primary"
        fill="currentColor"
      />
    </svg>
  );
}

function SiteHeader({ isAuthenticated }: { isAuthenticated: boolean }) {
  return (
    <header className="sticky top-0 z-50 border-b border-border/70 bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-[1400px] items-center justify-between gap-4 px-5 sm:px-8 lg:h-20 lg:px-12">
        <a
          href="/"
          aria-label="Ediflow, inicio"
          className={buildClassName(
            "inline-flex shrink-0 items-center gap-2.5 rounded-sm text-foreground",
            focusRing,
          )}
        >
          <BrandMark />
          <span className="font-display text-xl font-bold tracking-[-0.02em] sm:text-2xl">
            ediflow
          </span>
        </a>

        <nav
          aria-label="Navegación principal"
          className="hidden items-center gap-8 md:flex"
        >
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className={buildClassName(
                "rounded-sm text-sm font-medium text-muted-foreground transition-colors hover:text-foreground",
                focusRing,
              )}
            >
              {link.label}
            </a>
          ))}
          <Link
            to="/request-access"
            className={buildClassName(
              "rounded-sm font-medium text-muted-foreground transition-colors hover:text-foreground",
              focusRing,
            )}
          >
            Solicitar acceso
          </Link>
        </nav>

        <Button
          as="a"
          href={isAuthenticated ? "/residents/dashboard" : "/login"}
          size="md"
          className="w-auto shrink-0"
        >
          {isAuthenticated ? "Ir al dashboard" : "Iniciar sesión"}
        </Button>
      </div>
    </header>
  );
}

function SectionKicker({ index, label }: { index: string; label: string }) {
  return (
    <p className="flex items-center gap-3 text-[10px] font-semibold tracking-[0.22em] text-muted-foreground uppercase">
      <span className="font-display text-xs font-bold text-foreground">
        {index}
      </span>
      <span aria-hidden="true" className="h-px w-8 bg-border" />
      {label}
    </p>
  );
}

function Hero({ isAuthenticated }: { isAuthenticated: boolean }) {
  return (
    <section
      aria-labelledby="hero-title"
      className="flex flex-col border-b border-border lg:min-h-[calc(100svh_-_5rem)]"
    >
      <div className="mx-auto grid w-full max-w-[1400px] flex-1 items-center gap-12 px-5 pt-10 pb-12 sm:px-8 lg:grid-cols-12 lg:gap-6 lg:px-12 lg:py-16">
        <div className="flex flex-col lg:col-span-7 lg:pr-10">
          <p className="flex flex-wrap items-center gap-x-3 gap-y-2 text-[10px] font-semibold tracking-[0.2em] text-muted-foreground uppercase">
            <span className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1.5 text-foreground">
              <span
                aria-hidden="true"
                className="size-1.5 rounded-full bg-primary"
              />
              Plataforma de gestión residencial
            </span>
            <span>MVP · Primera etapa</span>
          </p>

          <h1
            id="hero-title"
            className="mt-8 font-display text-[clamp(3.4rem,8.8vw,8rem)] leading-[0.86] font-extrabold tracking-[-0.03em] text-balance"
          >
            Tu edificio,
            <span className="mt-1 block w-fit bg-lime-accent px-2.5 pb-1 text-lime-accent-foreground sm:px-4">
              en orden.
            </span>
          </h1>

          <p className="mt-8 max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Ediflow reúne en un solo lugar la administración del edificio, la
            comunidad de residentes y el trabajo de portería y seguridad.
            Gestiona invitaciones, roles y permisos, la estructura de zonas,
            edificios y unidades, y el registro de visitas con su historial.
          </p>

          <div className="mt-9 flex flex-col items-start gap-5 sm:flex-row sm:items-center sm:gap-7">
            <Button
              as="a"
              href={isAuthenticated ? "/residents/dashboard" : "/login"}
              size="lg"
              icon={isAuthenticated ? <LayoutDashboard /> : <ArrowRight />}
              iconPosition="right"
              className="w-full sm:w-auto"
            >
              {isAuthenticated ? "Ir al dashboard" : "Iniciar sesión"}
            </Button>

            <a
              href="#funcionalidades"
              className={buildClassName(
                "group inline-flex items-center gap-2 rounded-sm text-sm font-semibold text-foreground underline decoration-border decoration-2 underline-offset-4 transition-colors hover:decoration-primary",
                focusRing,
              )}
            >
              Ver funcionalidades
              <ArrowDown
                aria-hidden="true"
                className="size-4 transition-transform group-hover:translate-y-0.5"
              />
            </a>
          </div>
        </div>

        <div className="relative lg:col-span-5">
          <div className="flex items-center justify-between gap-4 text-[10px] font-semibold tracking-[0.2em] text-muted-foreground uppercase">
            <span>Lámina 01</span>
            <span className="inline-flex items-center gap-2">
              <span aria-hidden="true" className="h-px w-8 bg-border" />
              Comunidad
            </span>
          </div>

          <figure className="relative mt-3 overflow-hidden rounded-[2rem] border border-border bg-card shadow-2xl shadow-foreground/10">
            <img
              src="/fondo-login.jpg"
              width={1200}
              height={896}
              fetchPriority="high"
              alt="Complejo residencial con edificios curvos, jardines y un estanque rodeado de vegetación"
              className="h-[320px] w-full object-cover sm:h-[420px] lg:h-[540px]"
            />
            <div
              aria-hidden="true"
              className="absolute inset-0 bg-linear-to-t from-scrim/75 via-scrim/15 to-scrim/5"
            />

            <div className="absolute top-4 left-4 inline-flex items-center gap-2 rounded-full border border-border/60 bg-background/90 px-3 py-1.5 text-xs font-semibold text-foreground backdrop-blur-sm">
              <Building2 aria-hidden="true" className="size-3.5 text-primary" />
              Zona 1 · Edificio A
            </div>

            <figcaption className="absolute right-4 bottom-4 left-4">
              <div className="flex items-center gap-3 rounded-2xl border border-border/60 bg-card/95 p-4 shadow-lg shadow-scrim/15 backdrop-blur-sm">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-accent text-accent-foreground">
                  <DoorOpen aria-hidden="true" className="size-5" />
                </span>
                <div className="min-w-0">
                  <p className="flex items-center gap-2 text-[10px] font-semibold tracking-[0.18em] text-muted-foreground uppercase">
                    <span
                      aria-hidden="true"
                      className="size-1.5 rounded-full bg-primary"
                    />
                    Entrada registrada
                  </p>
                  <p className="mt-0.5 truncate text-sm font-semibold text-card-foreground">
                    Visita · Unidad 4B · 18:42
                  </p>
                </div>
              </div>
            </figcaption>
          </figure>

          <div
            aria-hidden="true"
            className="mt-4 flex items-center gap-3 text-[10px] font-semibold tracking-[0.18em] text-muted-foreground uppercase"
          >
            <span>Zona</span>
            <span className="h-px flex-1 bg-border" />
            <span>Edificio</span>
            <span className="h-px flex-1 bg-border" />
            <span>Unidad</span>
          </div>
        </div>
      </div>

      <div className="border-t border-border bg-card/50">
        <ul className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-6 gap-y-2 px-5 py-4 text-[10px] font-semibold tracking-[0.18em] text-muted-foreground uppercase sm:px-8 lg:px-12">
          <li className="text-foreground">Incluye</li>
          {CAPABILITIES.map((capability) => (
            <li key={capability} className="inline-flex items-center gap-2">
              <span
                aria-hidden="true"
                className="size-1 rounded-full bg-primary"
              />
              {capability}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function ProposalSection() {
  return (
    <section
      id="propuesta"
      aria-labelledby="propuesta-title"
      className="scroll-mt-20 border-b border-border py-20 lg:py-28"
    >
      <div className="mx-auto grid max-w-[1400px] gap-12 px-5 sm:px-8 lg:grid-cols-12 lg:gap-6 lg:px-12">
        <div className="lg:col-span-7 lg:pr-8">
          <SectionKicker index="01" label="La propuesta" />
          <h2
            id="propuesta-title"
            className="mt-6 max-w-3xl font-display text-[clamp(2.4rem,5vw,4.6rem)] leading-[0.95] font-bold tracking-[-0.03em] text-balance"
          >
            Menos planillas sueltas.{" "}
            <span className="text-muted-foreground">
              Más claridad para toda la comunidad.
            </span>
          </h2>
          <p className="mt-6 max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Ediflow ordena la información del edificio y los accesos de cada
            persona en un solo lugar. Cada registro queda asociado a su zona,
            edificio y unidad, y visible solo para quien tiene permiso.
          </p>
        </div>

        <div className="lg:col-span-5">
          <dl className="border-t border-border">
            {AUDIENCES.map((audience, index) => (
              <div
                key={audience.title}
                className="grid grid-cols-[2.5rem_1fr] gap-x-4 gap-y-1 border-b border-border py-6"
              >
                <dt className="col-span-2 flex items-baseline gap-4 font-display text-xl font-semibold tracking-[-0.01em] text-foreground">
                  <span className="text-sm font-bold text-muted-foreground tabular-nums">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  {audience.title}
                </dt>
                <dd className="col-start-2 text-sm leading-relaxed text-muted-foreground">
                  {audience.description}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}

function FeaturesSection() {
  return (
    <section
      id="funcionalidades"
      aria-labelledby="funcionalidades-title"
      className="scroll-mt-20 border-b border-border py-20 lg:py-28"
    >
      <div className="mx-auto grid max-w-[1400px] gap-12 px-5 sm:px-8 lg:grid-cols-12 lg:gap-6 lg:px-12">
        <div className="lg:col-span-5">
          <SectionKicker index="02" label="Funcionalidades" />
          <h2
            id="funcionalidades-title"
            className="mt-6 max-w-lg font-display text-[clamp(2.4rem,5vw,4.6rem)] leading-[0.95] font-bold tracking-[-0.03em] text-balance"
          >
            Lo que ya puedes hacer con Ediflow.
          </h2>
          <p className="mt-6 max-w-md text-base leading-relaxed text-muted-foreground">
            Estas son las capacidades incluidas en esta primera etapa del
            producto. El resto llega cuando esté confirmado: acá no vas a
            encontrar promesas vacías.
          </p>
        </div>

        <div className="lg:col-span-7">
          <ol className="border-t border-border">
            {FEATURES.map((feature, index) => {
              const Icon = feature.icon;

              return (
                <li
                  key={feature.title}
                  className="group border-b border-border"
                >
                  <div className="grid grid-cols-[2rem_1fr_auto] items-start gap-x-3 py-7 sm:grid-cols-[3rem_1fr_auto] sm:gap-x-6">
                    <span className="font-display text-xl font-bold text-muted-foreground/70 tabular-nums transition-colors group-hover:text-foreground sm:text-2xl">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <div className="min-w-0">
                      <h3 className="font-display text-xl font-semibold tracking-[-0.01em] text-foreground sm:text-2xl">
                        {feature.title}
                      </h3>
                      <p className="mt-2 max-w-xl text-sm leading-relaxed text-muted-foreground sm:text-base">
                        {feature.description}
                      </p>
                    </div>
                    <span className="flex size-9 shrink-0 items-center justify-center rounded-full border border-border bg-background text-foreground transition-colors group-hover:border-lime-accent group-hover:bg-lime-accent group-hover:text-lime-accent-foreground sm:size-11">
                      <Icon aria-hidden="true" className="size-4 sm:size-5" />
                    </span>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </section>
  );
}

function HowItWorksSection() {
  return (
    <section
      id="como-funciona"
      aria-labelledby="como-funciona-title"
      className="scroll-mt-20 border-b border-border bg-accent py-20 text-accent-foreground lg:py-28"
    >
      <div className="mx-auto max-w-[1400px] px-5 sm:px-8 lg:px-12">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <SectionKicker index="03" label="Cómo funciona" />
            <h2
              id="como-funciona-title"
              className="mt-6 max-w-2xl font-display text-[clamp(2.4rem,5vw,4.6rem)] leading-[0.95] font-bold tracking-[-0.03em] text-balance"
            >
              De la invitación al dashboard, en cuatro pasos.
            </h2>
          </div>
          <p className="max-w-sm text-sm leading-relaxed text-muted-foreground lg:text-right">
            El backend define el rol y los permisos de cada persona. La interfaz
            adapta el menú y las acciones a lo que cada perfil puede hacer.
          </p>
        </div>

        <div className="relative mt-14">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute top-[22px] right-0 left-0 hidden h-px bg-border lg:block"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute top-0 bottom-0 left-[22px] w-px bg-border lg:hidden"
          />

          <ol className="relative grid gap-10 lg:grid-cols-4 lg:gap-6">
            {STEPS.map((step, index) => {
              const Icon = step.icon;

              return (
                <li
                  key={step.title}
                  className="relative grid grid-cols-[44px_1fr] items-start gap-5 lg:block"
                >
                  <span className="relative z-10 flex size-11 shrink-0 items-center justify-center rounded-full border border-border bg-background text-foreground">
                    <Icon aria-hidden="true" className="size-5" />
                  </span>
                  <div className="lg:mt-6">
                    <p className="text-[10px] font-semibold tracking-[0.2em] text-muted-foreground uppercase">
                      Paso {String(index + 1).padStart(2, "0")}
                    </p>
                    <h3 className="mt-2 font-display text-xl font-semibold tracking-[-0.01em]">
                      {step.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                      {step.description}
                    </p>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </section>
  );
}

function ClosingCta({ isAuthenticated }: { isAuthenticated: boolean }) {
  return (
    <section
      aria-labelledby="cta-title"
      className="relative overflow-hidden border-b border-border bg-foreground text-background"
    >
      <div className="mx-auto grid max-w-[1400px] gap-10 px-5 py-20 sm:px-8 lg:grid-cols-12 lg:items-end lg:gap-6 lg:px-12 lg:py-28">
        <div className="lg:col-span-8">
          <p className="flex items-center gap-3 text-[10px] font-semibold tracking-[0.22em] text-background/65 uppercase">
            <span aria-hidden="true" className="h-px w-8 bg-background/40" />
            Tu próximo paso
          </p>
          <h2
            id="cta-title"
            className="mt-6 max-w-3xl font-display text-[clamp(2.6rem,6vw,5.6rem)] leading-[0.92] font-extrabold tracking-[-0.03em] text-balance"
          >
            Ordena tu edificio desde hoy.
          </h2>
          <p className="mt-6 max-w-xl text-base leading-relaxed text-background/75 sm:text-lg">
            Si ya tienes una cuenta, ingresa a Ediflow. Si todavía no, pide a tu
            administrador que te envíe una invitación.
          </p>
        </div>

        <div className="lg:col-span-4 lg:justify-self-end">
          <Button
            as="a"
            href={isAuthenticated ? "/residents/dashboard" : "/login"}
            variant="secondary"
            size="lg"
            icon={<ArrowRight />}
            iconPosition="right"
            className="w-full sm:w-auto"
          >
            {isAuthenticated ? "Ir al dashboard" : "Iniciar sesión"}
          </Button>
        </div>
      </div>
    </section>
  );
}

function SiteFooter() {
  return (
    <footer className="relative overflow-hidden bg-background">
      <div className="mx-auto flex max-w-[1400px] flex-col gap-10 px-5 pt-14 pb-10 sm:px-8 lg:flex-row lg:items-start lg:justify-between lg:px-12">
        <div className="max-w-xs">
          <a
            href="/"
            aria-label="Ediflow, inicio"
            className={buildClassName(
              "inline-flex items-center gap-2.5 rounded-sm text-foreground",
              focusRing,
            )}
          >
            <BrandMark />
            <span className="font-display text-xl font-bold tracking-[-0.02em]">
              ediflow
            </span>
          </a>
          <p className="mt-4 text-sm leading-relaxed text-muted-foreground">
            Gestión de edificios, residentes y portería en una sola plataforma.
          </p>
        </div>

        <nav
          aria-label="Secciones de la página"
          className="flex flex-wrap gap-x-8 gap-y-3 text-sm"
        >
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className={buildClassName(
                "rounded-sm font-medium text-muted-foreground transition-colors hover:text-foreground",
                focusRing,
              )}
            >
              {link.label}
            </a>
          ))}
        </nav>
      </div>

      <div className="mx-auto max-w-[1400px] px-5 sm:px-8 lg:px-12">
        <div className="flex flex-wrap items-end justify-between gap-2 border-b border-border pb-4 text-[10px] font-semibold tracking-[0.18em] text-muted-foreground uppercase">
          <span>© {new Date().getFullYear()} Ediflow</span>
          <span>Hecho para comunidades conectadas</span>
        </div>
        <p
          aria-hidden="true"
          className="pointer-events-none -mb-[0.18em] -translate-y-2 font-display text-[clamp(4.5rem,19vw,17rem)] leading-[0.8] font-extrabold tracking-[-0.04em] text-foreground/10 select-none"
        >
          ediflow
        </p>
      </div>
    </footer>
  );
}

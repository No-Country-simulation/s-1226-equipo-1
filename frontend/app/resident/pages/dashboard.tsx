import type { Route } from "./+types/dashboard";
import { Calendar, TriangleAlert, Wallet } from "lucide-react";
import { Button } from "~/shared/components/button";
import { PendingTaskCard } from "~/resident/components/pending-task-card";
import { QuickAccessCard } from "~/resident/components/quick-access-card";
import { NextEventCard } from "~/resident/components/next-event-card";
import { NoticePill, type Notice } from "~/resident/components/notice-pill";
import {
  accentStyles,
  taskIcons,
  type Accent,
  type TaskIcon,
} from "~/resident/utils/dashboard-styles";
import { requireRole } from "~/shared/auth/require-role.server";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Panel del residente | Ediflow" },
    {
      name: "description",
      content: "Consulta el resumen de tu edificio y tu comunidad en Ediflow.",
    },
  ];
}

export const middleware: Route.MiddlewareFunction[] = [requireRole("resident")];

type PendingTaskData = {
  title: string;
  subtitle: string;
  icon: TaskIcon;
  accent: Accent;
};

type QuickAccessData = {
  label: string;
  icon: TaskIcon;
  accent: Accent;
};

type DashboardData = {
  paymentIssue: {
    label: string;
    timeAgoLabel: string;
    title: string;
    detail: string;
  };
  notices: Notice[];
  pendingTasks: PendingTaskData[];
  quickAccesses: QuickAccessData[];
  balance: {
    amountLabel: string;
    dueDateLabel: string;
  };
  nextEvent: {
    title: string;
    description: string;
  };
};

export function loader(): DashboardData {
  return {
    paymentIssue: {
      label: "Pago no completado",
      timeAgoLabel: "Hace 12 min",
      title: "Error al cobrar cuota de diciembre",
      detail: "Tarjeta ••4821 rechazada · $1,850",
    },
    notices: [
      {
        text: "Fumigación general sábado 10:00 AM",
        tone: "orange",
        dots: ["orange"],
        muted: false,
        trailing: { kind: "badge", label: "Quiz" },
      },
      {
        text: "Asamblea ordinaria · Jue 15 ene 19:00",
        tone: "yellow",
        dots: ["yellow"],
        muted: false,
        trailing: { kind: "chevron" },
      },
      {
        text: "Paquete Amazon en caseta · Gimnasio cerrado 14-16 h",
        tone: "green",
        dots: ["blue", "green"],
        muted: true,
        trailing: { kind: "link", label: "Ver 5" },
      },
    ],
    pendingTasks: [
      {
        title: "Paquete en caseta · Amazon",
        subtitle: "Llegó hoy 15:20 · Visitas y paquetes",
        icon: "qr",
        accent: "cielo",
      },
      {
        title: 'Tu reporte "Fuga en pasillo" está En proceso',
        subtitle: "Visita mañana 11:00 · Reportes",
        icon: "file",
        accent: "aurora",
      },
      {
        title: "Reserva del salón de eventos por aprobar",
        subtitle: "Sáb 20 dic · Áreas comunes",
        icon: "calendar",
        accent: "agua",
      },
      {
        title: "Cuota de diciembre vence en 5 días",
        subtitle: "Finanzas",
        icon: "wallet",
        accent: "pasto",
      },
    ],
    quickAccesses: [
      { label: "Registrar visita", icon: "qr", accent: "cielo" },
      { label: "Reservar área", icon: "calendar", accent: "agua" },
      { label: "Hacer un reporte", icon: "file", accent: "aurora" },
      { label: "Pagar", icon: "wallet", accent: "pasto" },
    ],
    balance: {
      amountLabel: "$1,850",
      dueDateLabel: "25 dic",
    },
    nextEvent: {
      title: "Asamblea ordinaria · Jue 15 ene 19:00",
      description: "Salón de eventos",
    },
  };
}

export default function Dashboard({ loaderData }: Route.ComponentProps) {
  const { paymentIssue, notices, pendingTasks, quickAccesses, balance, nextEvent } =
    loaderData;

  return (
    <div className="grid grid-cols-1 md:grid-cols-12 gap-5 lg:gap-6">
      <DashboardLeftColumn
        paymentIssue={paymentIssue}
        notices={notices}
        pendingTasks={pendingTasks}
      />
      <DashboardRightColumn
        balance={balance}
        quickAccesses={quickAccesses}
        nextEvent={nextEvent}
      />
    </div>
  );
}

function DashboardLeftColumn({
  paymentIssue,
  notices,
  pendingTasks,
}: Pick<DashboardData, "paymentIssue" | "notices" | "pendingTasks">) {
  return (
    <div className="md:col-span-7 lg:col-span-8 space-y-4">
      <div className="rounded-2xl bg-card border-2 border-semaforo-red/40 p-4 sm:p-5 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-semaforo-red-bg text-semaforo-red-text text-xs font-semibold">
            <TriangleAlert className="w-3.5 h-3.5" />
            {paymentIssue.label}
          </span>
          <span className="text-xs text-muted-foreground">
            {paymentIssue.timeAgoLabel}
          </span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <div>
            <h3 className="font-bold text-foreground text-base sm:text-lg">
              {paymentIssue.title}
            </h3>
            <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
              {paymentIssue.detail}
            </p>
          </div>
          <Button
            variant="destructive"
            size="sm"
            className="shrink-0 font-semibold"
          >
            Reintentar
          </Button>
        </div>
      </div>

      <div className="space-y-2.5">
        {notices.map((notice) => (
          <NoticePill key={notice.text} {...notice} />
        ))}
      </div>

      <section className="pt-2">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-bold text-foreground text-base">
            Mis pendientes
          </h2>
          <button className="text-xs font-semibold text-link cursor-pointer hover:underline">
            Ver todo
          </button>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
          {pendingTasks.map((task) => {
            const Icon = taskIcons[task.icon];
            const accent = accentStyles[task.accent];

            return (
              <PendingTaskCard
                key={task.title}
                title={task.title}
                subtitle={task.subtitle}
                icon={
                  <Icon
                    className={`w-5 h-5 ${accent.iconTextClassName}`}
                  />
                }
                iconClassName={accent.iconClassName}
                className={accent.className}
              />
            );
          })}
        </div>
      </section>
    </div>
  );
}

function DashboardRightColumn({
  balance,
  quickAccesses,
  nextEvent,
}: Pick<DashboardData, "balance" | "quickAccesses" | "nextEvent">) {
  return (
    <div className="md:col-span-5 lg:col-span-4 space-y-5">
      <div className="rounded-2xl bg-card border-2 border-pasto/30 p-5 shadow-sm">
        <div className="flex flex-wrap gap-2 items-start justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
              <div className="p-1.5 rounded-lg bg-pasto-soft text-pasto">
                <Wallet className="w-4 h-4" />
              </div>
              <span>Mi saldo · A pagar</span>
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="text-3xl font-extrabold text-foreground">
                {balance.amountLabel}
              </span>
            </div>
          </div>
          <Button className="font-semibold shadow-sm">Pagar</Button>
        </div>
        <div className="flex flex-wrap gap-2 items-center justify-between mt-4 pt-3">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-semaforo-blue-bg text-semaforo-blue-text text-xs font-medium">
            <Calendar className="w-3.5 h-3.5" />
            Fecha límite: {balance.dueDateLabel}
          </span>
          <span className="text-xs text-muted-foreground">Pago total</span>
        </div>
      </div>

      <section>
        <h2 className="font-bold text-foreground text-base mb-3">
          Accesos rápidos
        </h2>
        <div className="grid grid-cols-2 gap-3">
          {quickAccesses.map((access) => {
            const Icon = taskIcons[access.icon];
            const accent = accentStyles[access.accent];

            return (
              <QuickAccessCard
                key={access.label}
                label={access.label}
                icon={
                  <Icon
                    className={`w-5 h-5 ${accent.iconTextClassName}`}
                  />
                }
                iconClassName={accent.iconClassName}
                className={accent.className}
              />
            );
          })}
        </div>
      </section>

      <section>
        <h2 className="font-bold text-foreground text-base mb-3">
          Próximo en el edificio
        </h2>
        <NextEventCard
          title={nextEvent.title}
          description={nextEvent.description}
        />
      </section>
    </div>
  );
}

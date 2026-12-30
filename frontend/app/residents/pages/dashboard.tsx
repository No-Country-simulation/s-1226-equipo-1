import type { Route } from "./+types/dashboard";
import {
  Calendar,
  ChevronRight,
  FileText,
  QrCode,
  TriangleAlert,
  Wallet,
} from "lucide-react";
import {
  PendingTaskCard,
  type PendingTask,
} from "~/residents/components/pending-task-card";
import {
  QuickAccessCard,
  type QuickAccess,
} from "~/residents/components/quick-access-card";
import { NextEventCard } from "~/residents/components/next-event-card";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Panel del residente | Ediflow" },
    {
      name: "description",
      content: "Consulta el resumen de tu edificio y tu comunidad en Ediflow.",
    },
  ];
}

const pendientes: PendingTask[] = [
  {
    title: "Paquete en caseta · Amazon",
    subtitle: "Llegó hoy 15:20 · Visitas y paquetes",
    icon: <QrCode className="w-5 h-5 text-cielo" />,
    iconClassName: "bg-cielo-soft",
    className: "border-cielo/30",
  },
  {
    title: 'Tu reporte "Fuga en pasillo" está En proceso',
    subtitle: "Visita mañana 11:00 · Reportes",
    icon: <FileText className="w-5 h-5 text-aurora" />,
    iconClassName: "bg-aurora-soft",
    className: "border-aurora/30",
  },
  {
    title: "Reserva del salón de eventos por aprobar",
    subtitle: "Sáb 20 dic · Áreas comunes",
    icon: <Calendar className="w-5 h-5 text-agua" />,
    iconClassName: "bg-agua-soft",
    className: "border-agua/30",
  },
  {
    title: "Cuota de diciembre vence en 5 días",
    subtitle: "Finanzas",
    icon: <Wallet className="w-5 h-5 text-pasto" />,
    iconClassName: "bg-pasto-soft",
    className: "border-pasto/30",
  },
];

const accesosRapidos: QuickAccess[] = [
  {
    label: "Registrar visita",
    icon: <QrCode className="w-5 h-5 text-cielo" />,
    iconClassName: "bg-cielo-soft",
    className: "border-cielo/30",
  },
  {
    label: "Reservar área",
    icon: <Calendar className="w-5 h-5 text-agua" />,
    iconClassName: "bg-agua-soft",
    className: "border-agua/30",
  },
  {
    label: "Hacer un reporte",
    icon: <FileText className="w-5 h-5 text-aurora" />,
    iconClassName: "bg-aurora-soft",
    className: "border-aurora/30",
  },
  {
    label: "Pagar",
    icon: <Wallet className="w-5 h-5 text-pasto" />,
    iconClassName: "bg-pasto-soft",
    className: "border-pasto/30",
  },
];

export default function Dashboard() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-12 gap-5 lg:gap-6">
      <DashboardLeftColumn />
      <DashboardRightColumn />
    </div>
  );
}

function DashboardLeftColumn() {
  return (
    <div className="md:col-span-7 lg:col-span-8 space-y-4">
      <div className="rounded-2xl bg-card border-2 border-semaforo-red/40 p-4 sm:p-5 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-semaforo-red-bg text-semaforo-red-text text-xs font-semibold">
            <TriangleAlert className="w-3.5 h-3.5" />
            Pago no completado
          </span>
          <span className="text-xs text-muted-foreground">Hace 12 min</span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <div>
            <h3 className="font-bold text-foreground text-base sm:text-lg">
              Error al cobrar cuota de diciembre
            </h3>
            <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
              Tarjeta ••4821 rechazada · $1,850 MXN
            </p>
          </div>
          <button className="px-4 py-2 rounded-xl bg-destructive hover:bg-destructive/90 text-on-destructive text-xs sm:text-sm font-semibold shrink-0 transition-colors">
            Reintentar
          </button>
        </div>
      </div>

      <div className="space-y-2.5">
        <div className="flex items-center justify-between px-4 py-2.5 rounded-full bg-card border-2 border-semaforo-orange/40">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm font-medium text-foreground truncate">
            <span className="w-2 h-2 rounded-full bg-semaforo-orange shrink-0" />
            <span className="truncate">Fumigación general sábado 10:00 AM</span>
          </div>
          <span className="px-2.5 py-0.5 rounded-full bg-semaforo-orange-bg text-semaforo-orange-text text-xs font-semibold shrink-0">
            Quiz
          </span>
        </div>

        <div className="flex items-center justify-between px-4 py-2.5 rounded-full bg-card border-2 border-semaforo-yellow/40">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm font-medium text-foreground truncate">
            <span className="w-2 h-2 rounded-full bg-semaforo-yellow shrink-0" />
            <span className="truncate">
              Asamblea ordinaria · Jue 15 ene 19:00
            </span>
          </div>
          <ChevronRight className="w-4 h-4 text-muted-foreground shrink-0" />
        </div>

        <div className="flex items-center justify-between px-4 py-2.5 rounded-full bg-card border-2 border-semaforo-green/40">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm text-muted-foreground truncate">
            <span className="w-2 h-2 rounded-full bg-semaforo-blue shrink-0" />
            <span className="w-2 h-2 rounded-full bg-semaforo-green shrink-0" />
            <span className="truncate">
              Paquete Amazon en caseta · Gimnasio cerrado 14-16 h
            </span>
          </div>
          <button className="text-xs font-semibold text-agua shrink-0 ml-2">
            Ver 5
          </button>
        </div>
      </div>

      <section className="pt-2">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-bold text-foreground text-base">
            Mis pendientes
          </h2>
          <button className="text-xs font-semibold text-link hover:underline">
            Ver todo
          </button>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
          {pendientes.map((item) => (
            <PendingTaskCard key={item.title} {...item} />
          ))}
        </div>
      </section>
    </div>
  );
}

function DashboardRightColumn() {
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
                $1,850
              </span>
              <span className="text-xs font-medium text-muted-foreground">
                MXN
              </span>
            </div>
          </div>
          <button className="px-5 py-2.5 rounded-xl bg-primary hover:bg-primary/90 text-primary-foreground font-semibold text-sm shadow-sm transition-colors">
            Pagar
          </button>
        </div>
        <div className="flex flex-wrap gap-2 items-center justify-between mt-4 pt-3 border-t border-outline-variant">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-semaforo-blue-bg text-semaforo-blue-text text-xs font-medium">
            <Calendar className="w-3.5 h-3.5" />
            Fecha límite: 25 dic
          </span>
          <span className="text-xs text-muted-foreground">
            Pago total
          </span>
        </div>
      </div>

      <section>
        <h2 className="font-bold text-foreground text-base mb-3">
          Accesos rápidos
        </h2>
        <div className="grid grid-cols-2 gap-3">
          {accesosRapidos.map((item) => (
            <QuickAccessCard key={item.label} {...item} />
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-bold text-foreground text-base mb-3">
          Próximo en el edificio
        </h2>
        <NextEventCard />
      </section>
    </div>
  );
}

import type { Route } from "./+types/dashboard";
import {
  AlertTriangleIcon,
  CalendarIcon,
  ChevronRightIcon,
  QrIcon,
  ReportIcon,
  WalletIcon,
} from "~/shared/components/icons";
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
    icon: <QrIcon className="w-5 h-5 text-sky-500" />,
    iconClassName: "bg-sky-50 dark:bg-sky-500/15",
    className: "border-sky-100 dark:border-sky-900/50",
  },
  {
    title: 'Tu reporte "Fuga en pasillo" está En proceso',
    subtitle: "Visita mañana 11:00 · Reportes",
    icon: <ReportIcon className="w-5 h-5 text-indigo-500" />,
    iconClassName: "bg-indigo-50 dark:bg-indigo-500/15",
    className: "border-indigo-100 dark:border-indigo-900/50",
  },
  {
    title: "Reserva del salón de eventos por aprobar",
    subtitle: "Sáb 20 dic · Áreas comunes",
    icon: <CalendarIcon className="w-5 h-5 text-teal-500" />,
    iconClassName: "bg-teal-50 dark:bg-teal-500/15",
    className: "border-teal-100 dark:border-teal-900/50",
  },
  {
    title: "Cuota de diciembre vence en 5 días",
    subtitle: "Finanzas",
    icon: <WalletIcon className="w-5 h-5 text-lime-500" />,
    iconClassName: "bg-lime-50 dark:bg-lime-500/15",
    className: "border-lime-100 dark:border-lime-900/50",
  },
];

const accesosRapidos: QuickAccess[] = [
  {
    label: "Registrar visita",
    icon: <QrIcon className="w-5 h-5 text-sky-500" />,
    iconClassName: "bg-sky-50 dark:bg-sky-500/15",
    className: "border-sky-100 dark:border-sky-900/50",
  },
  {
    label: "Reservar área",
    icon: <CalendarIcon className="w-5 h-5 text-teal-500" />,
    iconClassName: "bg-teal-50 dark:bg-teal-500/15",
    className: "border-teal-100 dark:border-teal-900/50",
  },
  {
    label: "Hacer un reporte",
    icon: <ReportIcon className="w-5 h-5 text-indigo-500" />,
    iconClassName: "bg-indigo-50 dark:bg-indigo-500/15",
    className: "border-indigo-100 dark:border-indigo-900/50",
  },
  {
    label: "Pagar",
    icon: <WalletIcon className="w-5 h-5 text-lime-500" />,
    iconClassName: "bg-lime-50 dark:bg-lime-500/15",
    className: "border-lime-100 dark:border-lime-900/50",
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
      <div className="rounded-2xl bg-white dark:bg-[#1A1D21] border-2 border-red-200 dark:border-red-500/40 p-4 sm:p-5 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-red-50 dark:bg-[#FF5A5F] text-red-600 dark:text-black text-xs font-semibold">
            <AlertTriangleIcon className="w-3.5 h-3.5" />
            Pago no completado
          </span>
          <span className="text-xs text-gray-400">Hace 12 min</span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <div>
            <h3 className="font-bold text-gray-900 dark:text-white text-base sm:text-lg">
              Error al cobrar cuota de diciembre
            </h3>
            <p className="text-xs sm:text-sm text-gray-500 dark:text-gray-400 mt-0.5">
              Tarjeta ••4821 rechazada · $1,850 MXN
            </p>
          </div>
          <button className="px-4 py-2 rounded-xl bg-[#FF5A5F] hover:bg-[#ff4248] text-black text-xs sm:text-sm font-semibold shrink-0 transition-colors">
            Reintentar
          </button>
        </div>
      </div>

      <div className="space-y-2.5">
        <div className="flex items-center justify-between px-4 py-2.5 rounded-full bg-white dark:bg-[#1A1D21] border-2 border-orange-200 dark:border-orange-500/40">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm font-medium text-gray-800 dark:text-gray-200 truncate">
            <span className="w-2 h-2 rounded-full bg-orange-400 shrink-0" />
            <span className="truncate">Fumigación general sábado 10:00 AM</span>
          </div>
          <span className="px-2.5 py-0.5 rounded-full bg-orange-50 dark:bg-orange-500 text-orange-600 dark:text-black text-xs font-semibold shrink-0">
            Quiz
          </span>
        </div>

        <div className="flex items-center justify-between px-4 py-2.5 rounded-full bg-white dark:bg-[#1A1D21] border-2 border-amber-200 dark:border-amber-500/40">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm font-medium text-gray-800 dark:text-gray-200 truncate">
            <span className="w-2 h-2 rounded-full bg-amber-400 shrink-0" />
            <span className="truncate">
              Asamblea ordinaria · Jue 15 ene 19:00
            </span>
          </div>
          <ChevronRightIcon className="w-4 h-4 text-gray-400 shrink-0" />
        </div>

        <div className="flex items-center justify-between px-4 py-2.5 rounded-full bg-white dark:bg-[#1A1D21] border-2 border-emerald-200 dark:border-emerald-500/40">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm text-gray-600 dark:text-gray-300 truncate">
            <span className="w-2 h-2 rounded-full bg-blue-500 shrink-0" />
            <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
            <span className="truncate">
              Paquete Amazon en caseta · Gimnasio cerrado 14-16 h
            </span>
          </div>
          <button className="text-xs font-semibold text-teal-600 dark:text-teal-400 shrink-0 ml-2">
            Ver 5
          </button>
        </div>
      </div>

      <section className="pt-2">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-bold text-gray-900 dark:text-white text-base">
            Mis pendientes
          </h2>
          <button className="text-xs font-semibold text-sky-600 dark:text-sky-400 hover:underline">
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
      <div className="rounded-2xl bg-white dark:bg-[#1A1D21] border-2 border-lime-300/70 dark:border-lime-500/40 p-5 shadow-sm">
        <div className="flex flex-wrap gap-2 items-start justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-gray-600 dark:text-gray-400">
              <div className="p-1.5 rounded-lg bg-lime-50 dark:bg-lime-500/15 text-lime-600 dark:text-lime-400">
                <WalletIcon className="w-4 h-4" />
              </div>
              <span>Mi saldo · A pagar</span>
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="text-3xl font-extrabold text-gray-900 dark:text-white">
                $1,850
              </span>
              <span className="text-xs font-medium text-gray-500 dark:text-gray-400">
                MXN
              </span>
            </div>
          </div>
          <button className="px-5 py-2.5 rounded-xl bg-[#84CC16] hover:bg-[#73b312] text-white font-semibold text-sm shadow-sm transition-colors">
            Pagar
          </button>
        </div>
        <div className="flex flex-wrap gap-2 items-center justify-between mt-4 pt-3 border-t border-gray-100 dark:border-gray-800">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-500 text-blue-600 dark:text-black text-xs font-medium">
            <CalendarIcon className="w-3.5 h-3.5" />
            Fecha límite: 25 dic
          </span>
          <span className="text-xs text-gray-500 dark:text-gray-400">
            Pago total
          </span>
        </div>
      </div>

      <section>
        <h2 className="font-bold text-gray-900 dark:text-white text-base mb-3">
          Accesos rápidos
        </h2>
        <div className="grid grid-cols-2 gap-3">
          {accesosRapidos.map((item) => (
            <QuickAccessCard key={item.label} {...item} />
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-bold text-gray-900 dark:text-white text-base mb-3">
          Próximo en el edificio
        </h2>
        <NextEventCard />
      </section>
    </div>
  );
}

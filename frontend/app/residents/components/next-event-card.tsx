import { MegaphoneIcon } from "~/shared/components/icons";

export function NextEventCard() {
  return (
    <div className="rounded-2xl bg-white dark:bg-[#1A1D21] border-2 border-teal-100 dark:border-teal-900/50 p-4 shadow-sm">
      <div className="flex items-start gap-3 mb-4">
        <div className="w-10 h-10 rounded-xl bg-teal-50 dark:bg-teal-500/15 flex items-center justify-center text-teal-600 dark:text-teal-400 shrink-0">
          <MegaphoneIcon className="w-5 h-5" />
        </div>
        <div>
          <h3 className="text-sm font-bold text-gray-900 dark:text-white">
            Asamblea ordinaria · Jue 15 ene 19:00
          </h3>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
            Salón de eventos
          </p>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2.5">
        <button className="p-2 rounded-xl bg-[#84CC16] hover:bg-[#73b312] text-white text-xs font-semibold transition-colors">
          Ver convocatoria
        </button>
        <button className="p-2 rounded-xl bg-gray-100 dark:bg-[#23272E] hover:bg-gray-200 dark:hover:bg-gray-700 text-gray-800 dark:text-gray-200 text-xs font-semibold transition-colors">
          Agregar al calendario
        </button>
      </div>
    </div>
  );
}

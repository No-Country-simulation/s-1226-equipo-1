import { Megaphone } from "lucide-react";
import { Button } from "~/shared/components/button";

export function NextEventCard() {
  return (
    <div className="rounded-2xl bg-card border-2 border-agua/30 p-4 shadow-sm">
      <div className="flex items-start gap-3 mb-4">
        <div className="w-10 h-10 rounded-xl bg-agua-soft flex items-center justify-center text-agua shrink-0">
          <Megaphone className="w-5 h-5" />
        </div>
        <div>
          <h3 className="text-sm font-bold text-foreground">
            Asamblea ordinaria · Jue 15 ene 19:00
          </h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Salón de eventos
          </p>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2.5">
        <Button size="sm" className="w-full font-semibold">
          Ver convocatoria
        </Button>
        <Button
          variant="secondary"
          size="sm"
          className="w-full font-semibold"
        >
          Agregar al calendario
        </Button>
      </div>
    </div>
  );
}

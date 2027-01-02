import {
  Calendar,
  FileText,
  QrCode,
  Wallet,
  type LucideIcon,
} from "lucide-react";

export type Accent = "cielo" | "aurora" | "agua" | "pasto";
export type TaskIcon = "qr" | "file" | "calendar" | "wallet";
export type NoticeTone = "orange" | "yellow" | "green";
export type NoticeDot = "orange" | "yellow" | "green" | "blue";

export const taskIcons: Record<TaskIcon, LucideIcon> = {
  qr: QrCode,
  file: FileText,
  calendar: Calendar,
  wallet: Wallet,
};

export const accentStyles: Record<
  Accent,
  { iconClassName: string; className: string; iconTextClassName: string }
> = {
  cielo: {
    iconClassName: "bg-cielo-soft",
    className: "border-cielo/30",
    iconTextClassName: "text-cielo",
  },
  aurora: {
    iconClassName: "bg-aurora-soft",
    className: "border-aurora/30",
    iconTextClassName: "text-aurora",
  },
  agua: {
    iconClassName: "bg-agua-soft",
    className: "border-agua/30",
    iconTextClassName: "text-agua",
  },
  pasto: {
    iconClassName: "bg-pasto-soft",
    className: "border-pasto/30",
    iconTextClassName: "text-pasto",
  },
};

export const noticeToneStyles: Record<
  NoticeTone,
  { className: string; badgeClassName: string }
> = {
  orange: {
    className: "border-semaforo-orange/40",
    badgeClassName: "bg-semaforo-orange-bg text-semaforo-orange-text",
  },
  yellow: {
    className: "border-semaforo-yellow/40",
    badgeClassName: "bg-semaforo-yellow-bg text-semaforo-yellow-text",
  },
  green: {
    className: "border-semaforo-green/40",
    badgeClassName: "bg-semaforo-green-bg text-semaforo-green-text",
  },
};

export const noticeDotClassNames: Record<NoticeDot, string> = {
  orange: "bg-semaforo-orange",
  yellow: "bg-semaforo-yellow",
  green: "bg-semaforo-green",
  blue: "bg-semaforo-blue",
};

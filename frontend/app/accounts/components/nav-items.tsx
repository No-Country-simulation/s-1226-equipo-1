import { FileText, Home, Menu, QrCode } from "lucide-react";

export const navItems = [
  {
    to: "/dashboard/resident",
    end: true,
    mobileLabel: "Inicio",
    desktopLabel: "Inicio",
    icon: <Home className="w-5 h-5" />,
  },
  {
    to: "/dashboard/resident/visitas",
    end: false,
    mobileLabel: "Visitas",
    desktopLabel: "Visitas y paquetes",
    icon: <QrCode className="w-5 h-5" />,
  },
  {
    to: "/dashboard/resident/reportes",
    end: false,
    mobileLabel: "Reportes",
    desktopLabel: "Reportes",
    icon: <FileText className="w-5 h-5" />,
  },
  {
    to: "/dashboard/resident/mas",
    end: false,
    mobileLabel: "Más",
    desktopLabel: "Más módulos",
    icon: <Menu className="w-5 h-5" />,
  },
] as const;

export type NavItem = (typeof navItems)[number];

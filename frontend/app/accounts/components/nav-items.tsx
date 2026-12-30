import { FileText, Home, Menu, QrCode } from "lucide-react";

export const navItems = [
  {
    to: "/residents/dashboard",
    end: true,
    mobileLabel: "Inicio",
    desktopLabel: "Inicio",
    icon: <Home className="w-5 h-5" />,
  },
  {
    to: "/residents/dashboard/visitas",
    end: false,
    mobileLabel: "Visitas",
    desktopLabel: "Visitas y paquetes",
    icon: <QrCode className="w-5 h-5" />,
  },
  {
    to: "/residents/dashboard/reportes",
    end: false,
    mobileLabel: "Reportes",
    desktopLabel: "Reportes",
    icon: <FileText className="w-5 h-5" />,
  },
  {
    to: "/residents/dashboard/mas",
    end: false,
    mobileLabel: "Más",
    desktopLabel: "Más módulos",
    icon: <Menu className="w-5 h-5" />,
  },
] as const;

export type NavItem = (typeof navItems)[number];

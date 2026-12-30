import {
  HomeIcon,
  MenuIcon,
  QrIcon,
  ReportIcon,
} from "~/shared/components/icons";

export const navItems = [
  {
    to: "/residents/dashboard",
    end: true,
    mobileLabel: "Inicio",
    desktopLabel: "Inicio",
    icon: <HomeIcon className="w-5 h-5" />,
  },
  {
    to: "/residents/dashboard/visitas",
    end: false,
    mobileLabel: "Visitas",
    desktopLabel: "Visitas y paquetes",
    icon: <QrIcon className="w-5 h-5" />,
  },
  {
    to: "/residents/dashboard/reportes",
    end: false,
    mobileLabel: "Reportes",
    desktopLabel: "Reportes",
    icon: <ReportIcon className="w-5 h-5" />,
  },
  {
    to: "/residents/dashboard/mas",
    end: false,
    mobileLabel: "Más",
    desktopLabel: "Más módulos",
    icon: <MenuIcon className="w-5 h-5" />,
  },
] as const;

export type NavItem = (typeof navItems)[number];

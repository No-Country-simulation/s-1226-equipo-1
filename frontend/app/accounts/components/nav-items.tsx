import {
  Building2,
  ClipboardList,
  DoorOpen,
  Home,
  Package,
  Settings,
  Users,
  Wrench,
} from "lucide-react";
import type { ReactNode } from "react";

export type AppRole = "admin" | "security" | "resident" | "maintenance" | "unknown";

export type NavItem = {
  to: string;
  end: boolean;
  mobileLabel: string;
  desktopLabel: string;
  icon: ReactNode;
};

const dashboard: NavItem = {
  to: "/residents/dashboard",
  end: true,
  mobileLabel: "Inicio",
  desktopLabel: "Panel",
  icon: <Home className="h-5 w-5" />,
};

const itemsByRole: Record<AppRole, NavItem[]> = {
  admin: [
    dashboard,
    { to: "/admin/buildings", end: false, mobileLabel: "Edificios", desktopLabel: "Edificios", icon: <Building2 className="h-5 w-5" /> },
    { to: "/admin/units", end: false, mobileLabel: "Unidades", desktopLabel: "Unidades", icon: <ClipboardList className="h-5 w-5" /> },
    { to: "/admin/users", end: false, mobileLabel: "Usuarios", desktopLabel: "Usuarios e invitaciones", icon: <Users className="h-5 w-5" /> },
    { to: "/admin/access-requests", end: false, mobileLabel: "Solicitudes", desktopLabel: "Solicitudes de acceso", icon: <ClipboardList className="h-5 w-5" /> },
    { to: "/admin/access", end: false, mobileLabel: "Accesos", desktopLabel: "Visitantes y accesos", icon: <DoorOpen className="h-5 w-5" /> },
    { to: "/admin/packages", end: false, mobileLabel: "Paquetes", desktopLabel: "Paquetes", icon: <Package className="h-5 w-5" /> },
    { to: "/admin/events", end: false, mobileLabel: "Áreas", desktopLabel: "Áreas comunes y mudanzas", icon: <Settings className="h-5 w-5" /> },
    { to: "/admin/maintenance", end: false, mobileLabel: "Tareas", desktopLabel: "Mantenimiento e incidencias", icon: <Wrench className="h-5 w-5" /> },
  ],
  security: [
    dashboard,
    { to: "/admin/access", end: false, mobileLabel: "Accesos", desktopLabel: "Visitantes y accesos", icon: <DoorOpen className="h-5 w-5" /> },
    { to: "/admin/packages", end: false, mobileLabel: "Paquetes", desktopLabel: "Paquetes", icon: <Package className="h-5 w-5" /> },
    { to: "/admin/events", end: false, mobileLabel: "Áreas", desktopLabel: "Eventos", icon: <Settings className="h-5 w-5" /> },
    { to: "/admin/maintenance", end: false, mobileLabel: "Tareas", desktopLabel: "Incidencias", icon: <Wrench className="h-5 w-5" /> },
  ],
  resident: [
    dashboard,
    { to: "/admin/packages", end: false, mobileLabel: "Paquetes", desktopLabel: "Mis paquetes", icon: <Package className="h-5 w-5" /> },
    { to: "/admin/events", end: false, mobileLabel: "Áreas", desktopLabel: "Áreas comunes y mudanzas", icon: <Settings className="h-5 w-5" /> },
    { to: "/admin/maintenance", end: false, mobileLabel: "Incidencias", desktopLabel: "Mis incidencias", icon: <Wrench className="h-5 w-5" /> },
  ],
  maintenance: [
    dashboard,
    { to: "/admin/maintenance", end: false, mobileLabel: "Tareas", desktopLabel: "Incidencias asignadas", icon: <Wrench className="h-5 w-5" /> },
  ],
  unknown: [dashboard],
};

export function navItemsForRole(role: AppRole): NavItem[] {
  return itemsByRole[role];
}

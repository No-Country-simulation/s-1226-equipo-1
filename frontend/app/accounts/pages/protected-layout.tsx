import { Outlet } from "react-router";
import { authMiddleware } from "~/sessions.server";
import { Header } from "~/accounts/components/header";
import { SidebarMenu } from "~/accounts/components/sidebar-menu";
import type { Route } from "./+types/protected-layout";

export const middleware: Route.MiddlewareFunction[] = [authMiddleware];

export function loader() {
  return null;
}

export default function ProtectedLayout() {
  const handleSos = () => {
    alert("Activando alerta SOS...");
  };

  return (
    <div className="min-h-screen bg-[#F3F5F7] dark:bg-[#0E1013] text-gray-900 dark:text-gray-100">
      <SidebarMenu onSosClick={handleSos} />

      <div className="lg:pl-64 pb-30 lg:pb-8 flex flex-col min-h-screen">
        <Header
          firstName="Mariana"
          label="Residencial Los Álamos · Torre A · Depto 402"
        />
        <main className="flex-1 px-4 sm:px-6 lg:px-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

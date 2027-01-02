import { Outlet } from "react-router";
import { Header } from "~/accounts/components/header";
import { SidebarMenu } from "~/accounts/components/sidebar-menu";

export default function ResidentLayout() {
  const handleSos = () => {
    alert("Activando alerta SOS...");
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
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

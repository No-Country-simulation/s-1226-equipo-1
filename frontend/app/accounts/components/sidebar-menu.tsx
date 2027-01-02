import { DesktopMenu } from "./desktop-menu";
import { MobileMenu } from "./mobile-menu";
import type { AppRole } from "./nav-items";

export function SidebarMenu({ role, label }: { role: AppRole; label: string }) {
  return (
    <>
      <DesktopMenu role={role} label={label} />
      <MobileMenu role={role} />
    </>
  );
}

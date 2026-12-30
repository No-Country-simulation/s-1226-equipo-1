import type { ComponentProps } from "react";
import { DesktopMenu } from "./desktop-menu";
import { MobileMenu } from "./mobile-menu";

type SidebarMenuProps = ComponentProps<"aside"> & {
  onSosClick: () => void;
};

export function SidebarMenu({ onSosClick, ...rest }: SidebarMenuProps) {
  return (
    <>
      <DesktopMenu onSosClick={onSosClick} {...rest} />
      <MobileMenu onSosClick={onSosClick} />
    </>
  );
}

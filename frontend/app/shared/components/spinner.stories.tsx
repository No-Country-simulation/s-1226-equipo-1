import preview from "../../../.storybook/preview";

import { Spinner } from "./spinner";

const meta = preview.meta({
  component: Spinner,
  parameters: {
    layout: "centered",
  },
  tags: ["autodocs"],
  args: {
    size: "md",
    label: "Cargando",
  },
  argTypes: {
    size: {
      control: "select",
      options: ["sm", "md", "lg"],
    },
  },
  play: async ({ canvas }) => {
    await canvas.findByRole("status", { name: "Cargando" });
  },
});

export const Small = meta.story({
  args: {
    size: "sm",
  },
});

export const Medium = meta.story({});

export const Large = meta.story({
  args: {
    size: "lg",
  },
});

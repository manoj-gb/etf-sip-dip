import type { Meta, StoryObj } from "@storybook/react-vite";
import { useState } from "react";
import {
  buildDefaultConfigValues,
  CONFIG_SCHEMA_FIXTURE,
  ConfigGroupForm,
  type ConfigValue,
} from "./index";

const meta: Meta = {
  title: "Design System/Domain/ConfigField",
};

export default meta;
type Story = StoryObj;

function SchemaFormDemo() {
  const sipGroup = CONFIG_SCHEMA_FIXTURE[0]!;
  const [values, setValues] = useState<Record<string, ConfigValue>>(() => ({
    ...buildDefaultConfigValues([sipGroup]),
    "sip.max_carry_days": 7,
  }));

  return (
    <div className="max-w-3xl">
      <ConfigGroupForm
        group={sipGroup}
        values={values}
        onChange={(key, next) => setValues((prev) => ({ ...prev, [key]: next }))}
      />
    </div>
  );
}

export const SipSchemaGroup: Story = {
  render: () => <SchemaFormDemo />,
};

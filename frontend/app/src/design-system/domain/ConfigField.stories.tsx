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
  const dipGroup = CONFIG_SCHEMA_FIXTURE.find((group) => group.id === "dip_rules")!;
  const [values, setValues] = useState<Record<string, ConfigValue>>(() => ({
    ...buildDefaultConfigValues([dipGroup]),
    "dip_rules.force_deploy_last_n_days": 7,
  }));

  return (
    <div className="max-w-3xl">
      <ConfigGroupForm
        group={dipGroup}
        values={values}
        onChange={(key, next) => setValues((prev) => ({ ...prev, [key]: next }))}
      />
    </div>
  );
}

export const SipSchemaGroup: Story = {
  render: () => <SchemaFormDemo />,
};

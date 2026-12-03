import { useEffect, useState } from 'react';
import type { ReadSwitchStatusPort, SwitchStatusOutboundDTO } from '@/application/public/dashboard';
import { dashboardMessages } from '../dashboard.messages';

/** SwitchesLine shows where the service is and which of its internal groups exist, in one line. */
export function SwitchesLine({ switches }: Readonly<{ switches: ReadSwitchStatusPort }>) {
  const [status, setStatus] = useState<SwitchStatusOutboundDTO | undefined | null>(undefined);

  useEffect(() => {
    let current = true;
    void switches.execute().then((answer) => {
      if (current) setStatus(answer.ok ? answer.value : null);
    });
    return () => {
      current = false;
    };
  }, [switches]);

  if (status === undefined) return null;
  if (status === null || !status.healthy) {
    return <p className="text-xs text-muted-foreground">{dashboardMessages.serviceDown}</p>;
  }
  const groups = status.groups.map((entry) => `${dashboardMessages.groupLabels[entry.group]} ${entry.on ? '✔' : '✖'}`).join(' ');
  return <p className="text-xs text-muted-foreground">{dashboardMessages.switchesLine(status.agentBaseUrl, groups)}</p>;
}

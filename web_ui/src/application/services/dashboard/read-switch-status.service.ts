import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import type { SwitchStatusOutboundDTO } from '../../dtos/dashboard/switch-status.outbound';
import { ErrReadSwitchesFailed } from '../../errors/dashboard';
import type { ReadSwitchStatusPort } from '../../ports/inbound/dashboard/read-switch-status.port';
import type { DashboardGatewayPort } from '../../ports/outbound/dashboard/dashboard-gateway.port';

// =============================================================================
// READ SWITCH STATUS SERVICE
// =============================================================================

/** ReadSwitchStatusService asks which internal groups of the service exist, so each menu can say "unavailable: switch X is off" instead of breaking. */
export class ReadSwitchStatusService implements ReadSwitchStatusPort {
  constructor(private readonly gateway: DashboardGatewayPort) {}

  async execute(): Promise<Result<SwitchStatusOutboundDTO, AppError>> {
    const status = await this.gateway.readSwitches();
    if (!status.ok) return err(joinErrors(ErrReadSwitchesFailed, status.error));
    return status;
  }
}

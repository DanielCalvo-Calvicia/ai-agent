import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { ErrViewNameInvalid } from '../../../domain/dashboard/errors';
import { VIEWS_WITH_ENTRIES, type ViewNameValue } from '../../../domain/dashboard/rules';
import { newViewName } from '../../../domain/dashboard/value-objects/view-name';
import type { ReadViewInboundDTO } from '../../dtos/dashboard/read-view.inbound';
import type { ViewOutboundDTO } from '../../dtos/dashboard/view.outbound';
import { ErrReadViewFailed } from '../../errors/dashboard';
import type { ReadViewPort } from '../../ports/inbound/dashboard/read-view.port';
import type { DashboardGatewayPort } from '../../ports/outbound/dashboard/dashboard-gateway.port';

// =============================================================================
// READ VIEW SERVICE
// =============================================================================

/** ReadViewService reads one view of the service: one use case over the closed list of view names, so no other path can be asked for. */
export class ReadViewService implements ReadViewPort {
  constructor(private readonly gateway: DashboardGatewayPort) {}

  async execute(input: ReadViewInboundDTO): Promise<Result<ViewOutboundDTO, AppError>> {
    const view = newViewName(input.view);
    if (!view.ok) return err(view.error);
    const entry = input.name === undefined || input.name.length === 0 ? undefined : input.name;
    if (entry !== undefined) {
      const hasEntries = (VIEWS_WITH_ENTRIES as readonly ViewNameValue[]).includes(view.value);
      if (!hasEntries || !/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(entry) || entry.length > 128) return err(ErrViewNameInvalid);
    }
    const read = await this.gateway.readView(view.value, entry);
    if (!read.ok) return err(joinErrors(ErrReadViewFailed, read.error));
    return read;
  }
}

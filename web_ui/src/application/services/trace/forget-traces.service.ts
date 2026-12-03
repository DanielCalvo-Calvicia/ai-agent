import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { newTraceId } from '../../../domain/trace/value-objects/trace-id';
import type { ForgetTracesInboundDTO } from '../../dtos/trace/forget-traces.inbound';
import type { ForgetTracesOutboundDTO } from '../../dtos/trace/forget-traces.outbound';
import { ErrForgetTracesFailed } from '../../errors/trace';
import type { ForgetTracesPort } from '../../ports/inbound/trace/forget-traces.port';
import type { TraceGatewayPort } from '../../ports/outbound/trace/trace-gateway.port';

// =============================================================================
// FORGET TRACES SERVICE
// =============================================================================

/** ForgetTracesService makes the service forget one trace, or all of them. */
export class ForgetTracesService implements ForgetTracesPort {
  constructor(private readonly gateway: TraceGatewayPort) {}

  async execute(input: ForgetTracesInboundDTO): Promise<Result<ForgetTracesOutboundDTO, AppError>> {
    let traceId: string | undefined;
    if (input.traceId !== undefined) {
      const checked = newTraceId(input.traceId);
      if (!checked.ok) return err(checked.error);
      traceId = checked.value;
    }
    const forgotten = await this.gateway.forgetTraces(traceId);
    if (!forgotten.ok) return err(joinErrors(ErrForgetTracesFailed, forgotten.error));
    return forgotten;
  }
}

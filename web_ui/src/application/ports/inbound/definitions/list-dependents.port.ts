import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { DependentsOutboundDTO } from '../../../dtos/definitions/dependents.outbound';
import type { ListDependentsInboundDTO } from '../../../dtos/definitions/list-dependents.inbound';

// =============================================================================
// LIST DEPENDENTS PORT
// =============================================================================

/** ListDependentsPort lists the definitions that use another one. */
export interface ListDependentsPort {
  execute(input: ListDependentsInboundDTO): Promise<Result<DependentsOutboundDTO, AppError>>;
}

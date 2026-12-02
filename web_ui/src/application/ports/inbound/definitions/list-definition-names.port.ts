import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { ListDefinitionNamesInboundDTO } from '../../../dtos/definitions/list-definition-names.inbound';
import type { NameListOutboundDTO } from '../../../dtos/definitions/name-list.outbound';

// =============================================================================
// LIST DEFINITION NAMES PORT
// =============================================================================

/** ListDefinitionNamesPort lists the names of one kind of definition. */
export interface ListDefinitionNamesPort {
  execute(input: ListDefinitionNamesInboundDTO): Promise<Result<NameListOutboundDTO, AppError>>;
}

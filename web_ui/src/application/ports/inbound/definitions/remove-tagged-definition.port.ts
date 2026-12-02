import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { RemoveTaggedDefinitionInboundDTO } from '../../../dtos/definitions/remove-tagged-definition.inbound';
import type { RemovedDefinitionOutboundDTO } from '../../../dtos/definitions/removed-definition.outbound';

// =============================================================================
// REMOVE TAGGED DEFINITION PORT
// =============================================================================

/** RemoveTaggedDefinitionPort removes a version that was made on the page; an original can never be removed from it. */
export interface RemoveTaggedDefinitionPort {
  execute(input: RemoveTaggedDefinitionInboundDTO): Promise<Result<RemovedDefinitionOutboundDTO, AppError>>;
}

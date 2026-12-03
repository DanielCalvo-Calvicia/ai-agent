import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { CreateTaggedDefinitionInboundDTO } from '../../../dtos/definitions/create-tagged-definition.inbound';
import type { CreateTaggedDefinitionOutboundDTO } from '../../../dtos/definitions/create-tagged-definition.outbound';

// =============================================================================
// CREATE TAGGED DEFINITION PORT
// =============================================================================

/** CreateTaggedDefinitionPort makes a new tagged version of a definition (and, if asked, of what uses it): it never overwrites. */
export interface CreateTaggedDefinitionPort {
  execute(input: CreateTaggedDefinitionInboundDTO): Promise<Result<CreateTaggedDefinitionOutboundDTO, AppError>>;
}

import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { DefinitionOutboundDTO } from '../../../dtos/definitions/definition.outbound';
import type { ReadDefinitionInboundDTO } from '../../../dtos/definitions/read-definition.inbound';

// =============================================================================
// READ DEFINITION PORT
// =============================================================================

/** ReadDefinitionPort reads a definition as the service stores it. */
export interface ReadDefinitionPort {
  execute(input: ReadDefinitionInboundDTO): Promise<Result<DefinitionOutboundDTO, AppError>>;
}

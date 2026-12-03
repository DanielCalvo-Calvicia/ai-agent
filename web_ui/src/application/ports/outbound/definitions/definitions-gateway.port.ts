import type { AppError } from '../../../../domain/base/app-error';
import type { JsonValue } from '../../../../domain/base/json-value';
import type { Result } from '../../../../domain/base/result';
import type { CreatedDefinitionOutboundDTO } from '../../../dtos/definitions/created-definition.outbound';
import type { DefinitionOutboundDTO } from '../../../dtos/definitions/definition.outbound';
import type { DependentsOutboundDTO } from '../../../dtos/definitions/dependents.outbound';
import type { NameListOutboundDTO } from '../../../dtos/definitions/name-list.outbound';
import type { RemovedDefinitionOutboundDTO } from '../../../dtos/definitions/removed-definition.outbound';

// =============================================================================
// DEFINITIONS GATEWAY PORT
// =============================================================================

/**
 * DefinitionsGatewayPort calls the admin routes of the service. A create is always create-only (`If-None-Match: *`):
 * a name that exists answers ErrDefinitionExists and nothing is written. A 404 of the route group is ErrSwitchOff.
 */
export interface DefinitionsGatewayPort {
  readDefinition(kind: string, name: string): Promise<Result<DefinitionOutboundDTO, AppError>>;
  listNames(kind: string): Promise<Result<NameListOutboundDTO, AppError>>;
  listDependents(kind: string, name: string): Promise<Result<DependentsOutboundDTO, AppError>>;
  createDefinition(kind: string, name: string, content: JsonValue): Promise<Result<CreatedDefinitionOutboundDTO, AppError>>;
  removeDefinition(kind: string, name: string): Promise<Result<RemovedDefinitionOutboundDTO, AppError>>;
}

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
 * DefinitionsGatewayPort calls the admin routes of the service. A definition lives in a pack (`/admin/definitions/{pack}/{kind}/...`); a `price_list` has none (`/admin/prices`) and its pack is ignored. A create is always create-only (`If-None-Match: *`):
 * a name that exists answers ErrDefinitionExists and nothing is written. A 404 of the route group is ErrSwitchOff.
 */
export interface DefinitionsGatewayPort {
  readDefinition(pack: string, kind: string, name: string): Promise<Result<DefinitionOutboundDTO, AppError>>;
  listNames(pack: string, kind: string): Promise<Result<NameListOutboundDTO, AppError>>;
  listDependents(pack: string, kind: string, name: string): Promise<Result<DependentsOutboundDTO, AppError>>;
  createDefinition(pack: string, kind: string, name: string, content: JsonValue): Promise<Result<CreatedDefinitionOutboundDTO, AppError>>;
  removeDefinition(pack: string, kind: string, name: string): Promise<Result<RemovedDefinitionOutboundDTO, AppError>>;
}

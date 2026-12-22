// =============================================================================
// DEFINITIONS MODULE PUBLIC SURFACE
// =============================================================================
// The only path other modules, adapters, the composition roots and entry points may import from.
// Reading definitions and making new tagged versions of them (never overwriting).

// Domain
export { ErrDefinitionKindInvalid, ErrDefinitionNameInvalid, ErrDefinitionPackInvalid, ErrTagInvalid } from '../../domain/definitions/errors';
export { DEFINITION_KINDS, EDITABLE_KINDS, type DefinitionKindValue } from '../../domain/definitions/rules';
export { type Tag, newTag } from '../../domain/definitions/value-objects/tag';
export { type DefinitionKind, isEditableKind, newDefinitionKind } from '../../domain/definitions/value-objects/definition-kind';
export { type DefinitionPack, isPacklessKind, newDefinitionPack, newPackFor } from '../../domain/definitions/value-objects/definition-pack';
export { type DefinitionName, newDefinitionName } from '../../domain/definitions/value-objects/definition-name';
export { isTaggedName, taggedName } from '../../domain/definitions/operations/tagged-name';
export { type ChainEntry, orderChain } from '../../domain/definitions/operations/order-chain';
export { proposeTag } from '../../domain/definitions/operations/propose-tag';
export { definitionFile } from '../../domain/definitions/operations/definition-file';
export { type Renames, rewriteReferences } from '../../domain/definitions/operations/rewrite-references';

// Application: errors
export {
  ErrReadDefinitionFailed,
  ErrListDependentsFailed,
  ErrKindReadOnly,
  ErrCreateFailed,
  ErrChainRolledBack,
  ErrNotTagged,
  ErrRemoveFailed,
} from '../errors/definitions';

// Application: DTOs
export type { CreateTaggedDefinitionInboundDTO } from '../dtos/definitions/create-tagged-definition.inbound';
export type { ListDefinitionNamesInboundDTO } from '../dtos/definitions/list-definition-names.inbound';
export type { ListDependentsInboundDTO } from '../dtos/definitions/list-dependents.inbound';
export type { ReadDefinitionInboundDTO } from '../dtos/definitions/read-definition.inbound';
export type { RemoveTaggedDefinitionInboundDTO } from '../dtos/definitions/remove-tagged-definition.inbound';
export type { ChainFailureOutboundDTO } from '../dtos/definitions/chain-failure.outbound';
export type { CreateTaggedDefinitionOutboundDTO } from '../dtos/definitions/create-tagged-definition.outbound';
export type { CreatedDefinitionOutboundDTO } from '../dtos/definitions/created-definition.outbound';
export type { DefinitionOutboundDTO } from '../dtos/definitions/definition.outbound';
export type { DefinitionFormStateOutboundDTO } from '../dtos/definitions/definition-form-state.outbound';
export type { DependentsOutboundDTO } from '../dtos/definitions/dependents.outbound';
export type { NameListOutboundDTO } from '../dtos/definitions/name-list.outbound';
export type { RemovedDefinitionOutboundDTO } from '../dtos/definitions/removed-definition.outbound';

// Application: ports
export type { CreateTaggedDefinitionPort } from '../ports/inbound/definitions/create-tagged-definition.port';
export type { DefinitionFormScreenPort } from '../ports/inbound/definitions/definition-form-screen.port';
export type { ListDefinitionNamesPort } from '../ports/inbound/definitions/list-definition-names.port';
export type { ListDependentsPort } from '../ports/inbound/definitions/list-dependents.port';
export type { ReadDefinitionPort } from '../ports/inbound/definitions/read-definition.port';
export type { RemoveTaggedDefinitionPort } from '../ports/inbound/definitions/remove-tagged-definition.port';
export type { DefinitionsGatewayPort } from '../ports/outbound/definitions/definitions-gateway.port';

// Application: services (the composition roots build them)
export { CreateTaggedDefinitionService } from '../services/definitions/create-tagged-definition.service';
export { DefinitionFormScreenService } from '../services/definitions/definition-form-screen.service';
export { ListDefinitionNamesService } from '../services/definitions/list-definition-names.service';
export { ListDependentsService } from '../services/definitions/list-dependents.service';
export { ReadDefinitionService } from '../services/definitions/read-definition.service';
export { RemoveTaggedDefinitionService } from '../services/definitions/remove-tagged-definition.service';

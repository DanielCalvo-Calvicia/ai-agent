import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { isTaggedName } from '../../../domain/definitions/operations/tagged-name';
import { isEditableKind, newDefinitionKind } from '../../../domain/definitions/value-objects/definition-kind';
import { newPackFor } from '../../../domain/definitions/value-objects/definition-pack';
import { newDefinitionName } from '../../../domain/definitions/value-objects/definition-name';
import type { RemoveTaggedDefinitionInboundDTO } from '../../dtos/definitions/remove-tagged-definition.inbound';
import type { RemovedDefinitionOutboundDTO } from '../../dtos/definitions/removed-definition.outbound';
import { ErrKindReadOnly, ErrNotTagged, ErrRemoveFailed } from '../../errors/definitions';
import type { RemoveTaggedDefinitionPort } from '../../ports/inbound/definitions/remove-tagged-definition.port';
import type { DefinitionsGatewayPort } from '../../ports/outbound/definitions/definitions-gateway.port';

// =============================================================================
// REMOVE TAGGED DEFINITION SERVICE
// =============================================================================

/**
 * RemoveTaggedDefinitionService removes a version made on the page. It refuses a name without a tag before any call
 * (so an original can never be removed from the page); the service still refuses a removal something uses.
 */
export class RemoveTaggedDefinitionService implements RemoveTaggedDefinitionPort {
  constructor(private readonly gateway: DefinitionsGatewayPort) {}

  async execute(input: RemoveTaggedDefinitionInboundDTO): Promise<Result<RemovedDefinitionOutboundDTO, AppError>> {
    const kind = newDefinitionKind(input.kind);
    if (!kind.ok) return err(kind.error);
    if (!isEditableKind(kind.value)) return err(ErrKindReadOnly);
    const name = newDefinitionName(kind.value, input.name);
    if (!name.ok) return err(name.error);
    if (!isTaggedName(kind.value, name.value)) return err(ErrNotTagged);
    const pack = newPackFor(kind.value, input.pack);
    if (!pack.ok) return err(pack.error);
    const removed = await this.gateway.removeDefinition(pack.value, kind.value, name.value);
    if (!removed.ok) return err(joinErrors(ErrRemoveFailed, removed.error));
    return removed;
  }
}

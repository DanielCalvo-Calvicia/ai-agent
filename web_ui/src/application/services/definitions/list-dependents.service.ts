import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { newDefinitionKind } from '../../../domain/definitions/value-objects/definition-kind';
import { newPackFor } from '../../../domain/definitions/value-objects/definition-pack';
import { newDefinitionName } from '../../../domain/definitions/value-objects/definition-name';
import type { DependentsOutboundDTO } from '../../dtos/definitions/dependents.outbound';
import type { ListDependentsInboundDTO } from '../../dtos/definitions/list-dependents.inbound';
import { ErrListDependentsFailed } from '../../errors/definitions';
import type { ListDependentsPort } from '../../ports/inbound/definitions/list-dependents.port';
import type { DefinitionsGatewayPort } from '../../ports/outbound/definitions/definitions-gateway.port';

// =============================================================================
// LIST DEPENDENTS SERVICE
// =============================================================================

/** ListDependentsService lists the definitions that use another one. */
export class ListDependentsService implements ListDependentsPort {
  constructor(private readonly gateway: DefinitionsGatewayPort) {}

  async execute(input: ListDependentsInboundDTO): Promise<Result<DependentsOutboundDTO, AppError>> {
    const kind = newDefinitionKind(input.kind);
    if (!kind.ok) return err(kind.error);
    const name = newDefinitionName(kind.value, input.name);
    if (!name.ok) return err(name.error);
    const pack = newPackFor(kind.value, input.pack);
    if (!pack.ok) return err(pack.error);
    const listed = await this.gateway.listDependents(pack.value, kind.value, name.value);
    if (!listed.ok) return err(joinErrors(ErrListDependentsFailed, listed.error));
    return listed;
  }
}

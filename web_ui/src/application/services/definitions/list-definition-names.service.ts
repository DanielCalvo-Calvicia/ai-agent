import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { newDefinitionKind } from '../../../domain/definitions/value-objects/definition-kind';
import { newPackFor } from '../../../domain/definitions/value-objects/definition-pack';
import type { ListDefinitionNamesInboundDTO } from '../../dtos/definitions/list-definition-names.inbound';
import type { NameListOutboundDTO } from '../../dtos/definitions/name-list.outbound';
import { ErrReadDefinitionFailed } from '../../errors/definitions';
import type { ListDefinitionNamesPort } from '../../ports/inbound/definitions/list-definition-names.port';
import type { DefinitionsGatewayPort } from '../../ports/outbound/definitions/definitions-gateway.port';

// =============================================================================
// LIST DEFINITION NAMES SERVICE
// =============================================================================

/** ListDefinitionNamesService lists the names of one kind of definition. */
export class ListDefinitionNamesService implements ListDefinitionNamesPort {
  constructor(private readonly gateway: DefinitionsGatewayPort) {}

  async execute(input: ListDefinitionNamesInboundDTO): Promise<Result<NameListOutboundDTO, AppError>> {
    const kind = newDefinitionKind(input.kind);
    if (!kind.ok) return err(kind.error);
    const pack = newPackFor(kind.value, input.pack);
    if (!pack.ok) return err(pack.error);
    const listed = await this.gateway.listNames(pack.value, kind.value);
    if (!listed.ok) return err(joinErrors(ErrReadDefinitionFailed, listed.error));
    return listed;
  }
}

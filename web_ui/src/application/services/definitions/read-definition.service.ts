import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { newDefinitionKind } from '../../../domain/definitions/value-objects/definition-kind';
import { newPackFor } from '../../../domain/definitions/value-objects/definition-pack';
import { newDefinitionName } from '../../../domain/definitions/value-objects/definition-name';
import type { DefinitionOutboundDTO } from '../../dtos/definitions/definition.outbound';
import type { ReadDefinitionInboundDTO } from '../../dtos/definitions/read-definition.inbound';
import { ErrReadDefinitionFailed } from '../../errors/definitions';
import type { ReadDefinitionPort } from '../../ports/inbound/definitions/read-definition.port';
import type { DefinitionsGatewayPort } from '../../ports/outbound/definitions/definitions-gateway.port';

// =============================================================================
// READ DEFINITION SERVICE
// =============================================================================

/** ReadDefinitionService reads a definition as the service stores it. */
export class ReadDefinitionService implements ReadDefinitionPort {
  constructor(private readonly gateway: DefinitionsGatewayPort) {}

  async execute(input: ReadDefinitionInboundDTO): Promise<Result<DefinitionOutboundDTO, AppError>> {
    const kind = newDefinitionKind(input.kind);
    if (!kind.ok) return err(kind.error);
    const name = newDefinitionName(kind.value, input.name);
    if (!name.ok) return err(name.error);
    const pack = newPackFor(kind.value, input.pack);
    if (!pack.ok) return err(pack.error);
    const read = await this.gateway.readDefinition(pack.value, kind.value, name.value);
    if (!read.ok) return err(joinErrors(ErrReadDefinitionFailed, read.error));
    return read;
  }
}

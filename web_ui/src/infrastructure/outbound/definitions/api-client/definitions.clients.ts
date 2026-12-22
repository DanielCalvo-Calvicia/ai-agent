import type { AppError } from '@/domain/base/app-error';
import type { Result } from '@/domain/base/result';
import {
  createTaggedResponseSchema,
  definitionPath,
  definitionResponseSchema,
  definitionsKindPath,
  dependentsPath,
  dependentsResponseSchema,
  nameListResponseSchema,
  removedResponseSchema,
} from '@/contracts/api/v1/definitions/definitions.contract';
import type {
  CreateTaggedDefinitionInboundDTO,
  CreateTaggedDefinitionOutboundDTO,
  CreateTaggedDefinitionPort,
  DefinitionOutboundDTO,
  DependentsOutboundDTO,
  ListDefinitionNamesInboundDTO,
  ListDefinitionNamesPort,
  ListDependentsInboundDTO,
  ListDependentsPort,
  NameListOutboundDTO,
  ReadDefinitionInboundDTO,
  ReadDefinitionPort,
  RemoveTaggedDefinitionInboundDTO,
  RemoveTaggedDefinitionPort,
  RemovedDefinitionOutboundDTO,
} from '@/application/public/definitions';
import { callApi } from '../../_shared/http-client/call-api';
import type { HttpTransport } from '../../_shared/http-client/http-transport';

// =============================================================================
// DEFINITIONS API CLIENTS
// =============================================================================

/** ReadDefinitionHttpClient implements ReadDefinitionPort over this project's server. */
export class ReadDefinitionHttpClient implements ReadDefinitionPort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: ReadDefinitionInboundDTO): Promise<Result<DefinitionOutboundDTO, AppError>> {
    const answer = await callApi(this.transport, { method: 'GET', path: definitionPath(input.pack, input.kind, input.name), success: definitionResponseSchema });
    return answer.ok ? { ok: true, value: { pack: answer.value.pack, kind: answer.value.kind, name: answer.value.name, content: answer.value.content as DefinitionOutboundDTO['content'] } } : answer;
  }
}

/** ListDefinitionNamesHttpClient implements ListDefinitionNamesPort over this project's server. */
export class ListDefinitionNamesHttpClient implements ListDefinitionNamesPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(input: ListDefinitionNamesInboundDTO): Promise<Result<NameListOutboundDTO, AppError>> {
    return callApi(this.transport, { method: 'GET', path: definitionsKindPath(input.pack, input.kind), success: nameListResponseSchema });
  }
}

/** ListDependentsHttpClient implements ListDependentsPort over this project's server. */
export class ListDependentsHttpClient implements ListDependentsPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(input: ListDependentsInboundDTO): Promise<Result<DependentsOutboundDTO, AppError>> {
    return callApi(this.transport, { method: 'GET', path: dependentsPath(input.pack, input.kind, input.name), success: dependentsResponseSchema });
  }
}

/** CreateTaggedDefinitionHttpClient implements CreateTaggedDefinitionPort: the whole chain runs on the server, so it is one request. */
export class CreateTaggedDefinitionHttpClient implements CreateTaggedDefinitionPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(input: CreateTaggedDefinitionInboundDTO): Promise<Result<CreateTaggedDefinitionOutboundDTO, AppError>> {
    const { pack, kind, name, tag, withChain, content } = input;
    return callApi(this.transport, { method: 'POST', path: definitionsKindPath(pack, kind), body: { name, tag, withChain, ...(content === undefined ? {} : { content }) }, success: createTaggedResponseSchema });
  }
}

/** RemoveTaggedDefinitionHttpClient implements RemoveTaggedDefinitionPort over this project's server. */
export class RemoveTaggedDefinitionHttpClient implements RemoveTaggedDefinitionPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(input: RemoveTaggedDefinitionInboundDTO): Promise<Result<RemovedDefinitionOutboundDTO, AppError>> {
    return callApi(this.transport, { method: 'DELETE', path: definitionPath(input.pack, input.kind, input.name), success: removedResponseSchema });
  }
}

import { FetchTransport, MESSAGE_TIMEOUT_MS } from '@/infrastructure/outbound/_shared/http-client/http-transport';
import { ReadSwitchStatusHttpClient, PreviewPromptHttpClient, ReadViewHttpClient } from '@/infrastructure/outbound/dashboard/api-client/dashboard.clients';
import {
  CreateTaggedDefinitionHttpClient,
  ListDefinitionNamesHttpClient,
  ListDependentsHttpClient,
  ReadDefinitionHttpClient,
  RemoveTaggedDefinitionHttpClient,
} from '@/infrastructure/outbound/definitions/api-client/definitions.clients';
import { EndSessionHttpClient, SendMessageHttpClient, StartSessionHttpClient } from '@/infrastructure/outbound/testing/api-client/testing.clients';
import { ForgetTracesHttpClient, ListTracesHttpClient, ReadTraceHttpClient } from '@/infrastructure/outbound/trace/api-client/trace.clients';
import { EventSourceTraceStream } from '@/infrastructure/outbound/trace/trace-stream/event-source.adapter';
import type { PreviewPromptPort, ReadSwitchStatusPort, ReadViewPort } from '@/application/public/dashboard';
import type {
  CreateTaggedDefinitionPort,
  ListDefinitionNamesPort,
  ListDependentsPort,
  ReadDefinitionPort,
  RemoveTaggedDefinitionPort,
} from '@/application/public/definitions';
import type { EndSessionPort, SendMessagePort, StartSessionPort } from '@/application/public/testing';
import type { ForgetTracesPort, ListTracesPort, ReadTracePort, TraceStreamPort } from '@/application/public/trace';

// =============================================================================
// API CLIENT DEPENDENCIES
// =============================================================================

/** ApiClients are the inbound ports implemented by calling this project's server over HTTP, and the live stream. */
export interface ApiClients {
  readonly startSession: StartSessionPort;
  readonly sendMessage: SendMessagePort;
  readonly endSession: EndSessionPort;
  readonly listTraces: ListTracesPort;
  readonly readTrace: ReadTracePort;
  readonly forgetTraces: ForgetTracesPort;
  readonly traceStream: TraceStreamPort;
  readonly readSwitchStatus: ReadSwitchStatusPort;
  readonly readView: ReadViewPort;
  readonly previewPrompt: PreviewPromptPort;
  readonly readDefinition: ReadDefinitionPort;
  readonly listDefinitionNames: ListDefinitionNamesPort;
  readonly listDependents: ListDependentsPort;
  readonly createTagged: CreateTaggedDefinitionPort;
  readonly removeTagged: RemoveTaggedDefinitionPort;
}

/** BrowserOverrides replace the real parts in tests. */
export interface ApiClientOverrides {
  readonly fetch?: typeof fetch;
  readonly eventSource?: (url: string) => ConstructorParameters<typeof EventSourceTraceStream>[1] extends (url: string) => infer Source ? Source : never;
}

/** newApiClients builds every client; fetchFn and the event source factory are replaced in tests. */
export function newApiClients(apiBaseUrl: string, overrides: ApiClientOverrides = {}): ApiClients {
  const transport = new FetchTransport(apiBaseUrl, overrides.fetch);
  const messages = new FetchTransport(apiBaseUrl, overrides.fetch, MESSAGE_TIMEOUT_MS);
  const eventSource = overrides.eventSource ?? ((url: string) => new EventSource(url) as unknown as ReturnType<NonNullable<ApiClientOverrides['eventSource']>>);
  return {
    startSession: new StartSessionHttpClient(transport),
    sendMessage: new SendMessageHttpClient(messages),
    endSession: new EndSessionHttpClient(transport),
    listTraces: new ListTracesHttpClient(transport),
    readTrace: new ReadTraceHttpClient(transport),
    forgetTraces: new ForgetTracesHttpClient(transport),
    traceStream: new EventSourceTraceStream(apiBaseUrl, eventSource),
    readSwitchStatus: new ReadSwitchStatusHttpClient(transport),
    readView: new ReadViewHttpClient(transport),
    previewPrompt: new PreviewPromptHttpClient(transport),
    readDefinition: new ReadDefinitionHttpClient(transport),
    listDefinitionNames: new ListDefinitionNamesHttpClient(transport),
    listDependents: new ListDependentsHttpClient(transport),
    createTagged: new CreateTaggedDefinitionHttpClient(transport),
    removeTagged: new RemoveTaggedDefinitionHttpClient(transport),
  };
}

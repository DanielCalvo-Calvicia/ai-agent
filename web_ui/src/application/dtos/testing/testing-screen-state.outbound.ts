import type { JsonObject, JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Testing Screen State
// =============================================================================

/** TestingScreenStateOutboundDTO is everything the Testing screen shows; it is replaced, never changed. */
export interface TestingScreenStateOutboundDTO {
  readonly form: {
    readonly username: string;
    readonly profile: string;
    readonly token: string;
    readonly inputsText: string;
    readonly returnMode: 'default' | 'text' | 'full';
    readonly speakMovements: boolean;
    readonly pauseId: string;
    readonly message: string;
  };
  /** profiles are the profiles the dropdown offers; `unavailable` means the Dashboard's switch is off, so the page cannot list them. */
  readonly profiles: {
    readonly status: 'loading' | 'ready' | 'unavailable' | 'failed';
    readonly options: readonly { readonly name: string; readonly token: string }[];
  };
  readonly sessionId: string | undefined;
  readonly sessionStatus: 'none' | 'starting' | 'started' | 'ending';
  readonly sending: boolean;
  /** entries are the messages sent in this session, oldest first. */
  readonly entries: readonly {
    readonly traceId: string;
    readonly text: string;
    readonly request: JsonObject;
    readonly httpStatus: number;
    readonly envelope: JsonValue;
    readonly elapsedMs: number;
    readonly success: boolean;
    readonly response: string;
  }[];
  /** currentTraceId is the message whose steps are shown. */
  readonly currentTraceId: string | undefined;
  readonly awaitingUserInput: boolean;
  /** errorCode is the code of the last failure, never a message from the service. */
  readonly errorCode: string | undefined;
}

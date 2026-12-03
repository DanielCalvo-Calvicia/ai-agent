// =============================================================================
// TRACE STREAM SOURCE
// =============================================================================

/** TraceStreamSource opens the live stream of one message on the service; the composition root gives the handler one. */
export interface TraceStreamSource {
  open(request: {
    readonly traceId: string;
    readonly afterSeq: number;
    readonly lastEventId: string | undefined;
    readonly signal: AbortSignal;
  }): Promise<{ readonly status: number; readonly body: ReadableStream<Uint8Array> | null }>;
}

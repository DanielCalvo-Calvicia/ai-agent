// =============================================================================
// Switch Status
// =============================================================================

/** SwitchStatusOutboundDTO says whether the service answers and which of its internal groups exist (a 404 means the switch is off). */
export interface SwitchStatusOutboundDTO {
  readonly agentBaseUrl: string;
  readonly healthy: boolean;
  readonly groups: readonly {
    readonly group: 'dashboard' | 'traces' | 'admin' | 'docs';
    readonly on: boolean;
  }[];
}

// =============================================================================
// Notice
// =============================================================================

/** NoticeOutboundDTO is a short message for the person using the page. */
export interface NoticeOutboundDTO {
  readonly kind: 'info' | 'warning' | 'error';
  readonly message: string;
}

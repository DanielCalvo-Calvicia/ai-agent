import type { NoticeOutboundDTO } from '../../../dtos/shared/notice.outbound';

// =============================================================================
// NOTIFIER PORT
// =============================================================================

/** NotifierPort shows a short message to the person using the page. */
export interface NotifierPort {
  notify(notice: NoticeOutboundDTO): void;
}

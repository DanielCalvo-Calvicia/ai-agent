import type { Observable } from '../../../../domain/base/observable';
import type { ViewScreenStateOutboundDTO } from '../../../dtos/dashboard/view-screen-state.outbound';

// =============================================================================
// VIEW SCREEN PORT
// =============================================================================

/** ViewScreenPort is what one table of the Dashboard calls and watches. */
export interface ViewScreenPort extends Observable<ViewScreenStateOutboundDTO> {
  /** select reads a view (and one of its entries) and replaces the state when it arrives. */
  select(view: string, entry?: string): Promise<void>;
  /** refresh reads the selected view again. */
  refresh(): Promise<void>;
}

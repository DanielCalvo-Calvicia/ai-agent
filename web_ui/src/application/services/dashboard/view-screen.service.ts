import { isCausedBy, rootCode } from '../../../domain/base/app-error';
import { ObservableStore } from '../../../domain/base/observable-store';
import type { ViewScreenStateOutboundDTO } from '../../dtos/dashboard/view-screen-state.outbound';
import { ErrSwitchOff } from '../../errors/shared';
import type { ReadViewPort } from '../../ports/inbound/dashboard/read-view.port';
import type { ViewScreenPort } from '../../ports/inbound/dashboard/view-screen.port';

// =============================================================================
// VIEW SCREEN SERVICE
// =============================================================================

const IDLE: ViewScreenStateOutboundDTO = { view: undefined, entry: undefined, status: 'idle', content: undefined, errorCode: undefined };

/**
 * ViewScreenService drives one table of the Dashboard. A view whose switch is off is `unavailable`, not an error;
 * the answer of an older request never replaces the state of a newer one.
 */
export class ViewScreenService extends ObservableStore<ViewScreenStateOutboundDTO> implements ViewScreenPort {
  private request = 0;

  constructor(private readonly readView: ReadViewPort) {
    super(IDLE);
  }

  async select(view: string, entry?: string): Promise<void> {
    this.request += 1;
    const mine = this.request;
    this.setState({ view, entry, status: 'loading', content: undefined, errorCode: undefined });
    const read = await this.readView.execute({ view, name: entry });
    if (mine !== this.request) return;
    if (read.ok) {
      this.setState({ view, entry, status: 'ready', content: read.value.content, errorCode: undefined });
      return;
    }
    const status = isCausedBy(read.error, ErrSwitchOff) ? 'unavailable' : 'failed';
    this.setState({ view, entry, status, content: undefined, errorCode: rootCode(read.error) });
  }

  async refresh(): Promise<void> {
    const state = this.getState();
    if (state.view === undefined) return;
    await this.select(state.view, state.entry);
  }
}

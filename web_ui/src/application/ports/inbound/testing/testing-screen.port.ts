import type { Observable } from '../../../../domain/base/observable';
import type { TestingScreenStateOutboundDTO } from '../../../dtos/testing/testing-screen-state.outbound';

// =============================================================================
// TESTING SCREEN PORT
// =============================================================================

/** TestingScreenPort is what the Testing page calls and watches: the state is replaced after every action. */
export interface TestingScreenPort extends Observable<TestingScreenStateOutboundDTO> {
  /** loadProfiles reads the profiles the dropdown offers (from the Dashboard's profiles view). */
  loadProfiles(): Promise<void>;
  /** setField changes one field of the form; choosing a profile also fills in the token its file holds. */
  setField(field: 'username' | 'profile' | 'token' | 'inputsText' | 'returnMode' | 'pauseId' | 'message', text: string): void;
  setSpeakMovements(value: boolean): void;
  start(): Promise<void>;
  /** send sends the typed message; `again` sends the last one once more. */
  send(again?: boolean): Promise<void>;
  end(): Promise<void>;
}

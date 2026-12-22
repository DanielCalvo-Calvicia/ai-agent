import type { AppError } from '../../../domain/base/app-error';
import type { JsonObject } from '../../../domain/base/json-value';
import { ObservableStore } from '../../../domain/base/observable-store';
import type { TestingScreenStateOutboundDTO } from '../../dtos/testing/testing-screen-state.outbound';
import { ErrInputsInvalid, ErrNoSession, ErrSendMessageFailed } from '../../errors/testing';
import type { EndSessionPort } from '../../ports/inbound/testing/end-session.port';
import type { SendMessagePort } from '../../ports/inbound/testing/send-message.port';
import type { StartSessionPort } from '../../ports/inbound/testing/start-session.port';
import type { TestingScreenPort } from '../../ports/inbound/testing/testing-screen.port';
import type { IdGeneratorPort } from '../../ports/outbound/shared/id-generator.port';
import type { LoggerPort } from '../../ports/outbound/shared/logger.port';
import { isCausedBy } from '../../../domain/base/app-error';
import { ErrSwitchOff } from '../../errors/shared';
import { profileOptionsOf } from '../../mappers/testing/profile-options.mapper';
import type { ReadViewPort } from '../../public/dashboard';
import type { FollowTracePort } from '../../public/trace';

// =============================================================================
// TESTING SCREEN SERVICE
// =============================================================================

/** DEFAULT_PROFILE is the profile the form starts on: the service has no profile of its own choosing, a message always names one (`<pack>-<profile>`). */
const DEFAULT_PROFILE = 'default-default';

const INITIAL_STATE: TestingScreenStateOutboundDTO = {
  form: {
    username: 'web-ui',
    profile: DEFAULT_PROFILE,
    token: '',
    inputsText: '',
    returnMode: 'default',
    speakMovements: true,
    pauseId: '',
    message: '',
  },
  profiles: { status: 'loading', options: [] },
  sessionId: undefined,
  sessionStatus: 'none',
  sending: false,
  entries: [],
  currentTraceId: undefined,
  awaitingUserInput: false,
  errorCode: undefined,
};

/**
 * TestingScreenService drives the Testing page: the session, the messages and the controls. Before it sends a
 * message it opens the live stream of that message's events (the id is the `request_id` it sends), so no event is
 * missed. It treats every profile alike: choosing one is a field of the form, and none is refused here except an empty one (the send use case answers ProfileRequired before any call).
 */
export class TestingScreenService extends ObservableStore<TestingScreenStateOutboundDTO> implements TestingScreenPort {
  private userId = '';
  private lastMessage = '';

  constructor(
    private readonly startSession: StartSessionPort,
    private readonly sendMessage: SendMessagePort,
    private readonly endSession: EndSessionPort,
    private readonly follower: FollowTracePort,
    private readonly profileView: ReadViewPort,
    private readonly ids: IdGeneratorPort,
    private readonly logger: LoggerPort,
  ) {
    super(INITIAL_STATE);
  }

  async loadProfiles(): Promise<void> {
    const read = await this.profileView.execute({ view: 'profiles' });
    const state = this.getState();
    if (read.ok) {
      this.setState({ ...state, profiles: { status: 'ready', options: profileOptionsOf(read.value.content) } });
      return;
    }
    this.setState({ ...state, profiles: { status: isCausedBy(read.error, ErrSwitchOff) ? 'unavailable' : 'failed', options: [] } });
  }

  setField(field: 'username' | 'profile' | 'token' | 'inputsText' | 'returnMode' | 'pauseId' | 'message', text: string): void {
    const state = this.getState();
    if (field === 'returnMode') {
      if (text !== 'default' && text !== 'text' && text !== 'full') return;
      this.setState({ ...state, form: { ...state.form, returnMode: text } });
      return;
    }
    if (field === 'profile') {
      // Choosing a profile fills in the token its file holds (and clears it for no profile or one with none); it can still be typed over.
      const chosen = state.profiles.options.find((option) => option.name === text);
      this.setState({ ...state, form: { ...state.form, profile: text, token: chosen === undefined ? (state.profiles.status === 'ready' ? '' : state.form.token) : chosen.token } });
      return;
    }
    this.setState({ ...state, form: { ...state.form, [field]: text } });
  }

  setSpeakMovements(value: boolean): void {
    const state = this.getState();
    this.setState({ ...state, form: { ...state.form, speakMovements: value } });
  }

  async start(): Promise<void> {
    const state = this.getState();
    if (state.sessionStatus !== 'none') return;
    if (this.userId.length === 0) this.userId = `web-ui-${this.ids.newId()}`;
    this.setState({ ...state, sessionStatus: 'starting', errorCode: undefined });
    const started = await this.startSession.execute({ userId: this.userId, username: state.form.username });
    const after = this.getState();
    if (!started.ok) {
      this.setState({ ...after, sessionStatus: 'none', errorCode: started.error.code });
      return;
    }
    this.setState({ ...after, sessionStatus: 'started', sessionId: started.value.sessionId, entries: [], currentTraceId: undefined, awaitingUserInput: false });
  }

  async send(again = false): Promise<void> {
    const state = this.getState();
    if (state.sessionId === undefined || state.sessionStatus !== 'started') {
      this.setState({ ...state, errorCode: ErrNoSession.code });
      return;
    }
    if (state.sending) return;
    const text = again ? this.lastMessage : state.form.message;
    const inputs = this.parseInputs(state.form.inputsText);
    if (!inputs.ok) {
      this.setState({ ...state, errorCode: ErrInputsInvalid.code });
      return;
    }
    const requestId = this.ids.newId();
    this.follower.follow(requestId);
    this.setState({ ...state, sending: true, currentTraceId: requestId, errorCode: undefined });
    const form = state.form;
    const sent = await this.sendMessage.execute({
      userId: this.userId,
      sessionId: state.sessionId,
      message: text,
      speakMovements: form.speakMovements,
      profile: form.profile,
      token: form.token,
      inputs: inputs.value,
      returnMode: form.returnMode === 'default' ? undefined : form.returnMode,
      pauseId: form.pauseId,
      requestId,
    });
    const after = this.getState();
    if (!sent.ok) {
      this.logger.warn('testing.send_failed', { code: sent.error.code });
      // A refusal that is not a failure of the call never reached the service: no message will have a trace, so the stream opened for it is closed.
      const reachedTheService = sent.error.code === ErrSendMessageFailed.code;
      if (!reachedTheService) this.follower.stop();
      this.setState({ ...after, sending: false, currentTraceId: reachedTheService ? after.currentTraceId : undefined, errorCode: sent.error.code });
      return;
    }
    this.lastMessage = text;
    const reply = sent.value;
    this.setState({
      ...after,
      sending: false,
      awaitingUserInput: reply.awaitingUserInput,
      form: { ...after.form, message: again ? after.form.message : '', pauseId: reply.awaitingUserInput && reply.pauseId !== undefined ? reply.pauseId : '' },
      entries: [
        ...after.entries,
        {
          traceId: reply.traceId,
          text,
          request: reply.request,
          httpStatus: reply.httpStatus,
          envelope: reply.envelope,
          elapsedMs: reply.elapsedMs,
          success: reply.success,
          response: reply.response,
        },
      ],
    });
  }

  async end(): Promise<void> {
    const state = this.getState();
    if (state.sessionId === undefined || state.sessionStatus !== 'started') return;
    this.setState({ ...state, sessionStatus: 'ending' });
    const ended = await this.endSession.execute({ userId: this.userId, sessionId: state.sessionId });
    const after = this.getState();
    if (!ended.ok) {
      this.setState({ ...after, sessionStatus: 'started', errorCode: ended.error.code });
      return;
    }
    this.setState({ ...after, sessionStatus: 'none', sessionId: undefined, awaitingUserInput: false });
  }

  /** parseInputs reads the typed inputs: blank is no inputs; anything else must be a JSON object. */
  private parseInputs(text: string): { readonly ok: true; readonly value: JsonObject | undefined } | { readonly ok: false; readonly error: AppError } {
    if (text.trim().length === 0) return { ok: true, value: undefined };
    try {
      const parsed: unknown = JSON.parse(text);
      if (typeof parsed === 'object' && parsed !== null && !Array.isArray(parsed)) return { ok: true, value: parsed as JsonObject };
    } catch {
      // not JSON: refused below
    }
    return { ok: false, error: ErrInputsInvalid };
  }
}

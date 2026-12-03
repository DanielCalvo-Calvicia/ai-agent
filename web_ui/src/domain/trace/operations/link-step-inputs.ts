import type { TraceTree } from '../entities/trace-tree';

// =============================================================================
// LINK STEP INPUTS
// =============================================================================

/** StepInputLink says which step wrote a state field that another step reads. */
export interface StepInputLink {
  /** step is the step that reads the field. */
  readonly step: string;
  readonly field: string;
  /** writtenBy is the earlier step that wrote the field last, or undefined when it came with the request. */
  readonly writtenBy: string | undefined;
}

/**
 * linkStepInputs returns, for each field each step declared it reads, the earlier step that really wrote it last
 * (from the `step_state_written` events, so a field a step was meant to write but did not is not credited).
 * No extra event is needed.
 */
export function linkStepInputs(tree: TraceTree): readonly StepInputLink[] {
  const writer = new Map<string, string>();
  const links: StepInputLink[] = [];
  for (const step of tree.steps) {
    for (const field of step.reads) {
      links.push({ step: step.name, field, writtenBy: writer.get(field) });
    }
    for (const field of step.wrote) writer.set(field, step.name);
  }
  return links;
}

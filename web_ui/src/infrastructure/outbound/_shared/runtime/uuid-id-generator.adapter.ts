import type { IdGeneratorPort } from '@/application/public/shared';

// =============================================================================
// UUID ID GENERATOR
// =============================================================================

/** UuidIdGenerator makes ids that are UUIDs: the service reads the `request_id` of a message as one. */
export class UuidIdGenerator implements IdGeneratorPort {
  newId(): string {
    return crypto.randomUUID();
  }
}

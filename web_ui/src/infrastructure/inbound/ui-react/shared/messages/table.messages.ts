// =============================================================================
// TABLE MESSAGES
// =============================================================================
// The words of the shared table, in English.

/** tableMessages are the texts of the data table and its pager. */
export const tableMessages = {
  detail: 'Detail',
  previous: 'Previous',
  next: 'Next',
  page: (page: number, pages: number) => `Page ${page} of ${pages}`,
} as const;

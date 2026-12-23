/** The server's budget message without its last sentence, which is about the API. */
export function budgetReason(message: string): string {
  return message.split(' To spend more')[0]
}

/** The next ₹50: an amount that leaves a little room. */
export function roundUp(total: number): number {
  return Math.ceil(total / 50) * 50
}

/**
 * A round amount that would cover the total named in the server's message, or
 * null if it names none. It only pre-fills a field that the user must approve;
 * the server decides with its own numbers.
 */
export function suggestedBudget(message: string): number | null {
  const total = /₹([\d,]+(?:\.\d+)?)/.exec(message)?.[1]
  return total ? roundUp(Number(total.replaceAll(',', ''))) : null
}

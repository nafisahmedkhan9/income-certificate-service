const DEVANAGARI_ZERO = '०'.charCodeAt(0)

/** Reads a whole number typed with Latin or Devanagari digits, with or without commas. */
export function parseWholeNumber(text: string): number | null {
  const latin = text
    .replace(/[०-९]/g, (digit) => String(digit.charCodeAt(0) - DEVANAGARI_ZERO))
    .replace(/[,\s₹]/g, '')
  return /^\d{1,11}$/.test(latin) ? Number(latin) : null
}

export function toLatinDigits(text: string): string {
  return text.replace(/[०-९]/g, (digit) => String(digit.charCodeAt(0) - DEVANAGARI_ZERO))
}

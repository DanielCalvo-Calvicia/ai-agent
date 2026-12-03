// =============================================================================
// BRAND
// =============================================================================

declare const brandSymbol: unique symbol;

/** Brand tags a base type so that values created elsewhere are not assignable to it. */
export type Brand<Base, Name extends string> = Base & { readonly [brandSymbol]: Name };

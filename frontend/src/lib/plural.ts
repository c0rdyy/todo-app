/** Три формы русского существительного: для 1, для 2–4 и для 5–20. */
export type PluralForms = readonly [one: string, few: string, many: string]

const rules = new Intl.PluralRules('ru-RU')

/**
 * Выбрать форму слова для числа по правилам русского языка.
 *
 * Опирается на `Intl.PluralRules`, поэтому 11–14 правильно получают
 * форму «many», а 21 снова форму «one».
 */
export function pluralize(count: number, forms: PluralForms): string {
  switch (rules.select(count)) {
    case 'one':
      return forms[0]
    case 'few':
      return forms[1]
    default:
      return forms[2]
  }
}

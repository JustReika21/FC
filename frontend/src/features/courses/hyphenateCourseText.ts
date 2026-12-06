export function hyphenateCourseText(text: string) {
  // Браузер не расставляет автоматические переносы внутри длинных чисел.
  return text.replace(/\d{8,}/g, digits => Array.from(digits).join('\u00ad'))
}

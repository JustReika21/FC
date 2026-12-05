export type TestCaseWrite = { input: string; output: string }
export type TestCaseSet = { test_cases: (TestCaseWrite & { id: number; position: number })[] }

export async function readTestCases(file: File): Promise<TestCaseWrite[]> {
  const text = await file.text()
  let data: unknown
  try {
    data = JSON.parse(text)
  } catch {
    throw new SyntaxError('Не удалось прочитать JSON. Проверьте формат файла.')
  }
  const cases: unknown = typeof data === 'object' && data !== null && 'test_cases' in data ? data.test_cases : null
  if (!Array.isArray(cases) || cases.length === 0) {
    throw new SyntaxError('Добавьте в JSON непустой массив test_cases.')
  }
  return cases.map((testCase: unknown, index) => {
    if (typeof testCase !== 'object' || testCase === null
      || !('input' in testCase) || typeof testCase.input !== 'string'
      || !('output' in testCase) || typeof testCase.output !== 'string') {
      throw new SyntaxError(`В тест-кейсе ${index + 1} поля input и output должны быть строками.`)
    }
    return { input: testCase.input, output: testCase.output }
  })
}

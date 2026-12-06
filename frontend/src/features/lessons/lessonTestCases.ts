export type TestCaseWrite = { input: string; output: string }
export type TestCase = TestCaseWrite & { id: number; position: number }
export type TestCaseSet = { test_cases: TestCase[] }
export type PaginatedTestCaseSet = TestCaseSet & { total: number; page: number; limit: number; pages: number }
export type TestCaseVariable = { name: string; value: string }
export const MAX_TEST_CASE_ARGUMENTS = 5

const pythonIdentifier = /^[_\p{XID_Start}][_\p{XID_Continue}]*$/u
// eslint-disable-next-line no-control-regex -- В Python \s также включает разделители U+001C–U+001F.
const argumentToken = /"(?:\\[\s\S]|[^"\\])*"|(?:^|,)[\p{White_Space}\u001c-\u001f]*([_\p{XID_Start}][_\p{XID_Continue}]*)[\p{White_Space}\u001c-\u001f]*=(?!=)/gu
const pythonKeywords = new Set([
  'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await', 'break', 'class', 'continue', 'def', 'del',
  'elif', 'else', 'except', 'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is', 'lambda', 'nonlocal',
  'not', 'or', 'pass', 'raise', 'return', 'try', 'while', 'with', 'yield',
])

function checkJson(value: string, message: string) {
  try {
    JSON.parse(value)
  } catch {
    throw new SyntaxError(message)
  }
}

export function checkTestCaseOutput(output: string) {
  checkJson(output, 'Укажите ожидаемый вывод в формате JSON.')
}

function* findAssignments(input: string) {
  // В значениях JSON знак «=» встречается только внутри строк, которые пропускает первый вариант шаблона.
  let first = true
  for (const match of input.matchAll(argumentToken)) {
    const name = match[1]
    if (!name) continue
    if (first && match.index !== 0) return
    first = false
    yield { name, start: match.index, valueStart: match.index + match[0].length }
  }
}

export function readTestCaseVariables(input: string): TestCaseVariable[] {
  const assignments = [...findAssignments(input)]
  try {
    return assignments.map(({ name, valueStart }, index) => {
      const value = input.slice(valueStart, assignments[index + 1]?.start).trim()
      JSON.parse(value)
      return { name, value }
    })
  } catch {
    return []
  }
}

function exceedsArgumentLimit(input: string): boolean {
  const assignments = findAssignments(input)
  for (let count = 0; count <= MAX_TEST_CASE_ARGUMENTS; count += 1) {
    if (assignments.next().done) return false
  }
  return true
}

export function writeTestCase(variables: TestCaseVariable[], output: string): TestCaseWrite {
  const plainInput = variables.length === 1 && !variables[0].name.trim() ? variables[0].value : null
  if (variables.length > MAX_TEST_CASE_ARGUMENTS || (plainInput !== null && exceedsArgumentLimit(plainInput))) {
    throw new SyntaxError(`Можно указать не более ${MAX_TEST_CASE_ARGUMENTS} входных аргументов.`)
  }
  if (plainInput !== null) return { input: plainInput, output }

  const names = new Set<string>()
  const assignments = variables.map(({ name, value }, index) => {
    const identifier = name.trim().normalize('NFKC')
    if (!pythonIdentifier.test(identifier) || pythonKeywords.has(identifier)) {
      throw new SyntaxError(`Укажите допустимое имя Python для переменной ${index + 1}.`)
    }
    if (names.has(identifier)) throw new SyntaxError(`Имя переменной «${identifier}» повторяется.`)
    names.add(identifier)

    const argument = value.trim()
    checkJson(argument, `Укажите значение переменной «${identifier}» в формате JSON.`)
    return `${identifier} = ${argument}`
  })
  checkTestCaseOutput(output)
  return { input: assignments.join(', '), output }
}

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
    if (exceedsArgumentLimit(testCase.input)) {
      throw new SyntaxError(`В тест-кейсе ${index + 1} можно указать не более ${MAX_TEST_CASE_ARGUMENTS} входных аргументов.`)
    }
    return { input: testCase.input, output: testCase.output }
  })
}

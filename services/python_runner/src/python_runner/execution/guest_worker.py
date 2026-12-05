"""Execute a submission in one unprivileged interpreter inside the guest."""

import io
import json
import os
import sys
from contextlib import redirect_stdout


class OutputBudget:
    def __init__(self, limit):
        self.remaining = limit
        self.stdout = bytearray()


class LimitedOutput(io.RawIOBase):
    def __init__(self, budget, *, capture):
        self.budget = budget
        self.capture = capture

    def writable(self):
        return True

    def write(self, data):
        size = len(data)
        self.budget.remaining -= size
        if self.budget.remaining < 0:
            os._exit(OUTPUT_LIMIT_EXIT_CODE)
        if self.capture:
            self.budget.stdout.extend(data)
        return size


def run_case(compiled, namespace, call_solve, test_input, limit):
    budget = OutputBudget(limit)
    with (
        io.TextIOWrapper(
            io.BytesIO(b'' if call_solve else test_input), encoding='utf-8', errors='surrogateescape', newline='\n',
        ) as stdin,
        io.TextIOWrapper(
            LimitedOutput(budget, capture=True), encoding='utf-8', errors='surrogateescape', write_through=True,
        ) as stdout,
        io.TextIOWrapper(
            LimitedOutput(budget, capture=False), encoding='utf-8', errors='backslashreplace', write_through=True,
        ) as stderr,
    ):
        try:
            set_standard_streams(stdin, stdout, stderr)
            if call_solve:
                arguments = json.loads(test_input)
                with redirect_stdout(stderr):
                    if namespace is None:
                        namespace = submission_namespace()
                        exec(compiled, namespace)
                    result = namespace['solve'](**arguments)
                    output = json.dumps(result, allow_nan=False, sort_keys=True)
                print(output)
            else:
                exec(compiled, submission_namespace())
        except SystemExit as exc:
            code = exc.code
            exit_code = 0 if code is None or isinstance(code, int) and code % 256 == 0 else 1
        except BaseException:
            exit_code = 1
        else:
            exit_code = 0
        finally:
            set_standard_streams(None, None, None)
    return exit_code, budget.stdout, namespace


def set_standard_streams(stdin, stdout, stderr):
    sys.stdin = sys.__stdin__ = stdin
    sys.stdout = sys.__stdout__ = stdout
    sys.stderr = sys.__stderr__ = stderr


def send_result(channel, exit_code, stdout=b''):
    channel.write(WORKER_RESULT_HEADER.pack(exit_code, len(stdout)))
    channel.write(stdout)
    channel.flush()


def serve():
    # Keep the protocol pipes separate from the streams exposed to submissions.
    stdin = sys.stdin.detach()
    channel = sys.stdout.detach()
    set_standard_streams(None, None, None)
    source = stdin.read(int(sys.argv[1])).decode('utf-8')
    limit = int(sys.argv[2])
    try:
        compiled = compile_submission(source)
    except SyntaxError:
        send_result(channel, 2)
        return
    except SubmissionPolicyError:
        send_result(channel, 3)
        return
    send_result(channel, 0)

    namespace = None
    while header := stdin.read(REQUEST_HEADER.size):
        call_solve, input_size = REQUEST_HEADER.unpack(header)
        test_input = stdin.read(input_size)
        if len(test_input) != input_size:
            raise RuntimeError('Тестовые данные получены не полностью')
        exit_code, stdout, namespace = run_case(compiled, namespace, call_solve, test_input, limit)
        send_result(channel, exit_code, stdout)


if __name__ == '__main__':
    serve()

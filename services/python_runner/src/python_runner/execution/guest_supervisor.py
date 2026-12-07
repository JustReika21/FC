"""Relay test inputs and measure the unprivileged process inside the guest."""

import os
import signal
import struct
import subprocess
import sys


REQUEST_HEADER = struct.Struct('!?I')
WORKER_RESULT_HEADER = struct.Struct('!iI')
RESULT_HEADER = struct.Struct('!?iQI')
OUTPUT_LIMIT_EXIT_CODE = 120
GVISOR_READY = b'FCG1'


def peak_memory_bytes(pid):
    with open(f'/proc/{pid}/status', 'rb') as status:
        for line in status:
            if line.startswith(b'VmHWM:'):
                return int(line.split()[1]) * 1024
    return 0


def relay_result(child, channel, limit):
    header = child.stdout.read(WORKER_RESULT_HEADER.size)
    if len(header) == WORKER_RESULT_HEADER.size:
        exit_code, stdout_size = WORKER_RESULT_HEADER.unpack(header)
        if stdout_size > limit:
            channel.write(RESULT_HEADER.pack(True, 0, 0, 0))
            channel.flush()
            return False
        stdout = child.stdout.read(stdout_size)
        if len(stdout) == stdout_size:
            channel.write(RESULT_HEADER.pack(False, exit_code, peak_memory_bytes(child.pid), stdout_size))
            channel.write(stdout)
            channel.flush()
            return exit_code == 0

    # A worker killed by a resource limit may have closed its pipe mid-result.
    _, status, usage = os.wait4(child.pid, 0)
    child.returncode = os.waitstatus_to_exitcode(status)
    exceeded = child.returncode == OUTPUT_LIMIT_EXIT_CODE
    channel.write(RESULT_HEADER.pack(exceeded, child.returncode or 1, usage.ru_maxrss * 1024, 0))
    channel.flush()
    return False


def serve():
    stdin = sys.stdin.buffer
    channel = sys.stdout.buffer
    worker_script, source_size, output_limit, *sandbox_lifetime = sys.argv[1:]
    if sandbox_lifetime:
        if not os.path.isfile('/proc/gvisor/kernel_is_gvisor'):
            raise RuntimeError('Не удалось подтвердить запуск в gVisor')
        # A disconnected runner must not leave the sandbox alive indefinitely.
        signal.signal(signal.SIGALRM, lambda _signum, _frame: os._exit(124))
        signal.alarm(int(sandbox_lifetime[0]))
        channel.write(GVISOR_READY)
        channel.flush()
    source_length = int(source_size)
    source = stdin.read(source_length)
    if len(source) != source_length:
        raise RuntimeError('Исходный код решения получен не полностью')
    limit = int(output_limit)

    with subprocess.Popen(
        [sys.executable, '-I', '-B', '-S', '-X', 'utf8', '-c', worker_script, source_size, output_limit],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        user='nobody', group='nogroup', extra_groups=[],
    ) as child:
        try:
            try:
                child.stdin.write(source)
                child.stdin.flush()
            except BrokenPipeError:
                pass
            while relay_result(child, channel, limit):
                header = stdin.read(REQUEST_HEADER.size)
                if not header:
                    return
                _, input_size = REQUEST_HEADER.unpack(header)
                test_input = stdin.read(input_size)
                if len(test_input) != input_size:
                    raise RuntimeError('Тестовые данные получены не полностью')
                try:
                    child.stdin.write(header)
                    child.stdin.write(test_input)
                    child.stdin.flush()
                except BrokenPipeError:
                    pass
        finally:
            if child.returncode is None:
                child.kill()


if __name__ == '__main__':
    serve()
